"""Overview figure: the five course requirements -> what was built, evidence, what is still missing.

Every figure on this picture is stated (with its source) elsewhere in BaoCao.md; this script only lays them out.
Run: AI\\.venv\\Scripts\\python.exe Bao_Cao\\cong_cu\\ve_tong_quan.py
"""
import sys
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

sys.stdout.reconfigure(encoding="utf8")
OUT = Path(__file__).resolve().parents[1] / "hinh"
plt.rcParams["font.family"] = "Arial"
INK, INK2, LINE = "#0b0b0b", "#52514e", "#d9d8d3"
BLUE, BLUE_BG = "#2a78d6", "#eaf2fc"
DONE = ("Đã có", "#0b6b3a", "#e3f4ea")       # label, text, background
PART = ("Một phần", "#8a5a00", "#fdf1d8")

ROWS = [
    ("1", "Dữ liệu và kho dữ liệu",
     "Kho shop.sqlite theo lược đồ chòm sao; ETL có kiểm tra, chuẩn hóa, đối soát; từ điển dữ liệu; nhập CSV/POS vào bản staging",
     "17 bảng + 2 view · 67 sản phẩm · 1.427 đơn / 12 tháng · 30 kiểm tra audit + 58 đối soát đạt · 14 test từ điển",
     DONE, "Dữ liệu bán hàng là mô phỏng; dữ liệu nhập mới mới vào bản staging, chưa vào bảng chính"),
    ("2", "Khai phá dữ liệu",
     "Xu hướng doanh thu theo tháng; phân cụm khách RFM/K-Means; luật mua kèm Apriori; kiểm định theo quý và nửa năm; dashboard",
     "K = 6 trên 787 khách · 7 luật nhóm hàng, 6 luật ổn định theo quý · đối chiếu FP-Growth",
     DONE, "Cụm khách không ổn định theo thời gian (ARI 0,011): chỉ dùng để mô tả"),
    ("3", "Trợ lý hỏi đáp",
     "Chatbot khách dùng RAG + SQL tham số; trợ lý admin (LangGraph) chỉ chọn công cụ SQL viết sẵn; so với Text-to-SQL có kiểm soát",
     "Tool SQL 40/41 ca so với Text-to-SQL 16/41 ca trên cùng bộ câu hỏi",
     PART, "Pandas Agent mới phân tích, chưa cài đặt và đo"),
    ("4", "Kiểm soát sai số và quyền",
     "Truy vết mọi con số về kết quả công cụ; từ chối yêu cầu ghi/xóa, ngoài phạm vi; phân quyền owner/kho; lớp chặn SQL chỉ đọc",
     "Từ chối / thiếu dữ liệu đúng 100% ở vòng 5 · lớp chặn SQL chỉ đọc: 14 test, mọi lệnh ghi bị chặn",
     DONE, "Không thể khẳng định không bao giờ sai; chỉ đo được trên các bộ câu hỏi"),
    ("5", "Đánh giá",
     "Bộ phát triển, bộ kiểm định khóa 5 vòng do người khác soạn, chạy qua backend, đo độ trễ; phiếu chấm độ hữu ích",
     "Vòng 5: 75/77 ca, 65/65 ca giữ lại · qua backend 42/43 · trên bản deploy: 20/20 câu khách do AI trả lời",
     PART, "Chưa có điểm người dùng chấm; phía admin trên bản deploy chưa đo"),
]


def wrap(text, width):
    return "\n".join(textwrap.wrap(text, width))


def main():
    fig, ax = plt.subplots(figsize=(16, 9.6))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9.6)
    ax.axis("off")
    cols = [(0.15, "Yêu cầu"), (3.2, "Đã làm"), (7.85, "Bằng chứng (số đo)"), (11.95, "Trạng thái và còn thiếu")]
    for x, name in cols:
        ax.text(x, 9.25, name, fontsize=15, fontweight="bold", color=INK2, va="center")
    ax.plot([0.1, 15.9], [8.98, 8.98], color=INK2, lw=1.2)
    h = 1.66
    for i, (num, title, built, proof, (label, fg, bg), missing) in enumerate(ROWS):
        top = 8.82 - i * h
        y = top - h / 2 + 0.04
        ax.add_patch(FancyBboxPatch((0.15, top - h + 0.14), 0.62, h - 0.28, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc=BLUE_BG, ec=BLUE, lw=1.2))
        ax.text(0.46, y, num, fontsize=20, fontweight="bold", color=BLUE, ha="center", va="center")
        ax.text(0.95, y, wrap(title, 15), fontsize=14.5, fontweight="bold", color=INK, va="center", linespacing=1.25)
        ax.text(3.2, y, wrap(built, 38), fontsize=12.5, color=INK, va="center", linespacing=1.3)
        ax.text(7.85, y, wrap(proof, 30), fontsize=12.5, color=INK, va="center", linespacing=1.3, fontweight="bold")
        ax.add_patch(FancyBboxPatch((11.95, y + 0.2), 1.35, 0.42, boxstyle="round,pad=0,rounding_size=0.2", fc=bg, ec=fg, lw=1))
        ax.text(12.62, y + 0.41, label, fontsize=12.5, fontweight="bold", color=fg, ha="center", va="center")
        ax.text(11.95, y - 0.1, wrap(missing, 33), fontsize=12, color=INK2, va="top", linespacing=1.25)
        if i < len(ROWS) - 1:
            ax.plot([0.1, 15.9], [top - h, top - h], color=LINE, lw=1)
    fig.savefig(OUT / "h3_1_tong_quan_yeu_cau.png", dpi=200, bbox_inches="tight", facecolor="white")
    print("saved h3_1_tong_quan_yeu_cau.png")


if __name__ == "__main__":
    main()
