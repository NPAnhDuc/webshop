"""Concept figures for chapters 1-2 (and the RFM K choice in chapter 3), drawn by the team: no outside images.

Run: AI/.venv/Scripts/python.exe Bao_Cao/cong_cu/ve_khai_niem.py
Writes PNG files into Bao_Cao/hinh/ and prints the worked-example numbers the report quotes.
Numbers taken from shop.sqlite are read here, not typed in.
"""
import json
import math
import sqlite3
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon

sys.stdout.reconfigure(encoding="utf8")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Bao_Cao" / "hinh"
DB = ROOT / "AI" / "data" / "business_sql" / "scenario_v1" / "shop.sqlite"
plt.rcParams["font.family"] = "Arial"

BLUE, ORANGE, GREEN = "#2a78d6", "#eb6834", "#1baf7a"
GREY, INK, MUTED = "#9aa3ad", "#1e1e1e", "#5b6470"
C = {"data": ("#E8F1FB", "#2F6DB5"), "proc": ("#E9F6EC", "#2E8B57"), "model": ("#FDF0E3", "#C46A1B"),
     "ext": ("#F1F1F1", "#6B6B6B"), "warn": ("#FDEBEC", "#B83A3A"), "key": ("#FFF7D6", "#B08900")}


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, kind="proc", size=12, bold=False):
    face, edge = C[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=face, ec=edge, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.3)
    return x, y, w, h


def arrow(ax, p, q, label=None, color="#444444", size=11, rad=0.0, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=15, color=color, lw=1.4,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=ls, shrinkA=2, shrinkB=2))
    if label:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.12, label, ha="center", va="bottom", fontsize=size,
                color="#333333", bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.9))


def title(ax, w, h, text):
    ax.text(w / 2, h - 0.2, text, ha="center", va="top", fontsize=15, fontweight="bold", color=INK)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


def vn_number(v, digits=None):
    """Vietnamese number format: thousands dot, decimal comma (1.400; 0,387)."""
    if digits is None:
        if abs(v) >= 1000 and float(v).is_integer():
            return f"{v:,.0f}".replace(",", ".")
        return f"{v:g}".replace(".", ",")
    return f"{v:,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def vn_money(v):
    return vn_number(int(v)) + " đ"


def vn_axis(axis):
    from matplotlib.ticker import FuncFormatter
    axis.set_major_formatter(FuncFormatter(lambda v, _: vn_number(v)))


def clean(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=11)
    vn_axis(ax.xaxis)
    vn_axis(ax.yaxis)


def read_only_db():
    return sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True)


def fig_dikw_numbers():
    with read_only_db() as con:
        day, name, qty, revenue, sku = con.execute(
            "SELECT o.day, p.name, i.quantity, i.revenue, i.sku FROM order_items i JOIN orders o ON o.id = i.order_id "
            "JOIN products p ON p.sku = i.sku WHERE p.name LIKE 'MSI Modern 15%' AND o.day LIKE '2026-03%' ORDER BY o.day, i.id LIMIT 1").fetchone()
        month, total = con.execute("SELECT substr(day, 1, 7) m, SUM(revenue) FROM financial_ledger GROUP BY m ORDER BY 2 LIMIT 1").fetchone()
    y, m, d = day.split("-")
    row = dict(day=day, day_vn=f"{int(d)}/{int(m)}/{y}", name=name, qty=qty, revenue=revenue, sku=sku)
    low = dict(month_vn=f"{int(month[5:])}/{month[:4]}", total=total)
    print("dikw example:", row, low)
    return row, low


# ---------------------------------------------------------------- Chapter 1

def fig_dikw():
    fig, ax = canvas(13, 6.2)
    title(ax, 13, 6.2, "Từ dữ liệu đến tri thức")
    # One real order line of shop.sqlite and the yearly low month (both read in fig_dikw_numbers()).
    row, low = fig_dikw_numbers()
    levels = [("Dữ liệu", f"{row['day']}, {row['sku'][:8]}…, {row['qty']}, {row['revenue']}", *C["data"]),
              ("Thông tin", f"Ngày {row['day_vn']} bán {row['qty']} máy {row['name']},\nthu {vn_money(row['revenue'])}", *C["proc"]),
              ("Tri thức", f"Doanh thu thấp nhất năm là tháng {low['month_vn']} (Tết):\nxem lại kế hoạch nhập hàng, khuyến mãi trước Tết", *C["model"])]
    base_y, hgt, cx = 0.5, 1.55, 5.3
    for i, (name, ex, face, edge) in enumerate(levels):
        y = base_y + i * hgt
        half_bottom, half_top = 3.0 - i * 0.95, 3.0 - (i + 1) * 0.95
        pts = [(cx - half_bottom, y), (cx + half_bottom, y), (cx + max(half_top, 0.05), y + hgt), (cx - max(half_top, 0.05), y + hgt)]
        ax.add_patch(Polygon(pts, closed=True, fc=face, ec=edge, lw=1.5))
        ax.text(cx, y + hgt / 2, name, ha="center", va="center", fontsize=14, fontweight="bold", color=INK)
        ax.text(8.9, y + hgt / 2, ex, ha="left", va="center", fontsize=12, color=MUTED, linespacing=1.3)
        ax.plot([cx + half_bottom - 0.3 * (1 if i < 2 else 2), 8.8], [y + hgt / 2, y + hgt / 2], color="#c5cbd3", lw=1, ls=":")
    arrow(ax, (0.2, base_y + 0.8), (0.2, base_y + hgt + 0.8), color=BLUE)
    ax.text(0.35, base_y + hgt + 0.1, "Kho dữ liệu:\nlàm sạch, tích hợp", fontsize=11, color=BLUE, va="center")
    arrow(ax, (0.2, base_y + hgt + 0.9), (0.2, base_y + 2 * hgt + 0.8), color=ORANGE)
    ax.text(0.35, base_y + 2 * hgt + 0.25, "Khai phá:\ntìm quy luật", fontsize=11, color=ORANGE, va="center")
    save(fig, "h1_6_dikw.png")


def fig_oltp_olap():
    fig, ax = canvas(13, 5.6)
    title(ax, 13, 5.6, "OLTP ghi từng giao dịch, OLAP đọc và cộng dồn lịch sử")
    box(ax, 0.3, 3.2, 3.6, 1.3, "Thu ngân, web bán hàng\nghi từng đơn", "ext", 12)
    box(ax, 0.3, 0.9, 3.6, 1.6, "CSDL giao dịch (OLTP)\nnhiều thao tác nhỏ\nthêm/sửa/xóa một dòng", "data", 12, True)
    arrow(ax, (2.1, 3.2), (2.1, 2.55))
    ax.text(2.25, 2.85, "ghi nhanh", fontsize=11, va="center")
    box(ax, 4.9, 0.9, 3.0, 1.6, "ETL theo lịch\nlàm sạch, thống nhất,\ngiữ lịch sử", "proc", 12, True)
    arrow(ax, (3.9, 1.7), (4.9, 1.7))
    box(ax, 8.9, 0.9, 3.8, 1.6, "Kho dữ liệu (OLAP)\nít truy vấn nhưng lớn\ncộng dồn hàng triệu dòng", "model", 12, True)
    arrow(ax, (7.9, 1.7), (8.9, 1.7))
    box(ax, 8.9, 3.2, 3.8, 1.3, "Quản lý, phân tích viên\n\"doanh thu laptop theo quý?\"", "ext", 12)
    arrow(ax, (10.8, 2.55), (10.8, 3.2))
    ax.text(10.95, 2.85, "đọc nhanh", fontsize=11, va="center")
    save(fig, "h1_7_oltp_olap.png")


def _cube(ax, x0, y0, n=(4, 3, 3), s=0.85, dx=0.42, dy=0.32, hi=None, face="#E8F1FB", edge="#2F6DB5", alpha=1.0, dim=None):
    """Isometric-ish cube of n=(cols, rows, depth) cells; hi = set of (col,row,depth) to colour."""
    cols, rows, depth = n
    hi = hi or set()
    for d in range(depth - 1, -1, -1):
        for r in range(rows):
            for c in range(cols):
                x, y = x0 + c * s + d * dx, y0 + r * s + d * dy
                f = ORANGE if (c, r, d) in hi else face
                if dim and (c, r, d) not in dim:
                    f = "#f4f5f7"
                ax.add_patch(Polygon([(x, y), (x + s, y), (x + s, y + s), (x, y + s)], closed=True, fc=f, ec=edge, lw=0.9, alpha=alpha))
    # top and right faces of the front block
    for c in range(cols):
        for d in range(depth):
            x, y = x0 + c * s + d * dx, y0 + rows * s + d * dy
            f = ORANGE if (c, rows - 1, d) in hi else face
            if dim and (c, rows - 1, d) not in dim:
                f = "#f4f5f7"
            ax.add_patch(Polygon([(x, y), (x + s, y), (x + s + dx, y + dy), (x + dx, y + dy)], closed=True, fc=f, ec=edge, lw=0.9))
    for r in range(rows):
        for d in range(depth):
            x, y = x0 + cols * s + d * dx, y0 + r * s + d * dy
            f = ORANGE if (cols - 1, r, d) in hi else face
            if dim and (cols - 1, r, d) not in dim:
                f = "#f4f5f7"
            ax.add_patch(Polygon([(x, y), (x + dx, y + dy), (x + dx, y + s + dy), (x, y + s)], closed=True, fc=f, ec=edge, lw=0.9))


def fig_cube():
    fig, ax = canvas(10, 6.6)
    title(ax, 10, 6.6, "Khối dữ liệu doanh thu: thời gian × nhóm hàng × kênh")
    s = 1.0
    _cube(ax, 2.2, 1.2, n=(4, 3, 3), s=s, dx=0.5, dy=0.38, hi={(1, 2, 0)})
    for i, q in enumerate(["Q4/2025", "Q1/2026", "Q2/2026", "Q3/2026"]):
        ax.text(2.2 + i * s + s / 2, 0.95, q, ha="center", va="top", fontsize=11)
    ax.text(2.2 + 2 * s, 0.35, "Thời gian (quý)", ha="center", fontsize=12, fontweight="bold", color=BLUE)
    for j, g in enumerate(["Chuột", "CPU", "Laptop"]):
        ax.text(2.05, 1.2 + j * s + s / 2, g, ha="right", va="center", fontsize=11)
    ax.text(0.55, 2.7, "Nhóm hàng", ha="center", va="center", fontsize=12, fontweight="bold", color=BLUE, rotation=90)
    for k, ch in enumerate(["cửa hàng", "website", "social"]):
        ax.text(2.2 + 4 * s + (k + 1) * 0.5 + 0.12, 1.2 + (k + 1) * 0.38 - 0.25, ch, ha="left", va="center", fontsize=11)
    ax.text(8.45, 2.55, "Kênh", ha="left", fontsize=12, fontweight="bold", color=BLUE)
    ax.annotate("một ô = doanh thu\nLaptop · Q1/2026 · cửa hàng", xy=(3.7, 3.7), xytext=(5.4, 5.6), fontsize=11,
                arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.3), color=INK)
    save(fig, "h1_8_khoi_du_lieu.png")


def _grid(ax, x0, y0, rows, cols, s, hi=(), faded=(), label_rows=None, label_cols=None, fs=10):
    for r in range(rows):
        for c in range(cols):
            f = ORANGE if (r, c) in hi else ("#f4f5f7" if (r, c) in faded else "#E8F1FB")
            ax.add_patch(Polygon([(x0 + c * s, y0 + r * s), (x0 + (c + 1) * s, y0 + r * s), (x0 + (c + 1) * s, y0 + (r + 1) * s),
                                  (x0 + c * s, y0 + (r + 1) * s)], closed=True, fc=f, ec="#2F6DB5", lw=0.9))
    for i, t in enumerate(label_rows or []):
        ax.text(x0 - 0.08, y0 + i * s + s / 2, t, ha="right", va="center", fontsize=fs)
    for j, t in enumerate(label_cols or []):
        ax.text(x0 + j * s + s / 2, y0 - 0.1, t, ha="center", va="top", fontsize=fs)


def fig_olap_ops():
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.6))
    for ax in axes:
        ax.set_xlim(0, 4)
        ax.set_ylim(0.2, 3.7)
        ax.set_aspect("equal")
        ax.axis("off")
    q = ["Q4", "Q1", "Q2", "Q3"]
    g = ["Chuột", "CPU", "Laptop"]
    # roll-up: quarters -> year
    a = axes[0]
    a.set_title("Roll-up: quý → năm", fontsize=13, fontweight="bold")
    _grid(a, 0.9, 2.55, 1, 4, 0.55, label_cols=q, fs=10)
    a.text(0.85, 2.82, "Laptop", ha="right", va="center", fontsize=10)
    a.add_patch(FancyArrowPatch((2.0, 2.3), (2.0, 1.45), arrowstyle="-|>", mutation_scale=14, color=ORANGE, lw=1.5))
    a.text(2.1, 1.85, "cộng 4 quý", fontsize=10, color=ORANGE)
    _grid(a, 1.72, 0.65, 1, 1, 0.55, hi={(0, 0)}, label_cols=["cả năm"], fs=10)
    # drill-down: quarter -> months
    a = axes[1]
    a.set_title("Drill-down: quý → tháng", fontsize=13, fontweight="bold")
    _grid(a, 1.72, 2.85, 1, 1, 0.55, label_cols=["Q4/2025"], fs=10)
    a.add_patch(FancyArrowPatch((2.0, 2.45), (2.0, 1.55), arrowstyle="-|>", mutation_scale=14, color=ORANGE, lw=1.5))
    a.text(2.1, 1.95, "tách ra", fontsize=10, color=ORANGE)
    _grid(a, 1.17, 0.8, 1, 3, 0.55, hi={(0, 0), (0, 1), (0, 2)}, label_cols=["T10", "T11", "T12"], fs=10)
    # slice: fix one channel
    a = axes[2]
    a.set_title("Slice: cố định kênh = cửa hàng", fontsize=13, fontweight="bold")
    _grid(a, 0.9, 1.0, 3, 4, 0.55, hi={(r, c) for r in range(3) for c in range(4)}, label_rows=g, label_cols=q, fs=10)
    a.text(2.0, 3.0, "một lát cắt 2 chiều\n(nhóm hàng × quý)", ha="center", fontsize=10, color=MUTED)
    # dice: filter several dims
    a = axes[3]
    a.set_title("Dice: kênh website, Laptop, Q1–Q2", fontsize=13, fontweight="bold")
    _grid(a, 0.9, 1.0, 3, 4, 0.55, hi={(2, 1), (2, 2)}, faded={(r, c) for r in range(3) for c in range(4)} - {(2, 1), (2, 2)},
          label_rows=g, label_cols=q, fs=10)
    a.text(2.0, 3.0, "khối con thỏa\nmọi điều kiện lọc", ha="center", fontsize=10, color=MUTED)
    fig.tight_layout()
    save(fig, "h1_9_thao_tac_olap.png")


def fig_inmon_kimball():
    fig, ax = canvas(14, 6.4)
    title(ax, 14, 6.4, "Hai cách xây kho dữ liệu")
    ax.text(3.4, 5.55, "Inmon: từ trên xuống", ha="center", fontsize=13, fontweight="bold", color=BLUE)
    ax.text(10.5, 5.55, "Kimball: từ dưới lên", ha="center", fontsize=13, fontweight="bold", color=ORANGE)
    ax.plot([7, 7], [0.3, 5.6], color="#d0d5dc", lw=1)
    for i, s in enumerate(["Bán hàng", "Kho", "Kế toán"]):
        box(ax, 0.3 + i * 2.2, 0.4, 1.9, 0.8, s, "ext", 11)
        arrow(ax, (1.25 + i * 2.2, 1.2), (3.4, 2.1))
    box(ax, 1.4, 2.1, 4.0, 1.1, "Kho trung tâm\nchuẩn hóa (3NF)", "data", 12, True)
    for i, m in enumerate(["Mart bán hàng", "Mart tài chính"]):
        box(ax, 0.6 + i * 3.2, 4.0, 2.6, 0.9, m, "proc", 11)
        arrow(ax, (3.4, 3.2), (1.9 + i * 3.2, 4.0))
    for i, s in enumerate(["Bán hàng", "Kho", "Kế toán"]):
        box(ax, 7.4 + i * 2.2, 0.4, 1.9, 0.8, s, "ext", 11)
    box(ax, 7.4, 2.3, 3.0, 1.2, "Mart bán hàng\n(lược đồ sao)", "model", 11)
    box(ax, 10.8, 2.3, 3.0, 1.2, "Mart tồn kho\n(lược đồ sao)", "model", 11)
    arrow(ax, (8.35, 1.2), (8.9, 2.3))
    arrow(ax, (10.55, 1.2), (12.3, 2.3))
    arrow(ax, (12.75, 1.2), (12.6, 2.3))
    box(ax, 8.6, 4.1, 4.0, 0.9, "Chiều dùng chung:\nthời gian, sản phẩm", "key", 11)
    arrow(ax, (8.9, 3.5), (9.6, 4.1), ls="--")
    arrow(ax, (12.3, 3.5), (11.6, 4.1), ls="--")
    save(fig, "h1_10_inmon_kimball.png")


def fig_disciplines():
    fig, ax = canvas(10, 8.2)
    title(ax, 10, 8.2, "Khai phá dữ liệu nằm ở chỗ giao nhau của nhiều ngành")
    circles = [((3.8, 3.9), "Thống kê", "#2a78d6"), ((6.2, 3.9), "Học máy", "#eb6834"), ((5.0, 2.0), "Cơ sở dữ liệu", "#1baf7a")]
    for (cx, cy), name, col in circles:
        ax.add_patch(Circle((cx, cy), 1.95, fc=col, ec=col, alpha=0.16, lw=1.5))
    ax.text(2.6, 4.9, "Thống kê", fontsize=13, fontweight="bold", color="#1d5aa3", ha="center")
    ax.text(7.4, 4.9, "Học máy", fontsize=13, fontweight="bold", color="#b4471c", ha="center")
    ax.text(5.0, 0.55, "Cơ sở dữ liệu,\nkho dữ liệu", fontsize=13, fontweight="bold", color="#127a55", ha="center")
    ax.add_patch(Circle((5.0, 3.25), 0.78, fc="white", ec=INK, lw=1.6))
    ax.text(5.0, 3.25, "Khai phá\ndữ liệu", ha="center", va="center", fontsize=12, fontweight="bold")
    box(ax, 0.1, 6.0, 3.0, 0.8, "Truy xuất thông tin, NLP", "key", 11)
    box(ax, 7.0, 6.0, 2.8, 0.8, "Trực quan hóa", "ext", 11)
    arrow(ax, (2.2, 6.0), (4.5, 3.95), ls="--")
    arrow(ax, (8.2, 6.0), (5.6, 3.95), ls="--")
    save(fig, "h1_11_giao_nganh.png")


def fig_preprocessing():
    fig, ax = canvas(15, 4.6)
    title(ax, 15, 4.6, "Bốn việc của tiền xử lý dữ liệu")
    steps = [("Làm sạch", "thiếu, nhiễu, trùng,\nmâu thuẫn\n(\"MSI Modern15\" = \"MSI Modern 15\")", "warn"),
             ("Tích hợp", "gộp nhiều nguồn,\nthống nhất mã và đơn vị\n(USD → VND)", "data"),
             ("Thu gọn", "lấy mẫu, chọn đặc trưng,\ngiảm số chiều (PCA)", "proc"),
             ("Biến đổi", "chuẩn hóa min–max, z-score,\nrời rạc hóa\n(RAM 8/16/32 → 0/0,33/1)", "model")]
    x = 0.3
    for i, (name, ex, kind) in enumerate(steps):
        box(ax, x, 2.2, 3.1, 1.0, name, kind, 14, True)
        ax.text(x + 1.55, 1.75, ex, ha="center", va="top", fontsize=11, color=MUTED, linespacing=1.3)
        if i < 3:
            arrow(ax, (x + 3.1, 2.7), (x + 3.7, 2.7))
        x += 3.7
    save(fig, "h1_12_tien_xu_ly.png")


def fig_applications():
    fig, ax = canvas(12, 7.4)
    title(ax, 12, 7.4, "Một số lĩnh vực ứng dụng khai phá dữ liệu")
    cx, cy = 6.0, 3.5
    ax.add_patch(Circle((cx, cy), 1.05, fc="#FFF7D6", ec="#B08900", lw=1.6))
    ax.text(cx, cy, "Khai phá\ndữ liệu", ha="center", va="center", fontsize=13, fontweight="bold")
    apps = [("Bán lẻ, TMĐT\ngiỏ hàng, gợi ý,\nchatbot tư vấn", True), ("Tài chính\nchấm điểm tín dụng,\ngian lận thẻ", False),
            ("Y tế\nhỗ trợ chẩn đoán", False), ("Viễn thông\nkhách rời mạng", False), ("Sản xuất\nbảo trì dự đoán", False),
            ("Giáo dục\nnguy cơ bỏ học", False), ("Chăm sóc khách hàng\nphân loại yêu cầu,\ntrả lời tự động", True),
            ("Khu vực công\ngian lận thuế", False)]
    for i, (text, ours) in enumerate(apps):
        ang = math.pi / 2 - i * 2 * math.pi / len(apps)
        x, y = cx + 4.0 * math.cos(ang), cy + 2.65 * math.sin(ang)
        ax.plot([cx + 1.05 * math.cos(ang), x - 0.9 * math.cos(ang)], [cy + 1.05 * math.sin(ang), y - 0.45 * math.sin(ang)],
                color="#c5cbd3", lw=1.2, zorder=0)
        box(ax, x - 1.35, y - 0.5, 2.7, 1.0, text, "model" if ours else "data", 10.5, ours)
    ax.text(6.0, 0.05, "Ô màu cam: lĩnh vực của đề tài", ha="center", fontsize=11, color=MUTED)
    save(fig, "h1_13_ung_dung.png")


def fig_rule_example():
    with read_only_db() as con:
        baskets = {}
        for oid, cat in con.execute("SELECT o.id, p.category FROM orders o JOIN order_items i ON i.order_id=o.id "
                                    "JOIN products p ON p.sku=i.sku"):
            baskets.setdefault(oid, set()).add(cat)
    n = len(baskets)
    a = sum("laptop" in b for b in baskets.values())
    m = sum("mouse" in b for b in baskets.values())
    both = sum({"laptop", "mouse"} <= b for b in baskets.values())
    print(f"rule example: n={n} laptop={a} mouse={m} both={both} lift={(both / a) / (m / n):.4f}")
    fig, ax = canvas(10, 5.4)
    title(ax, 10, 5.4, f"Luật laptop → chuột trên {n:,} đơn".replace(",", "."))
    ax.add_patch(Circle((3.9, 2.5), 2.1, fc=BLUE, alpha=0.18, ec=BLUE, lw=1.6))
    ax.add_patch(Circle((6.1, 2.5), 1.6, fc=ORANGE, alpha=0.18, ec=ORANGE, lw=1.6))
    ax.text(2.8, 2.5, f"chỉ laptop\n{a - both}", ha="center", va="center", fontsize=13)
    ax.text(6.9, 2.5, f"chỉ chuột\n{m - both}", ha="center", va="center", fontsize=13)
    ax.text(5.15, 2.5, f"cả hai\n{both}", ha="center", va="center", fontsize=13, fontweight="bold")
    ax.text(3.9, 4.75, f"Đơn có laptop: {a}", ha="center", fontsize=12, color="#1d5aa3", fontweight="bold")
    ax.text(6.6, 4.35, f"Đơn có chuột: {m}", ha="center", fontsize=12, color="#b4471c", fontweight="bold")
    conf, lift = both / a, (both / a) / (m / n)
    vn = lambda v, d: f"{v:.{d}f}".replace(".", ",")
    ax.text(5.0, 0.0, f"support = {both}/{n:,}".replace(",", ".") + f" = {vn(both / n * 100, 1)}%   ·   "
            f"confidence = {both}/{a} = {vn(conf * 100, 1)}%   ·   lift = {vn(lift, 2)}", ha="center", fontsize=11.5, color=INK)
    save(fig, "h1_14_vi_du_luat.png")


# ---------------------------------------------------------------- Chapter 2

def fig_branches():
    fig, ax = canvas(16, 8.4)
    title(ax, 16, 8.4, "Các nhánh thuật toán của đề tài (ô viền đậm: thuật toán đề tài dùng)")
    box(ax, 5.8, 6.6, 4.4, 0.9, "Khai phá dữ liệu trong đề tài", "key", 13, True)
    box(ax, 1.5, 5.0, 5.0, 0.9, "Khai phá văn bản (chatbot)", "data", 13, True)
    box(ax, 9.5, 5.0, 5.0, 0.9, "Khai phá giao dịch (admin)", "model", 13, True)
    arrow(ax, (7.2, 6.6), (4.0, 5.9))
    arrow(ax, (8.8, 6.6), (12.0, 5.9))
    groups = [(0.1, "Biểu diễn", ["Túi từ", "TF-IDF*", "Vector nhúng*"]), (2.6, "Xếp hạng", ["Không gian vector", "BM25*", "Truy xuất dày*", "Trộn RRF*"]),
              (5.1, "Phân lớp", ["kNN", "Naive Bayes", "Hồi quy logistic", "SVM", "Cây quyết định", "LLM + luật*"]),
              (8.4, "Xu hướng", ["Roll-up theo tháng*", "So sánh kỳ*"]), (10.9, "Phân cụm", ["K-Means*", "K-Medoids", "Phân cấp", "DBSCAN"]),
              (13.4, "Luật kết hợp", ["Apriori*", "FP-Growth*", "Eclat"])]
    for x, name, algs in groups:
        box(ax, x, 3.5, 2.3, 0.8, name, "proc", 12, True)
        arrow(ax, (4.0 if x < 8 else 12.0, 5.0), (x + 1.15, 4.3))
        for j, alg in enumerate(algs):
            used = alg.endswith("*")
            y = 2.75 - j * 0.5
            ax.add_patch(FancyBboxPatch((x + 0.1, y), 2.1, 0.42, boxstyle="round,pad=0.01,rounding_size=0.08",
                                        fc="white", ec=INK if used else "#c5cbd3", lw=1.8 if used else 1.0))
            ax.text(x + 1.15, y + 0.21, alg.rstrip("*"), ha="center", va="center", fontsize=10.5,
                    fontweight="bold" if used else "normal", color=INK if used else MUTED)
    save(fig, "h2_7_nhanh_thuat_toan.png")


def fig_tfidf_matrix():
    docs = {"D1": "laptop gaming ram 16gb man hinh 144hz".split(),
            "D2": "chinh sach bao hanh laptop 24 thang tai cua hang".split(),
            "D3": "ram ddr5 toc do cao cho laptop gaming".split()}
    vocab = ["laptop", "gaming", "ram", "man", "hinh", "bao", "hanh", "chinh", "sach", "ddr5", "toc", "do"]
    n = len(docs)
    df = {t: sum(t in d for d in docs.values()) for t in vocab}
    m = np.array([[d.count(t) / len(d) * math.log(n / df[t]) for t in vocab] for d in docs.values()])
    fig, ax = plt.subplots(figsize=(12, 3.4))
    im = ax.imshow(m, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(len(vocab)), vocab, fontsize=11, rotation=0)
    ax.set_yticks(range(3), list(docs), fontsize=12)
    for i in range(3):
        for j in range(len(vocab)):
            ax.text(j, i, f"{m[i, j]:.3f}".replace(".", ","), ha="center", va="center", fontsize=10,
                    color="white" if m[i, j] > 0.1 else INK)
    ax.set_title("Ma trận TF-IDF của ba tài liệu ví dụ: \"laptop\" có ở mọi tài liệu nên IDF = 0", fontsize=13, fontweight="bold")
    vn_axis(fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02).ax.yaxis)
    save(fig, "h2_8_tfidf_ma_tran.png")


def fig_bm25():
    k1, b = 1.2, 0.75
    f = np.arange(0, 11)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4))
    a1.plot(f, f, color=GREY, lw=2, label="TF thô (tăng mãi)")
    a1.plot(f, f * (k1 + 1) / (f + k1), color=BLUE, lw=2.4, marker="o", ms=5, label="BM25, k1 = 1,2")
    a1.axhline(k1 + 1, color=BLUE, ls=":", lw=1.2)
    a1.text(10, k1 + 1 + 0.25, "trần k1 + 1 = 2,2", ha="right", fontsize=11, color=BLUE)
    a1.set_ylim(0, 10.5)
    a1.set_xlabel("số lần từ xuất hiện trong tài liệu", fontsize=11)
    a1.set_ylabel("phần điểm theo tần suất", fontsize=11)
    a1.set_title("Bão hòa tần suất", fontsize=13, fontweight="bold")
    a1.legend(fontsize=11, frameon=False)
    clean(a1)
    ratio = np.linspace(0.25, 3, 60)
    for bb, col in ((0.0, GREY), (0.75, ORANGE)):
        a2.plot(ratio, (k1 + 1) / (1 + k1 * (1 - bb + bb * ratio)), color=col, lw=2.4, label=f"b = {bb:g}".replace(".", ","))
    a2.axvline(1, color="#c5cbd3", ls=":")
    a2.text(1.05, 1.45, "dài bằng\ntrung bình", fontsize=10, color=MUTED)
    a2.set_ylim(0, 1.6)
    a2.set_xlabel("độ dài tài liệu / độ dài trung bình", fontsize=11)
    a2.set_ylabel("điểm khi từ xuất hiện 1 lần", fontsize=11)
    a2.set_title("Chuẩn hóa độ dài", fontsize=13, fontweight="bold")
    a2.legend(fontsize=11, frameon=False)
    clean(a2)
    fig.tight_layout()
    save(fig, "h2_9_bm25_bao_hoa.png")


def fig_svm():
    from sklearn.svm import SVC
    rng = np.random.default_rng(4)
    a = rng.normal((2, 2), 0.55, (14, 2))
    b = rng.normal((4.6, 4.4), 0.55, (14, 2))
    x = np.vstack([a, b])
    y = np.array([0] * 14 + [1] * 14)
    model = SVC(kernel="linear", C=100).fit(x, y)
    w, c = model.coef_[0], model.intercept_[0]
    xs = np.linspace(0.3, 6.5, 10)
    fig, ax = plt.subplots(figsize=(7.6, 5.6))
    ax.scatter(*a.T, s=55, color=BLUE, label="hỏi sản phẩm", zorder=3)
    ax.scatter(*b.T, s=55, color=ORANGE, marker="s", label="hỏi chính sách", zorder=3)
    for off, ls in ((0, "-"), (1, "--"), (-1, "--")):
        ax.plot(xs, (off - c - w[0] * xs) / w[1], color=INK, ls=ls, lw=1.8 if off == 0 else 1.1)
    ax.scatter(*model.support_vectors_.T, s=230, facecolors="none", edgecolors=INK, lw=1.6, label="vector hỗ trợ", zorder=4)
    ax.set_xlim(0.3, 6.5)
    ax.set_ylim(0.3, 6.5)
    ax.set_xlabel("đặc trưng 1", fontsize=11)
    ax.set_ylabel("đặc trưng 2", fontsize=11)
    ax.set_title("SVM: đường ranh giới có lề rộng nhất", fontsize=13, fontweight="bold")
    ax.legend(fontsize=11, frameon=False, loc="upper left")
    clean(ax)
    save(fig, "h2_10_svm.png")


def fig_tree():
    fig, ax = canvas(12, 6.2)
    title(ax, 12, 6.2, "Cây quyết định từ ví dụ 8 câu hỏi (4 chính sách, 4 sản phẩm)")
    box(ax, 3.6, 4.1, 4.8, 1.0, "Câu có chứa \"bảo hành\"?\nEntropy = 1; IG = 0,5488", "key", 12, True)
    box(ax, 0.6, 1.2, 4.2, 1.3, "Nhánh CÓ: 3 câu\n3 chính sách, 0 sản phẩm\nEntropy = 0 → lá CHÍNH SÁCH", "proc", 12)
    box(ax, 7.2, 1.2, 4.2, 1.3, "Nhánh KHÔNG: 5 câu\n1 chính sách, 4 sản phẩm\nEntropy = 0,7219 → chia tiếp\n(hoặc lá SẢN PHẨM 4/5)", "data", 12)
    arrow(ax, (5.0, 4.1), (2.7, 2.5), "có")
    arrow(ax, (7.0, 4.1), (9.3, 2.5), "không")
    ax.text(6.0, 0.35, "Câu hỏi chia \"có dấu chấm hỏi?\" cho IG = 0 nên không được chọn", ha="center", fontsize=11.5, color=MUTED)
    save(fig, "h2_11_cay_quyet_dinh.png")


def fig_confusion():
    labels = ["answer", "clarify", "deferred", "denied", "handoff", "live_product", "outside"]
    m = np.array([[639, 8, 11, 16, 0, 2, 3], [7, 15, 0, 1, 0, 0, 1], [1, 0, 1, 0, 0, 0, 0], [2, 0, 3, 20, 2, 0, 0],
                  [2, 0, 1, 1, 7, 0, 0], [8, 0, 0, 3, 0, 2, 6], [25, 1, 5, 2, 0, 0, 15]])
    rate = m / m.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(9, 6.4))
    im = ax.imshow(rate, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(7), labels, fontsize=11, rotation=30, ha="right")
    ax.set_yticks(range(7), [f"{l} ({s})" for l, s in zip(labels, m.sum(axis=1))], fontsize=11)
    for i in range(7):
        for j in range(7):
            ax.text(j, i, str(m[i, j]), ha="center", va="center", fontsize=11, color="white" if rate[i, j] > 0.5 else INK,
                    fontweight="bold" if i == j else "normal")
    ax.set_xlabel("nhãn mô hình đoán", fontsize=12)
    ax.set_ylabel("nhãn đúng (số câu)", fontsize=12)
    ax.set_title("Ma trận nhầm lẫn của TF-IDF + hồi quy logistic\n(màu: tỉ lệ theo hàng, số: số câu)", fontsize=13, fontweight="bold")
    vn_axis(fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02).ax.yaxis)
    save(fig, "h2_12_ma_tran_nham_lan.png")


KM_POINTS = {"A": (1, 1), "B": (2, 2), "C": (3, 4), "D": (5, 7), "E": (4, 5), "F": (5, 5), "G": (4, 4)}  # made-up example


def kmeans_steps():
    names = list(KM_POINTS)
    p = np.array([KM_POINTS[k] for k in names], float)
    cent = np.array([KM_POINTS["A"], KM_POINTS["B"]], float)
    steps = [(cent.copy(), None)]
    for _ in range(10):
        lab = np.argmin(((p[:, None, :] - cent[None]) ** 2).sum(-1), axis=1)
        new = np.array([p[lab == k].mean(0) for k in range(2)])
        steps.append((new.copy(), lab.copy()))
        if np.allclose(new, cent):
            break
        cent = new
    return names, p, steps


def fig_kmeans():
    names, p, steps = kmeans_steps()
    for i, (cent, lab) in enumerate(steps):
        groups = None if lab is None else {k: [names[j] for j in range(len(names)) if lab[j] == k] for k in range(2)}
        print(f"kmeans step {i}: centroids {np.round(cent, 3).tolist()} groups {groups}")
    shown = [steps[0], steps[1], steps[-1]]
    titles = ["Bước 0: chọn 2 tâm ban đầu (A, B)", "Vòng 1: gán điểm, tính lại tâm", "Vòng 2: B đổi cụm; vòng 3 không đổi → dừng"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    prev = steps[0][0]
    for ax, (cent, lab), t, idx in zip(axes, shown, titles, (0, 1, len(steps) - 1)):
        colors = [GREY] * len(names) if lab is None else [BLUE if l == 0 else ORANGE for l in lab]
        ax.scatter(*p.T, s=90, c=colors, zorder=3)
        for n, (x, y) in zip(names, p):
            ax.text(x + 0.12, y + 0.12, n, fontsize=12)
        ax.scatter(*cent.T, s=260, marker="X", c=[BLUE, ORANGE], edgecolors=INK, lw=1.2, zorder=4)
        if idx == 1:
            for k in range(2):
                ax.annotate("", xy=cent[k], xytext=prev[k], arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2, ls="--"))
        ax.set_xlim(0, 6.5)
        ax.set_ylim(0, 8)
        ax.set_title(t, fontsize=13, fontweight="bold")
        ax.set_xlabel("số đơn (F)", fontsize=11)
        clean(ax)
    axes[0].set_ylabel("chi tiêu, triệu đồng (M)", fontsize=11)
    fig.tight_layout()
    save(fig, "h2_13_kmeans_lap.png")


def fig_choose_k():
    from sklearn.cluster import KMeans
    from sklearn.datasets import make_blobs
    from sklearn.metrics import silhouette_score
    x, _ = make_blobs(n_samples=300, centers=[(0, 0), (5, 1), (2.5, 5)], cluster_std=0.9, random_state=7)
    ks = range(2, 9)
    inertia, sil = [], []
    for k in ks:
        m = KMeans(n_clusters=k, n_init=10, random_state=42).fit(x)
        inertia.append(m.inertia_)
        sil.append(silhouette_score(x, m.labels_))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3))
    a1.plot(list(ks), inertia, color=BLUE, marker="o", lw=2.2)
    a1.annotate("khuỷu tay ở K = 3", xy=(3, inertia[1]), xytext=(4.6, inertia[0] * 0.75), fontsize=11,
                arrowprops=dict(arrowstyle="-|>", color=INK))
    a1.set_title("Phương pháp khuỷu tay (inertia)", fontsize=13, fontweight="bold")
    a1.set_xlabel("số cụm K", fontsize=11)
    a1.set_ylim(0, max(inertia) * 1.08)
    a2.plot(list(ks), sil, color=ORANGE, marker="o", lw=2.2)
    best = int(np.argmax(sil))
    a2.annotate(f"lớn nhất ở K = {list(ks)[best]}", xy=(list(ks)[best], sil[best]), xytext=(5, sil[best] - 0.12), fontsize=11,
                arrowprops=dict(arrowstyle="-|>", color=INK))
    a2.set_title("Hệ số silhouette trung bình", fontsize=13, fontweight="bold")
    a2.set_xlabel("số cụm K", fontsize=11)
    a2.set_ylim(0, 1)
    for a in (a1, a2):
        clean(a)
    fig.suptitle("Dữ liệu minh họa có 3 nhóm thật", fontsize=11, color=MUTED, y=0.02)
    fig.tight_layout()
    save(fig, "h2_14_chon_k.png")


def fig_cluster_compare():
    from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
    from sklearn.datasets import make_moons
    x, truth = make_moons(n_samples=260, noise=0.06, random_state=3)
    res = [("K-Means (K = 2)", KMeans(n_clusters=2, n_init=10, random_state=42).fit_predict(x)),
           ("Phân cấp, liên kết đơn (2 cụm)", AgglomerativeClustering(n_clusters=2, linkage="single").fit_predict(x)),
           ("DBSCAN (eps = 0,2)", DBSCAN(eps=0.2, min_samples=5).fit_predict(x))]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    for ax, (t, lab) in zip(axes, res):
        if ((lab == truth) | (lab < 0)).mean() < 0.5:
            lab = np.where(lab >= 0, 1 - lab, lab)  # cluster ids are arbitrary: colour each moon the same in every panel
        cols = np.where(lab == 0, BLUE, np.where(lab == 1, ORANGE, GREY))
        ax.scatter(*x.T, s=18, c=cols)
        ax.set_title(t, fontsize=13, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle("Cùng dữ liệu hình lưỡi liềm: K-Means cắt theo khoảng cách tới tâm, còn phân cấp liên kết đơn và DBSCAN đi theo hình dạng",
                 fontsize=12, y=1.02)
    fig.tight_layout()
    save(fig, "h2_15_so_sanh_phan_cum.png")


BASKETS = [{"L", "C", "S"}, {"L", "C"}, {"L", "C", "R"}, {"L", "S"}, {"C", "R"}, {"L", "C", "S", "R"}]
ITEM = {"L": "Laptop", "C": "Chuột", "S": "SSD", "R": "RAM"}
MIN_COUNT = 3


def count(items):
    return sum(set(items) <= b for b in BASKETS)


def fig_apriori():
    from itertools import combinations
    order = ["L", "C", "S", "R"]
    level1 = [(i,) for i in order]
    freq1 = {i for (i,) in level1 if count(i) >= MIN_COUNT}
    level2 = list(combinations(order, 2))
    freq2 = {p for p in level2 if count(p) >= MIN_COUNT}
    # Join step: two frequent pairs that share their first item give one 3-item candidate.
    level3 = sorted({tuple(sorted(set(p) | set(q), key=order.index)) for p in freq2 for q in freq2 if p < q and p[0] == q[0]},
                    key=lambda t: [order.index(i) for i in t])
    print("apriori counts:", {"".join(s): count(s) for s in level1 + level2 + level3})
    print("frequent pairs:", ["".join(p) for p in sorted(freq2)])
    for a, c in [("L", "C"), ("C", "L"), ("L", "S"), ("S", "L"), ("C", "R"), ("R", "C")]:
        conf = count((a, c)) / count((a,))
        print(f"rule {a}->{c}: support {count((a, c))}/6 conf {conf:.2f} lift {conf / (count((c,)) / 6):.2f}")
    fig, ax = canvas(18, 7.2)
    title(ax, 18, 7.2, f"Apriori trên 6 giỏ, ngưỡng support = {MIN_COUNT} giỏ (50%)")
    pos = {}
    for row, lvl in enumerate([level1, level2, level3]):
        y = 5.4 - row * 2.0
        w = 16.2 / (len(lvl) + 1)
        for j, s in enumerate(lvl):
            x = 1.6 + w * (j + 1)
            pos[s] = (x, y)
            cnt = count(s)
            if len(s) == 3:
                pruned = any(tuple(sorted(sub, key=order.index)) not in freq2 for sub in combinations(s, 2))
                kind, note = ("ext", "loại: có tập con\nkhông phổ biến") if pruned else ("proc", "")
            else:
                kind, note = ("proc", "") if cnt >= MIN_COUNT else ("warn", "")
            label = ", ".join(ITEM[i] for i in s) + (f"\n{cnt} giỏ" if len(s) < 3 else f"\n{note}")
            box(ax, x - 1.1 if len(s) < 3 else x - 1.5, y - 0.42, 2.2 if len(s) < 3 else 3.0, 0.85, label, kind, 10.5)
    for s in level2:
        for i in s:
            ax.plot([pos[(i,)][0], pos[s][0]], [pos[(i,)][1] - 0.42, pos[s][1] + 0.43], color="#d0d5dc", lw=0.8, zorder=0)
    ax.text(0.2, 5.4, "1 phần tử", fontsize=11, color=MUTED, va="center")
    ax.text(0.2, 3.4, "2 phần tử", fontsize=11, color=MUTED, va="center")
    ax.text(0.2, 1.4, "3 phần tử", fontsize=11, color=MUTED, va="center")
    ax.text(9.0, 0.25, "Xanh: tập phổ biến · Đỏ: dưới ngưỡng · Xám: ứng viên ghép từ hai cặp phổ biến nhưng bị loại trước khi đếm",
            ha="center", fontsize=11.5, color=INK)
    save(fig, "h2_16_apriori.png")


def fig_fp_tree():
    from collections import Counter
    freq = Counter(i for b in BASKETS for i in b)
    order = sorted(freq, key=lambda i: (-freq[i], "LCSR".index(i)))
    tree = {"children": {}, "count": 0}
    for b in BASKETS:
        node = tree
        for i in [i for i in order if i in b]:
            node = node["children"].setdefault(i, {"children": {}, "count": 0})
            node["count"] += 1
    print("fp order:", order, "counts:", dict(freq))

    fig, ax = canvas(14, 8.4)
    title(ax, 14, 8.4, "Cây FP của 6 giỏ (thứ tự theo tần suất: Laptop 5, Chuột 5, SSD 3, RAM 3)")
    width = {}

    def leaves(node):
        width[id(node)] = max(1, sum(leaves(c) for c in node["children"].values()))
        return width[id(node)]

    leaves(tree)
    places = {}

    def place(node, item, x0, depth, path):
        w = width[id(node)]
        x = x0 + w / 2
        y = 7.0 - depth * 1.35
        places[path] = (x, y, item, node["count"])
        cx = x0
        for child_item, child in node["children"].items():
            place(child, child_item, cx, depth + 1, path + (child_item,))
            cx += width[id(child)]

    place(tree, None, 0, 0, ())
    scale = 12.0 / width[id(tree)]
    for path, (x, y, item, cnt) in places.items():
        X = 1.0 + x * scale
        if path:
            px, py, _, _ = places[path[:-1]]
            ax.plot([1.0 + px * scale, X], [py - 0.3, y + 0.3], color="#8a939e", lw=1.3, zorder=0)
        if item is None:
            box(ax, X - 0.7, y - 0.3, 1.4, 0.6, "gốc", "ext", 11)
        else:
            kind = {"L": "data", "C": "model", "S": "proc", "R": "key"}[item]
            box(ax, X - 0.85, y - 0.3, 1.7, 0.6, f"{ITEM[item]}: {cnt}", kind, 11.5, True)
    ax.text(7.0, 0.35, "Giỏ {Chuột, RAM} không có Laptop nên mở nhánh riêng từ gốc.\n"
            "Đếm theo nhánh RAM: {Laptop, Chuột, SSD}:1, {Laptop, Chuột}:1, {Chuột}:1 → {Chuột, RAM} xuất hiện 3 lần",
            ha="center", fontsize=10.5, color=INK, wrap=True)
    save(fig, "h2_17_fp_tree.png")


# ---------------------------------------------------------------- Chapter 3

def fig_rfm_choose_k():
    sys.path.insert(0, str(ROOT / "AI"))
    from shopbot.sales_mining import analyze_mining
    result = analyze_mining(str(DB), "2025-10-01", "2026-10-01")["rfm_kmeans"]
    cand = result["candidates"]
    print("rfm candidates:", json.dumps([{k: (round(v, 6) if isinstance(v, float) else v) for k, v in c.items()} for c in cand]))
    ks = [c["k"] for c in cand]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3))
    a1.plot(ks, [c["inertia"] for c in cand], color=BLUE, marker="o", lw=2.2)
    a1.set_title("Inertia theo K", fontsize=13, fontweight="bold")
    a1.set_ylim(0, max(c["inertia"] for c in cand) * 1.08)
    sil = [c["silhouette"] for c in cand]
    a2.plot(ks, sil, color=ORANGE, marker="o", lw=2.2)
    for k, s in zip(ks, sil):
        a2.text(k, s + 0.004, f"{s:.3f}".replace(".", ","), ha="center", fontsize=10.5)
    a2.set_title("Silhouette theo K (chọn K lớn nhất)", fontsize=13, fontweight="bold")
    a2.set_ylim(0.34, 0.40)
    a2.text(2, 0.343, "trục dọc không bắt đầu từ 0 để thấy chênh lệch nhỏ", fontsize=9.5, color=MUTED)
    for a in (a1, a2):
        a.set_xlabel("số cụm K", fontsize=11)
        a.set_xticks(ks)
        clean(a)
    fig.suptitle(f"K-Means trên RFM của {result['customers']} khách (log1p + StandardScaler)", fontsize=12, y=1.02)
    fig.tight_layout()
    save(fig, "h3_15_chon_k_rfm.png")


def fig_olap_servers():
    fig, ax = canvas(15, 5.4)
    title(ax, 15, 5.4, "Ba kiểu máy chủ OLAP: tính lúc hỏi, đọc khối dựng sẵn, hoặc kết hợp")
    for i, (name, store, how, kind) in enumerate([
            ("ROLAP", "Bảng quan hệ\n(bảng sự kiện, bảng chiều)", "dịch thành SQL GROUP BY,\ntính lúc hỏi", "data"),
            ("MOLAP", "Khối dữ liệu dựng sẵn\n(mảng nhiều chiều)", "đọc tổng đã tính trước", "model"),
            ("HOLAP", "Chi tiết: bảng quan hệ\nTổng hay dùng: khối", "tổng đọc từ khối,\nchi tiết chạy SQL", "proc")]):
        x = 0.4 + i * 4.95
        box(ax, x, 3.6, 4.4, 0.8, name, kind, 14, True)
        box(ax, x, 1.9, 4.4, 1.2, store, "ext", 11.5)
        ax.text(x + 2.2, 1.45, how, ha="center", va="top", fontsize=11.5, color=MUTED, linespacing=1.3)
        arrow(ax, (x + 2.2, 3.6), (x + 2.2, 3.1))
    ax.text(2.6, 0.2, "Đề tài: ROLAP trên shop.sqlite", ha="center", fontsize=11.5, color=BLUE, fontweight="bold")
    save(fig, "h1_15_may_chu_olap.png")


def fig_moving_average():
    with read_only_db() as con:
        rows = con.execute("SELECT substr(day, 1, 7) m, SUM(revenue) FROM financial_ledger GROUP BY m ORDER BY m").fetchall()
    months = [f"{int(m[5:])}/{m[2:4]}" for m, _ in rows]
    values = np.array([v for _, v in rows], float) / 1e6
    ma = [values[i - 2:i + 1].mean() if i >= 2 else None for i in range(len(values))]
    print("moving average (triệu):", [None if v is None else round(v, 1) for v in ma])
    fig, ax = plt.subplots(figsize=(11, 4.4))
    ax.bar(range(len(values)), values, color="#c9dcf3", width=0.7, label="doanh thu thuần từng tháng")
    xs = [i for i, v in enumerate(ma) if v is not None]
    ax.plot(xs, [ma[i] for i in xs], color=ORANGE, lw=2.4, marker="o", label="trung bình trượt 3 tháng")
    ax.set_xticks(range(len(months)), months)
    ax.set_ylabel("triệu đồng", fontsize=11)
    ax.set_ylim(0, values.max() * 1.15)
    ax.set_title("Doanh thu thuần theo tháng và trung bình trượt 3 tháng (financial_ledger, 10/2025 – 9/2026)",
                 fontsize=12.5, fontweight="bold")
    ax.legend(fontsize=11, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    clean(ax)
    ax.set_xticks(range(len(months)), months)
    save(fig, "h2_18_trung_binh_truot.png")


if __name__ == "__main__":
    for f in [fig_dikw, fig_oltp_olap, fig_cube, fig_olap_ops, fig_inmon_kimball, fig_disciplines, fig_preprocessing,
              fig_applications, fig_rule_example, fig_olap_servers, fig_moving_average, fig_branches, fig_tfidf_matrix, fig_bm25, fig_svm, fig_tree, fig_confusion,
              fig_kmeans, fig_choose_k, fig_cluster_compare, fig_apriori, fig_fp_tree, fig_rfm_choose_k]:
        f()
