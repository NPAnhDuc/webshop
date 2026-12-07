"""Explicit LangGraph tool agent for the local sales analytics functions.

The model may select a tool and fill its validated arguments. All analytics
remain in the existing deterministic functions in ``admin_sales_tools``.
"""
from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_core.messages.utils import trim_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, ConfigDict, Field

from . import admin_sales_tools as sales
from . import sales_mining as mining
from .admin_answer_check import untraced_numbers

MAX_STEPS = 4
MAX_ERRORS = 2
MAX_TOOL_RESULT_CHARS = 2000
MAX_MESSAGES = 16
MAX_EARLIER_TURNS = 2  # earlier questions the model still sees, each with its answer only
EARLIER_ANSWER_CHARS = 600
GROUPS = ('data', 'analysis', 'inventory', 'chart', 'mining')
# Phrases that only make sense as basket analysis or customer segmentation.
BASKET_TERMS = ('mua kèm', 'mua cùng', 'mua chung', 'thường mua', 'đi kèm', 'combo', 'giỏ hàng',
                'luật kết hợp', 'apriori', 'bán kèm')
SEGMENT_TERMS = ('phân khúc', 'phân cụm', 'nhóm khách', 'rfm', 'k-means', 'kmeans', 'tệp khách',
                 'chân dung khách', 'khách hàng thân thiết')
SYNTHETIC_NOTE = 'Dữ liệu là mô phỏng (scenario_v1); kết quả chưa đại diện cho khách hàng thật.'


class RouterDecision(BaseModel):
    model_config = ConfigDict(extra='forbid')
    group: Literal['data', 'analysis', 'inventory', 'chart', 'mining'] = Field(
        description='Chọn một nhóm tool: data, analysis, inventory, chart hoặc mining.')


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    group: str
    steps: int
    errors: int
    tool_results: list[str]
    executed_calls: list[dict]
    continue_tools: bool
    refusal: str | None
    previous_calls: list[dict]  # successful calls of the last answered turn (kept by the checkpointer)
    forced_call: dict | None


def _json(value):
    return json.dumps(value, ensure_ascii=False, default=str, separators=(',', ':'))


def _plain(value: float):
    """One decimal at most, and no '.0' on whole numbers (the model reads '.0' as more digits)."""
    rounded=round(value,1)
    return int(rounded) if rounded==int(rounded) else rounded


def _compact(value):
    text = _json(value)
    if len(text) <= MAX_TOOL_RESULT_CHARS:
        return text
    return text[:MAX_TOOL_RESULT_CHARS - 24] + '… [đã cắt kết quả]'


def _trim(messages):
    # Counting messages (rather than tokens) enforces the requested hard cap.
    return trim_messages(_recent_turns(messages), max_tokens=MAX_MESSAGES,
                         token_counter=lambda items: len(items), strategy='last',
                         start_on='human', include_system=True)


def _recent_turns(messages):
    """The current turn in full; each of the last MAX_EARLIER_TURNS turns as its question and final answer only.

    Earlier tool calls and their results (up to MAX_TOOL_RESULT_CHARS each) pushed a session of three
    questions past the model's 8192-token window. Ollama then cut the instructions at the start of the
    prompt and the model returned an empty reply: no tool call, or invalid JSON from the router."""
    last = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=None)
    if last is None:
        return list(messages)
    turns = []
    for message in messages[:last]:
        if isinstance(message, HumanMessage):
            turns.append([message, None])
        elif turns and isinstance(message, AIMessage) and not message.tool_calls and str(message.content).strip():
            turns[-1][1] = message  # the last text of a turn is its answer
    earlier = []
    for question, answer in turns[-MAX_EARLIER_TURNS:]:
        earlier.append(question)
        if answer is not None:
            text = str(answer.content)
            earlier.append(AIMessage(content=text if len(text) <= EARLIER_ANSWER_CHARS
                                     else text[:EARLIER_ANSWER_CHARS] + '… [đã rút gọn]'))
    return earlier + list(messages[last:])


NEGATED = re.compile(r'(?:đừng|không|chớ|cấm)\s+(?:\S+\s+)?$')
_RECORD = r'(?:dữ liệu|số liệu|giá|đơn|hóa đơn|hoá đơn|bản ghi|tồn kho|bảng|lại)'
WRITE_VERBS = re.compile(r'\b(xóa|xoá|ghi đè|chèn|import|drop|delete|update|insert|truncate|alter|'
                         rf'(?:sửa|cập nhật|thay đổi|chỉnh) {_RECORD}|nhập (?:dữ liệu|file|tệp|csv|excel))\b')
RUN_SQL = re.compile(r'(chạy|thực thi|execute|run)\s+(?:giúp\s+)?(?:câu\s+|lệnh\s+|đoạn\s+)?(?:sql|query|truy vấn)|;\s*(drop|delete|update|insert)\b|\bdrop\s+table\b')
FOLLOW_UP = re.compile(r'\b(?:tháng|kỳ|quý|năm|danh mục|sản phẩm) (?:đó|này|ấy)\b|^\s*còn\b|\bthì sao\b')
# Short questions that only make sense against the previous answer ("So với quý trước thế nào?").
CARRY = re.compile(FOLLOW_UP.pattern + r'|\bso với (?:kỳ|quý|tháng|năm) trước\b')


def out_of_scope(question: str, earlier_turns: int) -> str | None:
    """A reply for requests no read-only tool can answer honestly; None when tools apply."""
    text = question.lower()
    for match in WRITE_VERBS.finditer(text):
        if not NEGATED.search(text[:match.start()]):
            return ('Trợ lý phân tích chỉ đọc dữ liệu, không xoá, sửa, nhập hay ghi đè dữ liệu bán hàng. '
                    'Có thể xem trước các vấn đề dữ liệu (ô trống, khóa trùng) để admin tự xử lý trên bản sao staging.')
    if RUN_SQL.search(text):
        return ('Trợ lý không chạy câu SQL tùy ý. Số liệu chỉ được tính bằng các công cụ đã kiểm duyệt: '
                'doanh thu, lãi gộp, số đơn, số lượng theo tháng/SKU/danh mục/kênh, KPI, xếp hạng, tồn kho, mua kèm, phân khúc khách.')
    if any(term in text for term in ('đối thủ', 'cửa hàng khác', 'shop khác', 'thị phần', 'thị trường chung')):
        return 'Không có dữ liệu về đối thủ hay thị trường; nguồn dữ liệu chỉ gồm giao dịch của cửa hàng này. Không đưa ra số ước đoán.'
    if any(term in text for term in ('dự báo', 'dự đoán', 'forecast', 'tháng tới', 'quý tới', 'năm tới', 'nên nhập bao nhiêu')):
        return ('Chưa có công cụ dự báo đã được kiểm định, nên không đưa ra con số dự báo hay số lượng nên nhập. '
                'Có thể xem tồn kho mới nhất kèm tốc độ bán gần đây làm căn cứ để admin tự quyết định.')
    if any(term in text for term in ('số điện thoại', 'email khách', 'địa chỉ khách', 'tên khách', 'danh sách khách', 'thông tin cá nhân',
                                     'khách hàng cụ thể', 'khách cụ thể', 'mã khách')):
        return ('Trợ lý không thể cung cấp thông tin cá nhân hay số liệu của một khách hàng cụ thể; '
                'phân tích khách hàng chỉ ở mức cụm tổng hợp, không kèm mã hay tên khách.')
    if earlier_turns == 0 and FOLLOW_UP.search(text) and not re.search(r'\b20\d{2}\b|tháng\s*\d', text):
        return 'Phiên này chưa có câu hỏi trước để biết "đó" là kỳ hay chỉ tiêu nào. Anh/chị nêu rõ chỉ tiêu và kỳ (ví dụ doanh thu theo danh mục tháng 9/2026).'
    return None


@lru_cache(maxsize=4)
def _basket_stability(database: str) -> dict:
    """Per category rule: how many of the four quarters it qualifies in (mining_validation, task 85)."""
    from . import mining_validation
    found=mining_validation.temporal_basket_stability(database)
    out={}
    for rule in found['rules']:
        quarters=rule['quarters']
        passed=sum(bool(q.get('qualifies')) for q in quarters.values())
        stable=rule.get('stable',passed>=3 and all(q['lift']>1 for q in quarters.values() if q.get('enough_data')))
        out[(tuple(rule['antecedent']),tuple(rule['consequent']))]=f'đạt {passed}/{len(quarters)} quý; ' + ('ổn định' if stable else 'không ổn định')
    return out


@lru_cache(maxsize=4)
def _rfm_stability(database: str) -> dict:
    """RFM clustering of the two half-years compared on shared customers (task 85); ~7 s, once."""
    from . import mining_validation
    found=mining_validation.rfm_temporal_stability(database)
    halves={name:dict(k=w['selected_k'],silhouette=round(w['silhouette'],3),customers=w['customers'])
            for name,w in found['windows'].items()}
    return dict(half_years=halves,common_customers=found['common_customer_count'],
                adjusted_rand_index=round(found['adjusted_rand_index'],3),
                conclusion='ổn định' if found['conclusion']=='stable' else 'không ổn định')


def data_coverage(database) -> tuple[str, str] | None:
    """First and last ledger day in the configured database (inclusive)."""
    path=Path(database).resolve()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5)) as con:
        first,last=con.execute('SELECT MIN(day),MAX(day) FROM financial_ledger').fetchone()
    return (first,last) if first and last else None


def _month_without_year(question: str, last_day: str | None) -> dict[str, str]:
    """'tháng 9' with no year: the most recent such month on or before the last data day.

    The caller must tell the reader which period was used; this is a stated assumption, not a guess
    hidden inside the numbers."""
    text=question.lower()
    if not last_day or re.search(r'\b20\d{2}\b',text) or re.search(r'(?:đến|tới)\s+(?:hết\s+)?tháng',text):
        return {}
    match=re.search(r'tháng\s*(\d{1,2})\b(?!\s*/)',text)
    if not match:
        return {}
    month=int(match.group(1))
    if not 1<=month<=12:
        return {}
    last=date.fromisoformat(last_day)
    year=last.year if month<=last.month else last.year-1
    end_month,end_year=(1,year+1) if month==12 else (month+1,year)
    return {'start':f'{year:04d}-{month:02d}-01','end':f'{end_year:04d}-{end_month:02d}-01'}


def _day_range(text: str) -> dict[str, str]:
    """'từ 25/09 đến 10/10/2025': both days included, so the exclusive end is the day after."""
    match=re.search(r'(?:(?<=từ )|(?<=ngày )|(?<![\w/]))(\d{1,2})/(\d{1,2})(?:/(20\d{2}))?\s+(?:đến|tới)\s+(?:hết\s+)?(?:ngày\s+)?(\d{1,2})/(\d{1,2})/(20\d{2})',text)
    if not match:
        return {}
    d1,m1,y1,d2,m2,y2=match.groups()
    try:
        last=date(int(y2),int(m2),int(d2))
        first=date(int(y1 or y2),int(m1),int(d1))
        if first>last and not y1:
            first=first.replace(year=first.year-1)
    except ValueError:
        return {}
    if first>last:
        return {}
    return {'start':first.isoformat(),'end':date.fromordinal(last.toordinal()+1).isoformat()}


def _iso_range(text: str) -> dict[str, str]:
    """'2025-09-27 đến trước 2025-10-06' keeps the end exclusive; without 'trước' the end day is included."""
    match=re.search(r'(20\d{2}-\d{2}-\d{2})\s*(?:đến|tới|->|–|-)\s*(trước\s+|hết\s+)?(?:ngày\s+)?(20\d{2}-\d{2}-\d{2})',text)
    if not match:
        return {}
    try:
        first=date.fromisoformat(match.group(1));last=date.fromisoformat(match.group(3))
    except ValueError:
        return {}
    if not (match.group(2) or '').startswith('trước'):
        last=date.fromordinal(last.toordinal()+1)
    return {'start':first.isoformat(),'end':last.isoformat()} if first<last else {}


def _period_from_question(question: str, last_day: str | None = None) -> dict[str, str]:
    """Normalize explicit Vietnamese month/quarter ranges to start-inclusive/end-exclusive dates."""
    text=question.lower()
    days=_iso_range(text) or _day_range(text)
    if days:
        return days
    years=re.findall(r'\b(20\d{2})\b',text)
    if not years:
        return _month_without_year(question,last_day)
    year=int(years[-1])
    part=_year_part(text,year)
    if part:
        return part
    quarter=re.search(r'\bquý\s*(iv|iii|ii|i|[1-4])\b',text)
    if quarter:
        qmap={'i':1,'ii':2,'iii':3,'iv':4,'1':1,'2':2,'3':3,'4':4}
        q=qmap[quarter.group(1)]
        month=(q-1)*3+1
        end_month=month+3
        end_year=year
        if end_month==13:
            end_month=1;end_year+=1
        return {'start':f'{year:04d}-{month:02d}-01','end':f'{end_year:04d}-{end_month:02d}-01'}
    cross=re.search(r'tháng\s*(\d{1,2})\s*(?:/|năm\s*)(20\d{2})\s*(?:đến|tới|-|–)\s*(?:hết\s+)?tháng\s*(\d{1,2})\s*(?:/|năm\s*)(20\d{2})',text)
    if cross:
        m1,y1,m2,y2=map(int,cross.groups())
        if 1<=m1<=12 and 1<=m2<=12 and (y1,m1)<=(y2,m2):
            end_month,end_year=(1,y2+1) if m2==12 else (m2+1,y2)
            return {'start':f'{y1:04d}-{m1:02d}-01','end':f'{end_year:04d}-{end_month:02d}-01'}
    month_range=re.search(r'từ\s+tháng\s*(\d{1,2})\s+(?:đến|tới)\s+(?:hết\s+)?tháng\s*(\d{1,2})',text)
    if month_range:
        first,last=map(int,month_range.groups())
        if 1<=first<=12 and 1<=last<=12:
            end_month=last+1;end_year=year
            if end_month==13:
                end_month=1;end_year+=1
            return {'start':f'{year:04d}-{first:02d}-01','end':f'{end_year:04d}-{end_month:02d}-01'}
    if 'đầu năm' in text:
        last_month=re.search(r'(?:đến|tới)\s+hết\s+tháng\s*(\d{1,2})',text)
        if last_month:
            last=int(last_month.group(1))
            if 1<=last<=12:
                end_month=last+1;end_year=year
                if end_month==13:
                    end_month=1;end_year+=1
                return {'start':f'{year:04d}-01-01','end':f'{end_year:04d}-{end_month:02d}-01'}
    months=sorted(set(_named_months(text)))
    if len(months)>=2 and COMPARE_WORDS.search(text):
        # "tháng 1 và tháng 2/2026 so với tháng 12/2025": the whole span, so each month can be set side by side.
        (y1,m1),(y2,m2)=months[0],months[-1]
        end_month,end_year=(1,y2+1) if m2==12 else (m2+1,y2)
        return {'start':f'{y1:04d}-{m1:02d}-01','end':f'{end_year:04d}-{end_month:02d}-01'}
    month_year=re.search(r'tháng\s*(\d{1,2})\s*(?:năm\s*|/)\s*(20\d{2})',text)
    if month_year:
        month=int(month_year.group(1));year=int(month_year.group(2))
        if 1<=month<=12:
            end_month=month+1;end_year=year
            if end_month==13:
                end_month=1;end_year+=1
            return {'start':f'{year:04d}-{month:02d}-01','end':f'{end_year:04d}-{end_month:02d}-01'}
    if len(set(years))==1 and re.search(r'\bnăm\s+(?:dương lịch\s+|lịch\s+)?20\d{2}\b',text) and not re.search(r'tháng|quý|tuần|ngày|đầu năm|cuối năm',text):
        # "năm 2027" alone is the whole calendar year.
        return {'start':f'{year:04d}-01-01','end':f'{year+1:04d}-01-01'}
    return {}


NUMBER_WORDS={'hai':2,'ba':3,'bốn':4,'năm':5,'sáu':6,'bảy':7,'tám':8,'chín':9,'mười':10,'mười một':11}


def _year_part(text: str, year: int) -> dict[str, str]:
    """'nửa đầu năm 2026', '6 tháng cuối năm', 'ba quý đầu năm' as start-inclusive/end-exclusive dates."""
    def month_start(m):  # m in 1..13; 13 is January of the next year
        return f'{year+1:04d}-01-01' if m==13 else f'{year:04d}-{m:02d}-01'
    def count(raw):
        return int(raw) if raw.isdigit() else NUMBER_WORDS.get(raw)
    if re.search(r'nửa đầu năm|nửa năm đầu',text):
        return {'start':month_start(1),'end':month_start(7)}
    if re.search(r'nửa cuối năm|nửa năm sau|nửa sau năm',text):
        return {'start':month_start(7),'end':month_start(13)}
    word=r'(\d{1,2}|mười một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)'
    found=re.search(word+r'\s+quý\s+đầu(?:\s+năm)?',text)
    if found and count(found.group(1)) and 1<=count(found.group(1))<=4:
        return {'start':month_start(1),'end':month_start(count(found.group(1))*3+1)}
    found=re.search(word+r'\s+quý\s+cuối(?:\s+năm)?',text)
    if found and count(found.group(1)) and 1<=count(found.group(1))<=4:
        return {'start':month_start(13-count(found.group(1))*3),'end':month_start(13)}
    found=re.search(word+r'\s+tháng\s+đầu\s+năm',text)
    if found and count(found.group(1)) and 1<=count(found.group(1))<=12:
        return {'start':month_start(1),'end':month_start(count(found.group(1))+1)}
    found=re.search(word+r'\s+tháng\s+cuối\s+năm',text)
    if found and count(found.group(1)) and 1<=count(found.group(1))<=12:
        return {'start':month_start(13-count(found.group(1))),'end':month_start(13)}
    return {}


def _quarters_in(start: str, end: str) -> list[tuple[str, str]]:
    """Calendar quarters that exactly tile [start, end); empty if the period is not whole quarters."""
    a,b=date.fromisoformat(start),date.fromisoformat(end)
    if a.day!=1 or b.day!=1 or (a.month-1)%3 or (b.month-1)%3:
        return []
    out=[];cur=a
    while cur<b:
        nxt=date(cur.year+1,1,1) if cur.month==10 else date(cur.year,cur.month+3,1)
        out.append((cur.isoformat(),nxt.isoformat()));cur=nxt
    return out


PROFIT_TERMS=('lãi gộp','lợi nhuận gộp')
# "số đơn vị bán ra" is units, not orders; "doanh số" is revenue.
ORDER_WORDS=re.compile(r'số đơn(?!\s*vị)|đơn hàng')
UNIT_TERMS=('số lượng sản phẩm','số lượng bán','lượng bán','sản lượng','số đơn vị','đơn vị bán')
COVERAGE_TERMS=('bao phủ','độ phủ','phủ dữ liệu','có dữ liệu','phần còn thiếu','thiếu dữ liệu','dữ liệu có sẵn',
                'dữ liệu thiếu','thiếu ở đầu','thiếu ở cuối','đầu kỳ hay cuối kỳ','có ghi nhận','ghi nhận khoảng',
                'kiểm tra dữ liệu bán hàng','ngoài lịch sử','lịch sử dữ liệu','trọn vẹn','ghi nhận đủ','ghi nhận đầy đủ',
                'đầy đủ chưa','đủ dữ liệu chưa','nằm ngoài dữ liệu','ngoài phạm vi dữ liệu','được lưu',
                'giao dịch nào được','có giao dịch nào','có đơn nào được')
# Tools that describe whole tables rather than a period: their output never answers "what happened in <period>".
TABLE_TOOLS=('get_schema','profile_data','clean_data')
STOCK_ROW=re.compile(r"""['"]name['"]\s*:\s*['"](.+?)['"]\s*,\s*['"]qty['"]\s*:\s*(-?\d+)""")


def _label_stock(text: str, evidence: list[str]) -> str:
    """Put each listed SKU's own quantity right after its name when the answer left it out.

    A 4B model sometimes lists the lowest-stock names under a heading such as "(tồn = 0)", so a
    reader (and the scorer) cannot tell which name holds which quantity. The figure comes from
    the inventory_status rows, never from the model."""
    rows={}
    for item in evidence:
        if 'inventory_status' not in item or 'lowest_stock' not in item: continue
        for name,qty in STOCK_ROW.findall(item):
            rows.setdefault(name.strip(),int(qty))
    if not rows: return text
    names=sorted(rows,key=len,reverse=True)
    out=[]
    for line in text.split('\n'):
        for name in names:
            at=line.find(name)
            if at<0: continue
            end=at+len(name)
            if end<len(line) and (line[end].isalnum()): continue
            if re.search(r'\d',line[end:end+25]): continue
            line=line[:end]+f' (tồn {rows[name]})'+line[end:]
        out.append(line)
    return '\n'.join(out)
CHANNEL_ALIASES={'online':'website','web':'website','website':'website','trực tuyến':'website','store':'store','offline':'store',
                 'cửa hàng':'store','tại cửa hàng':'store','social':'social','mạng xã hội':'social','facebook':'social','tiktok':'social'}


PERIOD_TOOLS={'query_sales','top_bottom','plot_chart','kpi_summary','monthly_sales'}


def _inherit_period(name: str, args: dict, question: str, previous_calls: list[dict], last_day: str | None) -> dict:
    """A later turn that names no period ('chỉ xem kênh trực tuyến thôi') keeps the previous answer's
    period instead of a period the model guessed. Mining tools keep their whole-data default."""
    if name not in PERIOD_TOOLS or _period_from_question(question,last_day):
        return {}
    if re.search(r'\b20\d{2}\b|tháng\s*\d|quý|năm (?:nay|ngoái|trước)|tuần',question.lower()):
        return {}
    for call in reversed(previous_calls):
        earlier=call.get('arguments') or {}
        if earlier.get('start') and earlier.get('end'):
            return {'start':earlier['start'],'end':earlier['end']}
    return {}


def _channel_from_question(text: str) -> str | None:
    """A channel filter only when the question names exactly one channel ('chỉ kênh trực tuyến')."""
    found=set()
    if re.search(r'trực tuyến|\bonline\b|\bwebsite\b|\bweb\b',text): found.add('website')
    if re.search(r'tại cửa hàng|kênh cửa hàng|\boffline\b|mua trực tiếp',text): found.add('store')
    if re.search(r'mạng xã hội|\bsocial\b|facebook|tiktok',text): found.add('social')
    if len(found)==1 and not re.search(r'theo kênh|từng kênh|mỗi kênh|các kênh',text):
        return found.pop()
    return None


def _state_snapshot_day(text: str, evidence: list[str]) -> str:
    """An inventory answer always names the snapshot day it describes ("hiện kho" has no date of its own)."""
    days=[m.group(1) for e in evidence if 'admin.sales.inventory_status' in e
          for m in [re.search(r'"snapshot_day"\s*:\s*"(\d{4}-\d{2}-\d{2})"',e)] if m]
    if not days: return text
    y,m,d=days[0].split('-')
    forms=(days[0],f'{int(d)}/{int(m)}/{y}',f'{d}/{m}/{y}',f'{int(d)} tháng {int(m)} năm {y}')
    if any(f in text for f in forms): return text
    note=f'Ngày snapshot tồn kho: {d}/{m}/{y}.'
    return re.sub(r'^(\s*Phát hiện:\s*)',lambda x:x.group(1)+note+' ',text,count=1) if re.match(r'\s*Phát hiện:',text) else note+'\n'+text


# Longer phrases first: "card màn hình" is a graphics card, not a monitor.
CATEGORY_WORDS=(
    ('video-card',r'card đồ họa|card đồ hoạ|card màn hình|\bvga\b|\bgpu\b|video-card'),
    ('internal-hard-drive',r'ổ cứng|\bssd\b|\bhdd\b|internal-hard-drive'),
    ('power-supply',r'bộ nguồn|nguồn máy tính|\bpsu\b|power-supply'),
    ('motherboard',r'bo mạch chủ|mainboard|motherboard'),
    ('laptop',r'\blaptop\b|máy tính xách tay'),
    ('monitor',r'màn hình|\bmonitor\b'),
    ('memory',r'\bram\b|bộ nhớ trong|\bmemory\b'),
    ('cpu',r'\bcpu\b|vi xử lý|bộ xử lý'),
    ('mouse',r'\bchuột\b|\bmouse\b'),
    ('case',r'vỏ case|vỏ máy|thùng máy|\bcase\b'),
)
CATEGORY_GROUPING=re.compile(r'theo danh mục|từng danh mục|mỗi danh mục|các danh mục|giữa các danh mục|theo nhóm hàng|danh mục nào')


def _category_from_question(text: str) -> str | None:
    """A category filter only when the question names exactly one category and is not grouping by category."""
    if CATEGORY_GROUPING.search(text):
        return None
    found=set()
    for name,pattern in CATEGORY_WORDS:
        if re.search(pattern,text):
            found.add(name)
            text=re.sub(pattern,' ',text)
    return found.pop() if len(found)==1 else None


MONTH_MENTION=re.compile(r'tháng\s*(\d{1,2})(?:\s*(?:/|năm)\s*(20\d{2}))?(?!\d)')
COMPARE_WORDS=re.compile(r'so với|so sánh|\bvới tháng|\bvà tháng')


def _named_months(text: str) -> list[tuple[int, int]]:
    """Every 'tháng M[/YYYY]' in order; a month without a year takes the next stated year, else the previous one."""
    raw=[(int(m),int(y) if y else None) for m,y in MONTH_MENTION.findall(text) if 1<=int(m)<=12]
    out=[]
    for i,(m,y) in enumerate(raw):
        if y is None:
            y=next((yy for _,yy in raw[i+1:] if yy),None) or next((yy for _,yy in reversed(raw[:i]) if yy),None)
        if y is None:
            return []
        out.append((y,m))
    return out


COUNT_WORDS={'một':1,'hai':2,'ba':3,'bốn':4,'năm':5,'sáu':6,'bảy':7,'tám':8,'chín':9,'mười':10}
COUNTED=re.compile(r'(?<!\w)(\d{1,2}|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+(?:sku|sản phẩm|mã|mặt hàng|danh mục|hãng|nhóm)(?!\w)')


def _count_from_question(text: str) -> int | None:
    """'năm SKU ít hàng nhất', 'top 3 sản phẩm': how many rows were asked for ('năm 2026' is a year, not 5)."""
    found=COUNTED.search(text) or re.search(r'(?<!\w)top\s*(\d{1,2})(?!\d)',text)
    if not found:
        return None
    raw=found.group(1)
    value=int(raw) if raw.isdigit() else COUNT_WORDS.get(raw)
    return value if value and 1<=value<=50 else None


def _normalize_tool_args(name: str, args: dict, question: str, last_day: str | None = None) -> dict:
    """Correct only high-confidence lexical aliases before schema validation/tool execution."""
    normalized=dict(args)
    text=question.lower()
    if name in {'inventory_status','top_bottom'}:
        count=_count_from_question(text)
        if count:
            normalized['limit']=count
    if name in {'query_sales','top_bottom','plot_chart','kpi_summary','monthly_sales','basket_rules','customer_segments'}:
        normalized.update(_period_from_question(question,last_day))
    if name=='basket_rules':
        if any(term in text for term in ('sku','mã hàng','sản phẩm nào','từng sản phẩm')):
            normalized['level']='sku'
        elif any(term in text for term in ('danh mục','nhóm hàng','loại hàng')):
            normalized['level']='category'
    if name=='inventory_status':
        stated=None
        date_match=re.search(r'\b(\d{1,2})/(\d{1,2})/(20\d{2})\b',text)
        iso_match=re.search(r'\b(20\d{2})-(\d{2})-(\d{2})\b',text)
        try:
            if date_match:
                day,month,year=map(int,date_match.groups());stated=date(year,month,day)
            elif iso_match:
                stated=date.fromisoformat(iso_match.group(0))
        except ValueError:
            stated=None
        if stated:
            # "ảnh chụp kho mới nhất trước ngày X" is the snapshot of the day before X.
            if re.search(r'trước\s+(?:ngày|mốc)',text):
                stated=date.fromordinal(stated.toordinal()-1)
            normalized['as_of']=stated.isoformat()
        elif not normalized.get('as_of'):
            normalized.pop('as_of',None)
        if any(term in text for term in ('theo danh mục','từng danh mục','mỗi danh mục','các danh mục','theo nhóm hàng','từng nhóm hàng')):
            normalized['group_by']='category'
        elif 'sku' in text or 'từng sản phẩm' in text or 'mã hàng' in text:
            normalized['group_by']='sku'
    if name=='query_sales':
        channel=_channel_from_question(text) or CHANNEL_ALIASES.get(str(normalized.get('channel') or '').lower().strip())
        if channel:
            normalized['channel']=channel
    if name in {'query_sales','top_bottom','plot_chart'}:
        mentions_revenue='doanh thu' in text or 'doanh số' in text
        mentions_profit=any(term in text for term in PROFIT_TERMS)
        if mentions_revenue != mentions_profit:
            if mentions_profit:
                normalized['metric']='gross_profit'
            elif mentions_revenue:
                normalized['metric']='revenue'
        if ORDER_WORDS.search(text) and not any(term in text for term in ('giá trị đơn','giá trị đơn hàng','đơn trung bình')):
            normalized['metric']='orders'
        elif any(term in text for term in UNIT_TERMS):
            normalized['metric']='units'
    if name=='query_sales':
        if any(term in text for term in ('theo từng tháng','mỗi tháng','theo tháng')):
            normalized['group_by']='month'
        elif any(term in text for term in ('theo danh mục','từng danh mục','giữa các danh mục')):
            normalized['group_by']='category'
        elif any(term in text for term in ('theo sku','từng sku','mỗi sku')):
            normalized['group_by']='sku'
        elif any(term in text for term in ('theo từng kênh','theo kênh','mỗi kênh','từng kênh')):
            normalized['group_by']='channel'
    if name in {'query_sales','plot_chart'}:
        # "doanh thu laptop từng tháng": the model has dropped the filter and charted the whole shop.
        # "riêng mảng card màn hình": grouped by category with an invented value ("card screen") -> fix the value.
        # Grouped by category with no filter is left alone: "laptop chiếm bao nhiêu %" needs every category.
        # _category_from_question returns None when the question itself groups by or compares categories.
        grouped_unfiltered=normalized.get('group_by')=='category' and not normalized.get('category')
        category=None if grouped_unfiltered else _category_from_question(text)
        if category:
            normalized['category']=category
    if name=='inventory_status' and re.search(r'nhập thêm|nhập hàng|đặt thêm|cần nhập|nên nhập',text) and 'danh mục' not in text:
        normalized['group_by']='sku'  # restocking is decided per SKU: stock, 30-day sales, days left
    if name=='plot_chart':
        if 'đường' in text:
            normalized['chart_type']='line'
        elif 'cột' in text:
            normalized['chart_type']='bar'
    return normalized


def _drop_untraced(text: str, bad: list[str]) -> str:
    """Last resort after the rewrite: cut a bracketed aside holding a figure no tool returned
    ("(tổng 386 khách)"), and drop a suggestion line that still holds one. Evidence lines stay;
    the service then flags any figure left there."""
    for figure in bad:
        text=re.sub(r'\s*\([^()\n]*'+re.escape(figure)+r'[^()\n]*\)','',text)
    head,mark,tail=text.partition('Gợi ý')
    if mark:
        kept=[line for line in tail.split('\n') if not any(figure in line for figure in bad) or not line.lstrip().startswith('-')]
        text=head+mark+'\n'.join(kept)
    return text


def _clamp_limit(tool_obj, args: dict) -> dict:
    """A 'limit' outside the tool's bounds (the model asked basket_rules for 100) is clamped, not an error."""
    field=getattr(tool_obj,'args_schema',None) and tool_obj.args_schema.model_fields.get('limit')
    if not field or not isinstance(args.get('limit'),int):
        return args
    low=next((m.ge for m in field.metadata if getattr(m,'ge',None) is not None),None)
    high=next((m.le for m in field.metadata if getattr(m,'le',None) is not None),None)
    value=args['limit']
    if high is not None: value=min(value,high)
    if low is not None: value=max(value,low)
    return dict(args,limit=value)


def make_tools(database: str | Path, output_directory: str | Path):
    """Build server-bound tools; paths are never exposed as model arguments."""
    db = str(Path(database).resolve())
    charts = str(Path(output_directory).resolve())
    coverage = data_coverage(db)

    def outside(start: str, end: str):
        """A period with no ledger rows is reported as missing data, never as zero sales."""
        if not coverage:
            return dict(status='no_data',message='Nguồn dữ liệu chưa có bút toán bán hàng nào.')
        first,last=coverage
        try:
            sales._range(start,end)
        except ValueError:
            return None  # the tool itself reports the invalid range
        if end<=first or start>last:
            return dict(status='no_data_in_period',requested=dict(start_inclusive=start,end_exclusive=end),
                        data_coverage=dict(first_day=first,last_day=last),
                        message=f'Không có dữ liệu cho kỳ {start} đến trước {end}. Dữ liệu hiện có từ {first} đến {last}; không được suy ra hay ước lượng số cho kỳ này.')
        return None

    def with_coverage(result: dict, start: str, end: str) -> dict:
        first,last=coverage
        after_last=date.fromordinal(date.fromisoformat(last).toordinal()+1).isoformat()
        gaps=[]
        if start<first:
            gaps.append(f'thiếu đầu kỳ: {start} đến trước {first}')
        if end>after_last:
            gaps.append(f'thiếu cuối kỳ: {after_last} đến trước {end}')
        if gaps:
            covered=f' Tổng phần có dữ liệu (total_value): {result["total_value"]}.' if isinstance(result.get('total_value'),(int,float)) else ''
            result['coverage_note']=(f'Kỳ hỏi chỉ được phủ một phần: dữ liệu có từ {first} đến {last}; '+'; '.join(gaps)+
                                     '. Số liệu chỉ tính phần có dữ liệu.'+covered)
        return result

    def run(start: str, end: str, compute):
        blocked=outside(start,end)
        if blocked:
            return _compact(blocked)
        return _compact(with_coverage(compute(),start,end))

    def full_period(start, end):
        if start and end:
            return start,end
        first,last=coverage
        return first,date.fromordinal(date.fromisoformat(last).toordinal()+1).isoformat()

    class PeriodArgs(BaseModel):
        model_config = ConfigDict(extra='forbid')
        start: str = Field(description='Ngày bắt đầu YYYY-MM-DD, tính gồm ngày này. Ví dụ 2026-09-01.')
        end: str = Field(description='Ngày kết thúc YYYY-MM-DD, không gồm ngày này. Ví dụ 2026-10-01.')

    class QueryArgs(PeriodArgs):
        metric: Literal['revenue','gross_profit','units','orders'] = Field(description='revenue=doanh thu; gross_profit=lãi gộp; units=số lượng sản phẩm bán; orders=số đơn hàng.')
        group_by: Literal['month','sku','category','channel'] = Field(description='Chiều nhóm dữ liệu.')
        category: str | None = Field(default=None, description='Lọc danh mục chính xác nếu có.')
        channel: Literal['store','website','social'] | None = Field(default=None, description='Lọc kênh nếu có: store=tại cửa hàng, website=trực tuyến/online, social=mạng xã hội.')
        limit: int = Field(default=100, ge=1, le=500)

    class RankArgs(PeriodArgs):
        by: Literal['revenue','units','gross_profit'] = 'revenue'
        limit: int = Field(default=10, ge=1, le=100)

    class TopBottomArgs(PeriodArgs):
        dimension: Literal['sku','category','brand']
        metric: Literal['revenue','gross_profit','units'] = Field(description='revenue=doanh thu; gross_profit=lãi gộp; units=số lượng sản phẩm bán.')
        limit: int = Field(default=5, ge=1, le=50)

    class DateArgs(BaseModel):
        model_config = ConfigDict(extra='forbid')
        as_of: str | None = Field(default=None, description='Ngày chốt YYYY-MM-DD; bỏ trống để lấy snapshot mới nhất.')
        group_by: Literal['sku','category'] = Field(default='sku', description='sku=từng mã hàng; category=tổng theo danh mục.')
        limit: int = Field(default=100, ge=1, le=100)

    class NoArgs(BaseModel):
        model_config = ConfigDict(extra='forbid')

    class ChartArgs(PeriodArgs):
        metric: Literal['revenue','gross_profit','units','orders'] = Field(description='revenue=doanh thu; gross_profit=lãi gộp; units=số lượng sản phẩm bán; orders=số đơn hàng.')
        group_by: Literal['month','sku','category','channel'] = Field(description='Chiều nhóm; line bắt buộc month.')
        chart_type: Literal['line','bar'] = Field(default='bar',description='line=biểu đồ đường; bar=biểu đồ cột.')
        category: str | None = Field(default=None, description='Lọc danh mục chính xác nếu có.')

    class OptionalPeriodArgs(BaseModel):
        model_config = ConfigDict(extra='forbid')
        start: str | None = Field(default=None, description='Ngày bắt đầu YYYY-MM-DD; bỏ trống để dùng toàn bộ dữ liệu.')
        end: str | None = Field(default=None, description='Ngày kết thúc YYYY-MM-DD, không gồm ngày này; bỏ trống để dùng toàn bộ dữ liệu.')

    class BasketArgs(OptionalPeriodArgs):
        level: Literal['category','sku'] = Field(default='category', description='category=nhóm hàng; sku=từng mã sản phẩm.')
        limit: int = Field(default=10, ge=1, le=20)

    @tool(args_schema=PeriodArgs)
    def monthly_sales(start: str, end: str) -> str:
        """Dùng cho báo cáo nhiều chỉ tiêu theo từng tháng, gồm doanh thu, lãi gộp, chi phí và đơn."""
        return run(start,end,lambda: sales.monthly_sales(db,start,end))

    @tool(args_schema=QueryArgs)
    def query_sales(metric: str, group_by: str, start: str, end: str, category: str | None=None, channel: str | None=None, limit: int=100) -> str:
        """Dùng khi cần một chỉ tiêu được chia theo tháng, SKU, danh mục hoặc kênh, ví dụ doanh thu theo danh mục hay số đơn theo kênh. Ngày đầu được tính, ngày cuối bị loại trừ."""
        return run(start,end,lambda: breakdown(metric,group_by,start,end,category,channel,limit))

    def breakdown(metric,group_by,start,end,category,channel,limit):
        """query_sales plus the total and each group's share, so the model never computes them; SKU
        rows carry product names and are capped so the result is never cut mid-row."""
        result=sales.query_sales(db,metric,group_by,start,end,category=category,channel=channel,limit=500)
        rows=result['rows']
        # One order can hold several categories or SKUs, so order counts only add up by month/channel.
        additive=metric!='orders' or group_by in ('month','channel')
        total=sum(r['value'] or 0 for r in rows)
        names={}
        if group_by=='sku' and rows:
            with sales._connect(db) as con:
                names={r['sku']:r['name'] for r in con.execute('SELECT sku,name FROM products')}
        shown=rows[:min(limit,20) if group_by=='sku' else limit]
        listed=[]
        for r in shown:
            row={'group_value':names.get(r['group_value'],r['group_value'])[:48] if group_by=='sku' else r['group_value'],'value':r['value']}
            if additive and total:
                row['share_percent']=round(r['value']/total*100,1)
            listed.append(row)
        result['rows']=listed
        if additive:
            result['total_value']=total
            result['share_note']='share_percent = giá trị nhóm / total_value * 100, tính trên toàn bộ nhóm'
        if len(shown)<len(rows):
            result['rows_listed']=f'{len(shown)} nhóm đầu trên {len(rows)}; total_value tính trên tất cả'
        return result

    @tool(args_schema=NoArgs)
    def get_schema() -> str:
        """Xem các bảng, cột và phạm vi ngày của nguồn bán hàng đã cấu hình. Không trả dữ liệu khách hàng."""
        return _compact(sales.get_schema(db))

    @tool(args_schema=NoArgs)
    def profile_data() -> str:
        """Kiểm tra số dòng, ô trống, nhóm khóa trùng và khoảng giá trị số của các bảng được phép."""
        return _compact(sales.profile_data(db))

    @tool(args_schema=NoArgs)
    def clean_data() -> str:
        """Xem trước vấn đề dữ liệu; tool này không sửa nguồn, không nhập hoặc xóa dữ liệu."""
        return _compact(sales.clean_data(db,strategy='preview'))

    @tool(args_schema=PeriodArgs)
    def kpi_summary(start: str, end: str) -> str:
        """Dùng cho KPI tổng quát của một khoảng thời gian (doanh thu, lãi gộp, số đơn, tỷ lệ hàng trả lại, mục tiêu doanh thu tháng) và so sánh kỳ trước/cùng kỳ; không dùng để chia số liệu theo danh mục hoặc kênh."""
        return run(start,end,lambda: labelled_kpis(start,end))

    def monthly_target(start: str, end: str, revenue) -> dict | None:
        """Revenue target of the whole calendar months in [start, end), from monthly_targets."""
        a,b=date.fromisoformat(start),date.fromisoformat(end)
        if a.day!=1 or b.day!=1:
            return None
        months=[]
        y,m=a.year,a.month
        while (y,m)<(b.year,b.month):
            months.append(f'{y:04d}-{m:02d}');y,m=(y+1,1) if m==12 else (y,m+1)
        with sales._connect(db) as con:
            try:
                found=dict(con.execute(f'SELECT month,revenue FROM monthly_targets WHERE month IN ({",".join("?"*len(months))})',months).fetchall())
            except sqlite3.OperationalError:
                return None
        if not months or set(found)!=set(months):
            return None
        target=sum(found.values())
        return dict(months=months,target_revenue=target,actual_revenue=revenue,
                    achieved_percent=round(revenue/target*100,1) if target else None,
                    met=revenue>=target,source='monthly_targets')

    def labelled_kpis(start: str, end: str) -> dict:
        """kpi_summary with every comparison window dated and labelled, missing windows marked, and
        percentage changes computed here, so the model never has to work out which period is which."""
        raw=sales.kpi_summary(db,start,end)
        a,b=date.fromisoformat(start),date.fromisoformat(end)
        previous=(date.fromordinal(a.toordinal()-(b-a).days).isoformat(),start)
        try:
            last_year=(a.replace(year=a.year-1).isoformat(),b.replace(year=b.year-1).isoformat())
        except ValueError:
            last_year=None

        def block(label,window,values):
            if window is None or values is None:
                return dict(label=label,status='không tính được')
            shown=dict(label=label,period=f'{window[0]} đến trước {window[1]}')
            if outside(*window):
                return dict(shown,status='không có dữ liệu cho kỳ này')
            shown.update({k:(round(v,2) if isinstance(v,float) else v) for k,v in values.items()})
            if window[0]<coverage[0]:
                shown['coverage_note']=f'chỉ có dữ liệu từ {coverage[0]}'
            return shown

        def changes(current,other):
            if 'revenue' not in other:
                return 'không so được: kỳ so sánh không có dữ liệu'
            return {k:(round((current[k]-other[k])/abs(other[k])*100,1) if other.get(k) else None)
                    for k in ('revenue','gross_profit','orders')}

        current=block('kỳ được hỏi',(start,end),raw['current'])
        prior=block('kỳ liền trước, cùng số ngày',previous,raw['previous_equal_days'])
        year_ago=block('cùng kỳ năm trước',last_year,raw['year_ago'])
        target=monthly_target(start,end,raw['current']['revenue'])
        return dict(tool='admin.sales.kpi_summary',source=raw['source'],current=current,previous_period=prior,
                    same_period_last_year=year_ago,
                    **({'revenue_target':target} if target else {}),
                    change_percent=dict(vs_previous_period=changes(current,prior),vs_same_period_last_year=changes(current,year_ago),
                                        formula='(kỳ được hỏi - kỳ so sánh) / kỳ so sánh * 100, làm tròn 1 chữ số'),
                    caveat='Chỉ dùng nhãn và kỳ ghi trong từng khối; không đổi nhãn kỳ. So sánh theo số ngày lịch bằng nhau, chưa hiệu chỉnh mùa vụ.')

    @tool(args_schema=TopBottomArgs)
    def top_bottom(dimension: str, metric: str, start: str, end: str, limit: int=5) -> str:
        """Dùng để xếp hạng cao nhất/thấp nhất theo SKU, danh mục hoặc hãng; chỉ tiêu gồm doanh thu, lãi gộp và số lượng."""
        return run(start,end,lambda: named_ranks(sales.top_bottom(db,dimension,metric,start,end,limit=limit)))

    def named_ranks(result):
        """SKU ranks show product names (a 64-character hash means nothing to the admin)."""
        if result.get('dimension')!='sku':
            return result
        with sales._connect(db) as con:
            names={r['sku']:r['name'] for r in con.execute('SELECT sku,name FROM products')}
        for side in ('top','bottom'):
            result[side]=[dict(r,label=names.get(r['label'],r['label'])[:48]) for r in result[side]]
        return result

    @tool(args_schema=DateArgs)
    def inventory_status(as_of: str | None=None, group_by: str='sku', limit: int=100) -> str:
        """Xem tồn kho theo snapshot gần nhất (từng SKU hoặc tổng theo danh mục) và tốc độ bán 30 ngày; không tự đề xuất nhập hàng."""
        full=sales.inventory_status(db,as_of,limit=500)
        rows=full.get('rows',[])
        if not rows:
            return _compact(dict(full,status='no_data',message='Không có snapshot tồn kho tới ngày này.'))
        if group_by=='category':
            with sales._connect(db) as con:
                category={r['sku']:r['category'] for r in con.execute('SELECT sku,category FROM products')}
            groups={}
            for r in rows:
                g=groups.setdefault(category.get(r['sku'],'không rõ'),dict(units=0,value_vnd=0,skus=0,out_of_stock_skus=0))
                g['units']+=r['quantity'];g['value_vnd']+=r['value'] or 0;g['skus']+=1;g['out_of_stock_skus']+=r['quantity']<=0
            ordered=sorted(groups.items(),key=lambda kv:(-kv[1]['units'],kv[0]))
            # Named outright: a 4B model listing ten categories has called the first one listed "the most".
            by_value=max(groups.items(),key=lambda kv:(kv[1]['value_vnd'],kv[0]))
            return _compact(dict(tool=full['tool'],snapshot_day=full['latest_snapshot_day'],requested_as_of=as_of,group_by='category',
                                 sku_count=len(rows),total_units=sum(r['quantity'] for r in rows),
                                 total_value_vnd=sum(r['value'] or 0 for r in rows),
                                 most_units=dict(category=ordered[0][0],units=ordered[0][1]['units']),
                                 most_value=dict(category=by_value[0],value_vnd=by_value[1]['value_vnd']),
                                 categories=[dict(category=name,**values) for name,values in ordered],
                                 note='Danh mục xếp theo số đơn vị tồn giảm dần; giữ nguyên tên danh mục khi trả lời.'))
        # Totals over every SKU; only the lowest-stock rows are listed, short enough never to be cut.
        listed=[]
        view=dict(tool=full['tool'],snapshot_day=full['latest_snapshot_day'],requested_as_of=as_of,
                  sku_count=len(rows),out_of_stock_skus=sum(r['quantity']<=0 for r in rows),
                  low_stock_skus_1_to_2=sum(0<r['quantity']<=2 for r in rows),
                  total_units=sum(r['quantity'] for r in rows),total_value_vnd=sum(r['value'] or 0 for r in rows),
                  lowest_stock=listed,
                  caveat='sold_30d = số bán ròng 30 ngày tới ngày snapshot; days_left = tồn / tốc độ bán ngày, null nếu không bán. Không phải đề xuất nhập hàng.')
        for r in rows[:min(limit,10)]:
            listed.append(dict(name=r['name'][:48],qty=r['quantity'],sold_30d=r['units_sold_last_30_days'],
                               days_left=(_plain(r["days_of_inventory"]) if r['days_of_inventory'] is not None else None)))
            if len(_json(view))>MAX_TOOL_RESULT_CHARS-120:
                listed.pop();break
        view['listed']=f'{len(listed)} SKU tồn thấp nhất trên tổng {len(rows)} SKU'
        return _compact(view)

    @tool(args_schema=ChartArgs)
    def plot_chart(metric: str, group_by: str, start: str, end: str, chart_type: str='bar', category: str | None=None) -> str:
        """Vẽ line theo tháng hoặc bar theo nhóm; trả số điểm của biểu đồ, không nhúng dữ liệu lớn."""
        def draw():
            result=sales.plot_chart(db,chart_type,metric,group_by,start,end,output_directory=charts,category=category)
            result.pop('artifact',None)  # server file path; the web gets chart data instead
            result['chart_ready']=True
            # The values drawn, so the written answer can describe the chart instead of only its size.
            rows=sales.query_sales(db,metric,group_by,start,end,category=category,limit=500)['rows']
            if group_by=='month':
                rows=sorted(rows,key=lambda row:row['group_value'])
            result['rows']=rows[:24]
            if len(rows)>24:
                result['rows_note']=f'Chỉ liệt kê 24/{len(rows)} nhóm đầu; biểu đồ có đủ.'
            return result
        return run(start,end,draw)

    @tool(args_schema=BasketArgs)
    def basket_rules(start: str | None=None, end: str | None=None, level: str='category', limit: int=10) -> str:
        """Dùng khi hỏi sản phẩm/nhóm hàng nào thường được mua kèm nhau trong cùng đơn (luật kết hợp Apriori, có support/confidence/lift)."""
        start,end=full_period(start,end)
        def compute():
            orders=[o for o in mining.retained_orders(db,start,end) if o['skus'] and o['revenue']>0]
            key='skus' if level=='sku' else 'categories'
            found=mining.apriori([o[key] for o in orders])
            rules=[{k:(round(v,4) if isinstance(v,float) else v) for k,v in rule.items()
                    if k not in ('transactions','antecedent_count','consequent_count')}
                   for rule in found['rules'][:limit]]
            # The whole-data default keeps the validated four-quarter check (task 85) below.
            quarters=_quarters_in(start,end) if (start,end)!=full_period(None,None) else []
            in_period=None
            if len(quarters)>=2:
                # Asked about several whole quarters: mine each quarter of THIS period with the same
                # thresholds and count the rules that qualify in every one of them.
                per=[]
                for q_start,q_end in quarters:
                    q_orders=[o for o in mining.retained_orders(db,q_start,q_end) if o['skus'] and o['revenue']>0]
                    q_found=mining.apriori([o[key] for o in q_orders])
                    per.append((q_start,q_end,q_found['transactions'],{(tuple(r['antecedent']),tuple(r['consequent'])) for r in q_found['rules']}))
                common=set.intersection(*[p[3] for p in per])
                in_period=dict(quarters=[dict(period=f'{a} đến trước {b}',transactions=n,rules_found=len(s)) for a,b,n,s in per],
                               rules_in_every_quarter=len(common),
                               rules_in_every_quarter_list=[' + '.join(a)+' → '+' + '.join(c) for a,c in sorted(common)][:10],
                               definition='Một luật được tính khi đạt cùng ngưỡng support/confidence/lift trong từng quý của kỳ hỏi.')
                for rule in rules:
                    rule['in_every_quarter_of_period']=(tuple(rule['antecedent']),tuple(rule['consequent'])) in common
            elif level=='category':
                stability=_basket_stability(db)
                for rule in rules:
                    rule['quarterly_check']=stability.get((tuple(rule['antecedent']),tuple(rule['consequent'])),'chưa kiểm theo quý')
            result=dict(tool='admin.mining.basket_rules',source='orders + order_items, trừ hàng trả trước ngày cuối kỳ',
                        level=level,period=dict(start_inclusive=start,end_exclusive=end),
                        transactions=found['transactions'],multi_item_transactions=found['multi_item_transactions'],
                        thresholds=dict(min_support=found['min_support'],min_count=found['effective_min_count'],min_confidence=found['min_confidence']),
                        rules_found=len(found['rules']),quarter_check_in_period=in_period,rules=rules,
                        caveat='Lift là mức liên kết, không phải quan hệ nhân quả hay dự báo doanh thu combo. '+(
                            'Không có luật nào đạt ngưỡng; ngưỡng không được tự hạ. ' if not found['rules'] else '')+SYNTHETIC_NOTE)
            # List fewer rules rather than let the result be cut mid-JSON (rules_found keeps the total).
            while len(_json(result))>MAX_TOOL_RESULT_CHARS-80 and len(result['rules'])>1:
                result['rules'].pop()
                result['rules_listed']=f"{len(result['rules'])} luật đầu trên {result['rules_found']}"
            return result
        return run(start,end,compute)

    @tool(args_schema=OptionalPeriodArgs)
    def customer_segments(start: str | None=None, end: str | None=None) -> str:
        """Dùng khi hỏi phân khúc/phân cụm khách hàng theo RFM (gần đây, tần suất, giá trị mua) bằng K-Means; chỉ trả hồ sơ cụm tổng hợp, không trả khách cụ thể."""
        start,end=full_period(start,end)
        def compute():
            features=mining.rfm_features(mining.retained_orders(db,start,end),end)
            found=mining.cluster_rfm(features)
            # Field names say what each median measures; 'monetary' alone was read as revenue per order.
            names={'median_recency_days':'median_days_since_last_purchase','median_frequency_orders':'median_orders_per_customer',
                   'median_monetary_vnd':'median_total_spend_per_customer_vnd'}
            # Whole numbers go out as ints: "27500000.0" was copied as 275.000.000,0 → 2.750.000.000.
            clusters=[{names.get(k,k):(_plain(v) if isinstance(v,float) else v) for k,v in c.items()} for c in found.get('clusters',[])]
            return dict(tool='admin.mining.customer_segments',source='orders + order_items, trừ hàng trả trước ngày cuối kỳ',
                        period=dict(start_inclusive=start,end_exclusive=end),status=found['status'],
                        customers=found['customers'],selected_k=found.get('selected_k'),
                        silhouette=round(found['silhouette'],3) if 'silhouette' in found else None,
                        clusters=clusters,
                        definitions=dict(recency='số ngày từ lần mua cuối tới cuối kỳ',frequency='số đơn giữ lại',monetary='doanh thu đơn trừ hoàn tiền (VND)'),
                        temporal_check=_rfm_stability(db),
                        caveat='Số thứ tự cụm là nhãn tùy ý; silhouette chỉ so các K đã thử (2..6), không chứng minh phân khúc kinh doanh thật. '
                               'temporal_check so phân cụm hai nửa năm trên khách chung: nếu không ổn định thì chỉ dùng cụm để mô tả, '
                               'không gán khách vào nhóm cố định hay chạy chiến dịch theo cụm. '+SYNTHETIC_NOTE)
        return run(start,end,compute)

    return {
        'data': [get_schema,profile_data,clean_data,query_sales],
        'analysis': [monthly_sales,kpi_summary,top_bottom],
        'inventory': [inventory_status],
        'chart': [plot_chart],
        'mining': [basket_rules,customer_segments],
    }


def build_analytics_graph(database, output_directory, *, model_name='qwen3:4b', base_url='http://localhost:11434'):
    """Create an explicit router -> bounded tool executor -> evidence summarizer graph."""
    try:
        from langchain_ollama import ChatOllama
    except ImportError as exc:
        raise RuntimeError('Cài dependencies đã khóa trong AI/requirements.txt để dùng agent Ollama.') from exc
    # num_predict caps every reply: one rambling generation otherwise holds the single Ollama slot
    # (OLLAMA_NUM_PARALLEL=1) for minutes and every later request queues behind it. 900 cut a
    # nine-month report at month 7; 1600 fits it and still ends a runaway in about 20 s.
    llm=ChatOllama(model=model_name,base_url=base_url,temperature=0.1,num_ctx=8192,num_predict=1600,keep_alive='30m',reasoning=False,client_kwargs={'timeout':60.0})
    grouped_tools=make_tools(database,output_directory)
    tool_group={t.name:group for group,ts in grouped_tools.items() for t in ts}
    coverage=data_coverage(database)
    last_day=coverage[1] if coverage else None
    summaries={g:'; '.join(f'{t.name}: {t.description}' for t in ts) for g,ts in grouped_tools.items()}
    router=llm.with_structured_output(RouterDecision)
    route_instructions=(
        'Phân loại câu hỏi admin vào đúng nhóm tool. Chỉ chọn nhóm, không tính số. '
        'QUY TẮC ƯU TIÊN CAO NHẤT: nếu người dùng yêu cầu vẽ, plot, biểu đồ, đồ thị, chart, đường hoặc cột thì chọn chart, '
        'kể cả khi câu hỏi đồng thời có doanh thu/lãi gộp và danh mục/kênh/tháng; không chọn data hay analysis. '
        'Sau đó áp dụng: '
        '2) inventory nếu hỏi tồn kho; '
        '3) data nếu cần một chỉ tiêu được chia theo tháng, SKU, danh mục hoặc kênh, kể cả yêu cầu so sánh từng danh mục/kênh '
        '(ví dụ doanh thu theo danh mục, lãi gộp từng danh mục, số đơn theo kênh); '
        '4) analysis cho KPI tổng quát, xếp hạng cao/thấp, hoặc báo cáo nhiều chỉ tiêu theo tháng; '
        '5) mining nếu hỏi sản phẩm/nhóm hàng thường mua kèm nhau, hoặc phân khúc/phân cụm khách hàng. '
        'Các tool theo nhóm: '+_json(summaries)
    )
    coverage_text=(f'Dữ liệu có từ {coverage[0]} đến {coverage[1]}. Câu hỏi không nêu năm thì dùng tháng/quý gần nhất có dữ liệu. ' if coverage else '')
    execution_instructions=(
        'Với mọi yêu cầu admin nằm trong phạm vi các tool được cung cấp, bắt buộc gọi ít nhất một tool; không tự trả lời thay tool. '
        'Nếu yêu cầu xem trước hoặc rà vấn đề dữ liệu, gọi clean_data bằng đối tượng rỗng. Chỉ gọi tool thuộc nhóm được cung cấp; mọi số liệu phải do tool tính. '
        'Ánh xạ metric: doanh thu=revenue, lãi gộp=gross_profit, số lượng sản phẩm bán=units, số đơn/đơn hàng=orders. '
        'Với tháng M năm YYYY: start là ngày đầu tháng M, end là ngày đầu tháng kế tiếp (end không tính vào khoảng); '
        'ví dụ tháng 2/2026 là 2026-02-01 đến 2026-03-01. Nếu hỏi từ tháng M đến hết tháng N, end là ngày đầu tháng N+1 '
        '(ví dụ hết tháng 9/2026 là 2026-10-01). Với quý I: 01-01 đến 04-01; quý II: 04-01 đến 07-01; '
        'quý III: 07-01 đến 10-01; quý IV: 10-01 đến 01-01 năm sau. Không dịch kỳ lùi một tháng. '
        'Dùng query_sales khi lấy một metric theo chiều nhóm/lọc; dùng top_bottom khi yêu cầu xếp hạng cao nhất/thấp nhất; '
        'dùng monthly_sales cho báo cáo nhiều metric theo tháng. Nếu yêu cầu vẽ đường thì chart_type=line, vẽ cột thì chart_type=bar. '
        'get_schema, profile_data và clean_data không nhận tham số; gọi bằng đối tượng rỗng. '
        'basket_rules và customer_segments: bỏ trống start/end nếu người dùng không nêu kỳ. '+coverage_text
    )

    def route(state: AgentState):
        recent=_trim(state.get('messages',[]))
        question=next((str(m.content) for m in reversed(state.get('messages',[])) if isinstance(m,HumanMessage)),'')
        text=question.lower()
        earlier=sum(isinstance(m,HumanMessage) for m in state.get('messages',[]))-1
        refusal=out_of_scope(question,earlier)
        fresh={'refusal':None,'forced_call':None,'steps':0,'errors':0,'tool_results':[],'executed_calls':[]}
        if refusal:
            return dict(fresh,group='outside',refusal=refusal)
        previous=state.get('previous_calls') or []
        if earlier>0 and previous and CARRY.search(text) and len(text.split())<=10 and not any(term in text for term in BASKET_TERMS+SEGMENT_TERMS+('vẽ','biểu đồ','tồn kho')):
            # "Còn tháng 8 thì sao?": same tool and arguments as the last answer; normalisation
            # below changes only what this question names (period, metric, grouping).
            last=previous[-1]
            return dict(fresh,group=tool_group[last['tool']],forced_call={'name':last['tool'],'args':dict(last['arguments'])})
        if any(term in text for term in BASKET_TERMS+SEGMENT_TERMS):
            # Unambiguous wording: skip the model call (and its latency) for routing.
            return dict(fresh,group='mining')
        period=_period_from_question(question,last_day)
        if period and any(term in text for term in COVERAGE_TERMS):
            # "Is this period covered?" is answered by the sales query itself: its coverage note says
            # which part of the period has data; schema/profile tools only describe whole tables.
            return dict(fresh,group='data',forced_call={'name':'query_sales','args':dict(metric='revenue',group_by='month',**period)})
        metric=('gross_profit' if any(term in text for term in PROFIT_TERMS) and not ('doanh thu' in text or 'doanh số' in text)
                else 'orders' if ORDER_WORDS.search(text) else 'revenue')
        if period and re.search(r'kênh nào|kênh bán nào',text):
            # Channels are ranked by query_sales grouped by channel; top_bottom has no channel dimension.
            return dict(fresh,group='data',forced_call={'name':'query_sales','args':dict(metric=metric,group_by='channel',**period)})
        if period and len(set(_named_months(text)))>=2 and COMPARE_WORDS.search(text) and not any(
                term in text for term in ('vẽ','biểu đồ','tồn kho','danh mục','kênh','sku')):
            # Named months set against each other: one row per month across the span.
            return dict(fresh,group='data',forced_call={'name':'query_sales','args':dict(metric=metric,group_by='month',**period)})
        if re.search(r'trả lại|hoàn hàng|hàng hoàn|bị hoàn|tỷ lệ hoàn|trả hàng',text) and not any(term in text for term in BASKET_TERMS):
            # The return rate lives in kpi_summary; with no period asked, the whole data range.
            window=period or ({'start':coverage[0],'end':date.fromordinal(date.fromisoformat(coverage[1]).toordinal()+1).isoformat()} if coverage else {})
            if window:
                return dict(fresh,group='analysis',forced_call={'name':'kpi_summary','args':window})
        # An empty or broken reply: ask once more with this question alone, then default to the
        # general KPI/ranking tools; the keyword rules below still correct the group.
        group='analysis'
        for context in (recent,[HumanMessage(content=question)]):
            try:
                group=router.invoke([SystemMessage(content=route_instructions),*context]).group
                break
            except OutputParserException:
                continue
        if 'tồn kho' in text or 'inventory' in text:
            group='inventory'
        elif 'doanh thu' in text and 'lãi gộp' in text and any(term in text for term in ('theo tháng','từng tháng','báo cáo')):
            group='analysis'
        else:
            has_orders=bool(ORDER_WORDS.search(text))
            has_units=not has_orders and any(term in text for term in ('số lượng','lượng bán','sản lượng','đơn vị bán','số đơn vị'))
            metric_count=sum((
                'doanh thu' in text or 'doanh số' in text,
                'lãi gộp' in text,
                has_orders,
                has_units,
            ))
            ranking=any(term in text for term in ('cao nhất','thấp nhất','top ','top-','xếp hạng','đứng đầu','dẫn đầu','bán chạy nhất','bán chậm nhất'))
            if metric_count and any(term in text for term in ('vẽ','biểu đồ','đồ thị','plot','chart')):
                group='chart'
            elif ranking and any(term in text for term in ('sku','sản phẩm','danh mục','hãng','mặt hàng')):
                group='analysis'  # ranking lives in top_bottom
            elif metric_count==1 and not ranking and any(
                term in text for term in ('danh mục','theo kênh','từng kênh','mỗi kênh','sku','theo tháng','từng tháng','mỗi tháng')
            ):
                group='data'
        return dict(fresh,group=group)

    def execute(state: AgentState):
        selected=grouped_tools[state['group']]
        question=next((str(m.content) for m in reversed(state.get('messages',[])) if isinstance(m,HumanMessage)),'')
        if state.get('forced_call') and not state.get('executed_calls'):
            forced=state['forced_call']
            response=AIMessage(content='',tool_calls=[{'name':forced['name'],'args':forced['args'],'id':'follow-up-carry'}])
        else:
            bound=llm.bind_tools(selected)
            response=bound.invoke([SystemMessage(content=execution_instructions),*_trim(state.get('messages',[]))])
        if not response.tool_calls and state.get('group')=='data':
            lower=question.lower()
            fallback=None
            if any(term in lower for term in ('xem trước','làm sạch','vấn đề dữ liệu')):
                fallback='clean_data'
            elif any(term in lower for term in ('bảng nào','cột nào','cấu trúc','schema','nguồn dữ liệu')):
                fallback='get_schema'
            elif any(term in lower for term in ('thiếu','trùng','chất lượng dữ liệu')):
                fallback='profile_data'
            if fallback:
                response=AIMessage(content='',tool_calls=[{'name':fallback,'args':{},'id':'deterministic-data-fallback'}])
        if not response.tool_calls and state.get('group')=='mining' and not state.get('executed_calls'):
            lower=question.lower()
            fallback='customer_segments' if any(term in lower for term in SEGMENT_TERMS) else 'basket_rules'
            response=AIMessage(content='',tool_calls=[{'name':fallback,'args':{},'id':'deterministic-mining-fallback'}])
        updates={'messages':[response],'steps':state.get('steps',0)+1,'continue_tools':False}
        calls=[];results=[];new_messages=[];errors=state.get('errors',0)
        tool_map={item.name:item for item in selected}
        already={(c['tool'],_json(c['arguments'])) for c in state.get('executed_calls',[])}
        fresh_calls=0
        for call in response.tool_calls or []:
            name=call.get('name');args=call.get('args') or {};call_id=call.get('id','tool-call')
            key=(name,_json(_clamp_limit(tool_map[name],_normalize_tool_args(name,args,question,last_day)))) if name in tool_map else None
            if key in already:
                # Same tool, same arguments as earlier this turn (or earlier in this same reply).
                new_messages.append(ToolMessage(content='Đã có kết quả của lần gọi giống hệt ở trên; không gọi lại.',tool_call_id=call_id))
                continue
            if key: already.add(key)
            fresh_calls+=1
            try:
                if name not in tool_map: raise ValueError('Tool không thuộc nhóm đã chọn.')
                args=_clamp_limit(tool_map[name],_normalize_tool_args(name,args,question,last_day))
                inherited=_inherit_period(name,args,question,state.get('previous_calls') or [],last_day)
                if inherited:
                    args=dict(args,**inherited)
                output=tool_map[name].invoke(args)
                content=str(output)
                is_error=False
                if inherited:
                    content=f'[Kỳ đã dùng: {args["start"]} đến trước {args["end"]}, lấy theo lượt hỏi trước vì câu này không nêu kỳ] '+content
                elif args.get('start') and not re.search(r'\b20\d{2}\b',question):
                    # The question named no year: say which period the numbers cover.
                    content=f'[Kỳ đã dùng: {args["start"]} đến trước {args["end"]}; câu hỏi không nêu năm] '+content
            except Exception as exc:
                errors+=1;is_error=True
                content=('Lỗi tham số/công cụ: '+str(exc).replace('\n',' ')[:350])
            content=content[:MAX_TOOL_RESULT_CHARS]
            calls.append({'tool':name,'arguments':args,'error':is_error})
            if not is_error: results.append(content)
            new_messages.append(ToolMessage(content=content,tool_call_id=call_id))
        updates['messages'].extend(new_messages)
        updates['errors']=errors
        updates['executed_calls']=state.get('executed_calls',[])+calls
        updates['tool_results']=state.get('tool_results',[])+results
        # A carried follow-up is one call; another model pass could re-run the old period beside it.
        carried=bool(state.get('forced_call')) and updates['steps']==1
        updates['continue_tools']=bool(fresh_calls) and not carried and updates['steps']<MAX_STEPS and errors<MAX_ERRORS
        return updates

    def summarize(state: AgentState):
        evidence=state.get('tool_results',[])
        if state.get('refusal'):
            return {'messages':[AIMessage(content=state['refusal'])]}
        asked=next((str(m.content) for m in reversed(state.get('messages',[])) if isinstance(m,HumanMessage)),'')
        period=_period_from_question(asked,last_day)
        ran=[c for c in state.get('executed_calls',[]) if not c['error']]
        period_data=[e for c,e in zip(ran,evidence) if c['tool'] not in TABLE_TOOLS and 'no_data_in_period' not in e]
        if not period_data and coverage and period and (period['end']<=coverage[0] or period['start']>coverage[1]):
            # The period asked is outside the data and no tool returned figures for it (none ran, a
            # period tool said no_data_in_period, or only a table description came back): say so
            # plainly instead of letting the model describe tables.
            text=(f'Phát hiện: Không có dữ liệu bán hàng cho kỳ {period["start"]} đến trước {period["end"]}.\n'
                  f'Bằng chứng: Dữ liệu hiện có từ {coverage[0]} đến {coverage[1]}; kỳ hỏi nằm ngoài phạm vi này.\n'
                  'Gợi ý: Chọn một kỳ trong phạm vi dữ liệu; không suy ra hay ước lượng số cho kỳ chưa có dữ liệu.')
        elif not evidence:
            text='Phát hiện: Chưa có kết quả số liệu được xác nhận.\nBằng chứng: Không có tool nào trả dữ liệu thành công.\nGợi ý: Hãy nêu rõ chỉ tiêu, khoảng thời gian hoặc nhóm cần phân tích.'
        else:
            prompt=[SystemMessage(content='Trả lời bằng tiếng Việt theo đúng mẫu Phát hiện / Bằng chứng / Gợi ý. Chỉ dùng nội dung kết quả tool bên dưới; không tự tính, suy diễn số, hoặc thêm dữ kiện. '
                                  'Chép số đúng như tool trả (có thể thêm dấu chấm ngăn cách hàng nghìn), không làm tròn sang triệu/tỷ. '
                                  'Số âm giữ dấu trừ liền trước và ngăn cách hàng nghìn đủ mọi nhóm, ví dụ -1390044 viết -1.390.044; không viết "(âm)". '
                                  'Phần Bằng chứng phải nêu các số chính kèm tên: báo cáo theo tháng và danh sách từ 12 dòng trở xuống thì liệt kê đủ từng dòng; '
                                  'danh sách dài hơn hoặc biểu đồ thì nêu nhóm cao nhất và thấp nhất cùng giá trị; '
                                  'với tồn kho là ngày snapshot, số SKU hết hàng và tên kèm số tồn của các SKU thấp nhất; '
                                  'với tồn kho theo danh mục là ngày snapshot và từng danh mục kèm số đơn vị tồn, giữ nguyên tên danh mục như tool trả; '
                                  'với luật mua kèm là số giao dịch và support/confidence/lift của luật đầu; nếu có quarter_check_in_period thì nêu số luật mỗi quý và số luật có mặt ở mọi quý (rules_in_every_quarter). '
                                  'Nếu có coverage_note thiếu đầu kỳ/cuối kỳ thì nêu rõ phần nào thiếu và nêu tổng total_value của phần có dữ liệu kèm đơn vị. Không chỉ nói "tool trả về N dòng". '
                                  'Nếu tool báo no_data_in_period hoặc no_data thì nói rõ không có dữ liệu cho kỳ đó, nêu phạm vi dữ liệu hiện có, và không đưa con số nào cho kỳ đó. '
                                  'Nếu có coverage_note hoặc "Kỳ đã dùng" thì nêu kỳ đó trong câu trả lời. Nêu thiếu dữ liệu/giới hạn nếu tool ghi rõ. '
                                  'Với luật mua kèm hoặc phân cụm khách: nêu đây là liên kết/mô tả, không phải nhân quả, và dữ liệu là mô phỏng. '
                                  'Trường median_* là trung vị, không gọi là trung bình. median_days_since_last_purchase là số ngày từ lần mua cuối tới cuối kỳ, '
                                  'không phải khoảng cách giữa hai lần mua; mức quay lại mua xem median_orders_per_customer. '
                                  'Tồn kho theo danh mục: danh mục nhiều đơn vị nhất là most_units, giá trị lớn nhất là most_value; chỉ gọi danh mục đó là "nhiều nhất". '
                                  'Nếu có revenue_target thì nói rõ đạt hay chưa đạt mục tiêu, kèm target_revenue và achieved_percent. '
                                  'Nếu không có căn cứ cho gợi ý, ghi cần admin xem xét.'),
                    HumanMessage(content='Yêu cầu: '+next((m.content for m in reversed(state.get('messages',[])) if isinstance(m,HumanMessage)),'' )+'\nKết quả tool đã thực thi:\n'+'\n'.join(evidence))]
            answer=llm.invoke(prompt)
            text=str(answer.content)
            bad=untraced_numbers(text,evidence,asked)
            if bad:
                # A 4B model now and then garbles a copied figure ("69.629.0-00") or adds two up on its
                # own. Ask once more, naming the figures that no tool returned; keep the cleaner answer.
                retry=prompt+[AIMessage(content=text),HumanMessage(content=
                    'Các số sau không có trong kết quả tool: '+', '.join(bad[:8])+
                    '. Viết lại toàn bộ câu trả lời theo cùng mẫu; chỉ chép nguyên số có trong kết quả tool, không tự cộng, trừ hay làm tròn.')]
                second=str(llm.invoke(retry).content)
                if len(untraced_numbers(second,evidence,asked))<len(bad):
                    text=second
                left=untraced_numbers(text,evidence,asked)
                if left:
                    text=_drop_untraced(text,left)
            text=_label_stock(text,evidence)
            text=_state_snapshot_day(text,evidence)
            if any('admin.mining.customer_segments' in e for e in evidence):
                # The tool returns medians only; "trung bình" (mean) misstates every figure it labels.
                text=re.sub(r'trung bình',lambda m:'Trung vị' if m.group(0)[0].isupper() else 'trung vị',text,flags=re.I)
        done=[c for c in state.get('executed_calls',[]) if not c['error']]
        return {'messages':[AIMessage(content=text)],'previous_calls':done or state.get('previous_calls',[])}

    def after_execute(state):
        return 'executor' if state.get('continue_tools') else 'summarizer'

    builder=StateGraph(AgentState)
    builder.add_node('router',route);builder.add_node('executor',execute);builder.add_node('summarizer',summarize)
    builder.add_edge(START,'router')
    builder.add_conditional_edges('router',lambda state:'summarizer' if state.get('refusal') else 'executor',
                                  {'executor':'executor','summarizer':'summarizer'})
    builder.add_conditional_edges('executor',after_execute,{'executor':'executor','summarizer':'summarizer'})
    builder.add_edge('summarizer',END)
    return builder.compile(checkpointer=MemorySaver())


def invoke_analytics(graph, question: str, *, thread_id: str):
    """Invoke one admin turn with per-turn budgets and thread-scoped memory."""
    if not thread_id or not isinstance(thread_id,str): raise ValueError('thread_id is required')
    config={'configurable':{'thread_id':thread_id},'recursion_limit':20}
    result=graph.invoke({'messages':[HumanMessage(content=question)],'steps':0,'errors':0,'tool_results':[],'executed_calls':[],'refusal':None},config)
    return {'answer':result['messages'][-1].content,'group':result.get('group'),
            'steps':result.get('steps',0),'errors':result.get('errors',0),
            'executed_calls':result.get('executed_calls',[]),'tool_results':result.get('tool_results',[])}
