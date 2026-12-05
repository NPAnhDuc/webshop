"""Draw the report's data charts into Bao_Cao/hinh/ (PNG, 200 dpi).

Every number is recomputed here, never typed in:
  - monthly trend: SQL on AI/data/business_sql/scenario_v1/shop.sqlite (read-only);
  - RFM clusters and basket rules: AI/shopbot/admin_insights.py, the code the dashboard uses;
  - locked-bank rounds: parsed from Table 3.13 of BaoCao.md (the locked results are not opened);
  - tool SQL vs Text-to-SQL: outputs/admin-e2e-backend-20261204 and outputs/text-to-sql-20261204.
Run with the AI virtualenv:  AI\\.venv\\Scripts\\python.exe Bao_Cao\\cong_cu\\ve_bieu_do.py
Palette: the validated categorical slots 1-3 (blue, orange, aqua); values are labelled directly
because aqua is below 3:1 contrast on white.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

sys.stdout.reconfigure(encoding="utf8")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Bao_Cao" / "hinh"
DB = ROOT / "AI/data/business_sql/scenario_v1/shop.sqlite"
sys.path.insert(0, str(ROOT / "AI"))
sys.path.insert(0, str(ROOT / "AI/evaluation/admin_e2e_v1"))

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID, MUTED = "#0b0b0b", "#52514e", "#e4e3df", "#a8a7a1"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 11, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
})


def vn(n, digits=0):
    s = f"{n:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def ty(v, _=None):
    return f"{vn(v / 1e9, 1)} tỷ" if abs(v) >= 1e9 else f"{vn(v / 1e6, 0)} tr"


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


def read_only():
    return sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True)


def trend():
    with read_only() as con:
        rows = con.execute("""SELECT substr(day,1,7) m, SUM(revenue), SUM(revenue-cost)
                              FROM financial_ledger GROUP BY m ORDER BY m""").fetchall()
    months = [f"{m[5:]}/{m[2:4]}" for m, _, _ in rows]
    rev = [r for _, r, _ in rows]
    gp = [g for _, _, g in rows]
    fig, ax = plt.subplots(figsize=(8.4, 4.0))
    ax.plot(months, rev, color=BLUE, lw=2, marker="o", ms=5, label="Doanh thu thuần")
    ax.plot(months, gp, color=ORANGE, lw=2, marker="o", ms=5, label="Lãi gộp")
    ax.yaxis.set_major_formatter(FuncFormatter(ty))
    ax.set_ylim(0, max(rev) * 1.18)
    hi, lo = rev.index(max(rev)), rev.index(min(rev))
    for i, va, dy in ((hi, "bottom", 8), (lo, "top", -10)):
        ax.annotate(f"{ty(rev[i])}", (i, rev[i]), textcoords="offset points", xytext=(0, dy),
                    ha="center", va=va, fontsize=10, color=INK)
    ax.annotate("Tháng Tết", (lo, rev[lo]), textcoords="offset points", xytext=(0, -24),
                ha="center", va="top", fontsize=9.5, color=INK2)
    ax.text(len(months) - 1, gp[-1] + max(rev) * 0.04, ty(gp[-1]), ha="center", fontsize=10, color=INK)
    ax.set_xlabel("Tháng (10/2025 – 9/2026)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), frameon=False, ncol=2)
    ax.grid(axis="x", visible=False)
    save(fig, "h3_10_xu_huong_doanh_thu.png")
    return dict(total_revenue=sum(rev), months=len(months))


def insights():
    from shopbot.admin_insights import build_insights
    return build_insights(DB)


def clusters(data):
    seg = data["segments"]
    cl = sorted(seg["clusters"], key=lambda c: -c["median_total_spend_per_customer_vnd"])
    names = [f"Cụm {c['cluster']}" for c in cl]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 3.8), sharey=True)
    y = range(len(cl))
    a1.barh(y, [c["customers"] for c in cl], color=BLUE, height=0.62)
    a2.barh(y, [c["median_total_spend_per_customer_vnd"] / 1e6 for c in cl], color=BLUE, height=0.62)
    for i, c in enumerate(cl):
        a1.text(c["customers"] + 4, i, f"{c['customers']} khách", va="center", fontsize=10, color=INK)
        a2.text(c["median_total_spend_per_customer_vnd"] / 1e6 + 0.6, i,
                f"{vn(c['median_total_spend_per_customer_vnd'] / 1e6, 1)} tr · {c['median_orders_per_customer']:g} đơn · {c['median_days_since_last_purchase']} ngày",
                va="center", fontsize=9.5, color=INK)
    a1.set_yticks(list(y), names)
    a1.invert_yaxis()
    a1.set_title("Số khách trong cụm", fontsize=11, color=INK, loc="left")
    a2.set_title("Chi tiêu mỗi khách (trung vị, triệu VND)", fontsize=11, color=INK, loc="left")
    a1.set_xlim(0, max(c["customers"] for c in cl) * 1.35)
    a2.set_xlim(0, max(c["median_total_spend_per_customer_vnd"] for c in cl) / 1e6 * 2.0)
    for a in (a1, a2):
        a.grid(axis="y", visible=False)
    fig.text(0.0, -0.04, f"{seg['customers']} khách có đơn, K = {seg['selected_k']}, silhouette {vn(seg['silhouette'], 3)}. "
             f"Nhãn ở cột phải: chi tiêu · số đơn · số ngày từ lần mua cuối (đều là trung vị).",
             fontsize=9.5, color=INK2)
    fig.tight_layout()
    save(fig, "h3_11_nhom_khach_rfm.png")


LABEL = {"laptop": "Laptop", "cpu": "CPU", "memory": "RAM", "monitor": "Màn hình", "motherboard": "Bo mạch chủ",
         "mouse": "Chuột", "power-supply": "Nguồn", "video-card": "Card đồ họa", "case": "Vỏ máy",
         "internal-hard-drive": "Ổ cứng"}


def rules(data):
    rs = data["basket_rules"]["rules"]
    rs = sorted(rs, key=lambda r: r["lift"])
    names = [" + ".join(LABEL.get(x, x) for x in r["antecedent"]) + " → " + " + ".join(LABEL.get(x, x) for x in r["consequent"]) for r in rs]
    stable = ["không ổn định" not in (r.get("quarterly_check") or "") for r in rs]
    fig, ax = plt.subplots(figsize=(8.4, 3.9))
    for i, r in enumerate(rs):
        ax.barh(i, r["lift"], height=0.62, color=BLUE if stable[i] else "white",
                edgecolor=BLUE, hatch=None if stable[i] else "////", lw=1.2)
        note = f"lift {vn(r['lift'], 2)} · confidence {vn(r['confidence'] * 100, 1)}% · {r['cooccurrence_count']} đơn"
        if not stable[i]:
            note += " · không ổn định theo quý"
        ax.text(r["lift"] + 0.05, i, note, va="center", fontsize=9.5, color=INK)
    ax.axvline(1, color=INK2, lw=1, ls="--")
    ax.text(1.02, len(rs) - 0.45, "lift = 1: không liên kết", fontsize=9, color=INK2, va="bottom")
    ax.set_yticks(range(len(rs)), names)
    ax.set_xlim(0, max(r["lift"] for r in rs) * 1.95)
    ax.set_xlabel("Lift (mức liên kết, không phải nhân quả)")
    ax.grid(axis="y", visible=False)
    save(fig, "h3_12_luat_mua_kem.png")


def rounds():
    text = (ROOT / "Bao_Cao/BaoCao.md").read_text(encoding="utf8")
    found = re.findall(r"^\| (\d) \((\d+/\d+)\) \| (\d+) \| (\d+) \| ([\d,]+)% \|", text, re.M)
    assert [f[0] for f in found] == ["1", "2", "3", "4", "5"], found
    labels = [f"Vòng {r}\n({d})" for r, d, *_ in found]
    total = [int(t) for _, _, t, _, _ in found]
    passed = [int(p) for _, _, _, p, _ in found]
    rate = [p / t * 100 for p, t in zip(passed, total)]
    fig, ax = plt.subplots(figsize=(8.4, 3.9))
    x = range(len(found))
    ax.bar(x, rate, color=BLUE, width=0.58)
    for i in x:
        ax.text(i, rate[i] + 1.2, f"{passed[i]}/{total[i]}", ha="center", fontsize=11, color=INK, fontweight="bold")
        ax.text(i, rate[i] - 4, f"{vn(rate[i], 1)}%", ha="center", va="top", fontsize=10, color="white")
    ax.set_xticks(list(x), labels)
    ax.set_ylim(0, 108)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylabel("Tỷ lệ ca đạt")
    ax.grid(axis="x", visible=False)
    fig.text(0.0, -0.06, "Mỗi vòng giữ các ca chưa mở và thêm ca mới do người khác soạn; ca trượt được mở ra sửa sau mỗi vòng.",
             fontsize=9.5, color=INK2)
    save(fig, "h3_13_kiem_dinh_khoa.png")


def text_to_sql():
    import run_e2e
    agent = [r for r in json.loads((ROOT / "outputs/admin-e2e-backend-20261204/backend-results.json").read_text(encoding="utf8"))
             if r["id"] not in ("C01", "C02")]

    def rate(results, field, subset=None):
        vals = [r[field] for r in (subset or results) if r[field] is not None]
        return sum(bool(v) for v in vals) / len(vals) * 100

    a = dict(passed=sum(not run_e2e.case_failed(r) for r in agent) / len(agent) * 100,
             numbers=rate(agent, "numbers_ok"),
             refuse=rate(agent, "behavior_ok", [r for r in agent if r["expect"] in ("no_data", "refuse")]))
    systems = [("Tool SQL tham số (trợ lý admin)", a, BLUE)]
    for v, color in (("v1", ORANGE), ("v2", AQUA)):
        s = json.loads((ROOT / f"outputs/text-to-sql-20261204/{v}/summary.json").read_text(encoding="utf8"))
        systems.append((f"Text-to-SQL lần {v[1]}", dict(passed=s["passed"] / s["cases"] * 100,
                        numbers=s["answer_number_accuracy"] * 100, refuse=s["refusal_missing_data_accuracy"] * 100), color))
    metrics = [("passed", "Ca đạt (41 ca)"), ("numbers", "Đúng số chính"), ("refuse", "Đúng từ chối /\nthiếu dữ liệu")]
    fig, ax = plt.subplots(figsize=(8.4, 4.0))
    w = 0.26
    for k, (name, vals, color) in enumerate(systems):
        xs = [i + (k - 1) * w for i in range(len(metrics))]
        ys = [vals[m] for m, _ in metrics]
        ax.bar(xs, ys, width=w - 0.03, color=color, label=name)
        for x, y in zip(xs, ys):
            ax.text(x, y + 1.5, f"{vn(y, 0)}%", ha="center", fontsize=10, color=INK)
    ax.set_xticks(range(len(metrics)), [m for _, m in metrics])
    ax.set_ylim(0, 112)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, fontsize=10)
    ax.grid(axis="x", visible=False)
    save(fig, "h3_14_so_sanh_text_to_sql.png")
    return systems


if __name__ == "__main__":
    print(trend())
    data = insights()
    clusters(data)
    rules(data)
    rounds()
    for name, vals, _ in text_to_sql():
        print(name, {k: round(v, 1) for k, v in vals.items()})
