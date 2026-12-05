"""Check that every figure in an admin answer can be traced to a tool result.

The summarizer model may only restate tool output. This check finds numbers in the answer that
no tool returned (allowing Vietnamese number formats, triệu/tỷ scaling and percentages of
ratios, within the rounding the answer shows). It cannot tell whether a traced number is
attached to the right label; it only catches figures that came from nowhere.
"""
from __future__ import annotations

import json
import re

NUMBER = re.compile(r'(?<![\w.,])(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)(\s*%|\s*(?:triệu|tr\b|tỷ|tỉ|nghìn|ngàn|k\b))?', re.I)
DATE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{1,2}/\d{4}\b')
SCALE = {'triệu': 1e6, 'tr': 1e6, 'tỷ': 1e9, 'tỉ': 1e9, 'nghìn': 1e3, 'ngàn': 1e3, 'k': 1e3}


def _reading(text: str) -> tuple[float, float]:
    decimals = len(text.split('.', 1)[1]) if '.' in text else 0
    # One unit of the last shown digit: models truncate (2.6987 -> 2.69) as often as they round.
    return float(text), 10 ** -decimals


def _parse(token: str) -> list[tuple[float, float]]:
    """Possible (value, tolerance) readings. '0.387' or '2.698' may be an English decimal or a
    Vietnamese thousands group; both readings are kept and either may trace."""
    readings = []
    if re.fullmatch(r'\d{1,3}(?:\.\d{3})+(?:,\d+)?', token):  # 609.442.000 or 1.234,5
        whole, _, frac = token.partition(',')
        readings.append(_reading(whole.replace('.', '') + ('.' + frac if frac else '')))
        if re.fullmatch(r'\d{1,3}\.\d{3}', token):
            readings.append(_reading(token))
    elif ',' in token:  # 0,387
        readings.append(_reading(token.replace(',', '.')))
    else:
        readings.append(_reading(token))
    return readings


def answer_numbers(answer: str, question: str = '') -> list[dict]:
    """Figures in the answer worth checking, skipping dates, years and numbers from the question."""
    text = DATE.sub(' ', answer)
    asked = {m.group(1) for m in NUMBER.finditer(DATE.sub(' ', question))}
    found = []
    for match in NUMBER.finditer(text):
        token, suffix = match.group(1), (match.group(2) or '').strip().lower()
        readings = _parse(token)
        value = readings[0][0]
        if token in asked or (not suffix and value <= 12 and float(value).is_integer()):
            continue  # list numbering, months, quarters, top-N
        if not suffix and 2000 <= value <= 2100 and float(value).is_integer():
            continue  # a year
        if re.match(r'\s*(?:tháng|quý|năm)\b', text[match.end():match.end() + 6], re.I):
            continue
        before = text[max(0, match.start() - 8):match.start()].lower()
        if re.search(r'(tháng|quý|cụm|nhóm|top|k\s*=|k)\s*$', before):
            continue  # labels such as "cụm 3", "K=6"
        found.append(dict(text=match.group(0).strip(), readings=readings, suffix=suffix))
    return found


def _evidence_values(results: list[str]) -> list[float]:
    values = []

    def walk(node):
        if isinstance(node, bool):
            return
        if isinstance(node, (int, float)):
            values.append(float(node))
        elif isinstance(node, dict):
            for item in node.values(): walk(item)
        elif isinstance(node, list):
            for item in node: walk(item)
        elif isinstance(node, str):
            for token in re.findall(r'-?\d+(?:\.\d+)?', node):
                values.append(float(token))

    for result in results:
        text = result.split('] ', 1)[1] if result.startswith('[') else result
        try:
            walk(json.loads(text))
        except ValueError:
            walk(text)
    return values


def untraced_numbers(answer: str, tool_results: list[str], question: str = '') -> list[str]:
    evidence = _evidence_values(tool_results)
    missing = []
    for number in answer_numbers(answer, question):
        scale = SCALE.get(number['suffix'], 1.0)
        candidates = [(value * scale, tol * scale) for value, tol in number['readings']]
        if number['suffix'] == '%':
            candidates += [(value / 100, tol / 100) for value, tol in number['readings']]
        traced = any(abs(abs(e) - value) <= tol + 1e-9 for value, tol in candidates for e in evidence)
        if not traced:
            missing.append(number['text'])
    return missing
