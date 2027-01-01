"""Xuất ảnh PNG."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PURPLE = "#37003c"


def _table_png(path, title, header, rows, widths):
    fig, ax = plt.subplots(figsize=(10, 0.36 * len(rows) + 1.3))
    ax.axis("off")
    ax.set_title(title, fontsize=15, fontweight="bold", color=PURPLE)
    t = ax.table(cellText=rows, colLabels=header, colWidths=widths, cellLoc="center",
                 bbox=[0, 0, 1, 1])
    t.auto_set_font_size(False)
    t.set_fontsize(10)
    for (r, _), cell in t.get_celld().items():
        cell.set_edgecolor("#dddddd")
        if r == 0:
            cell.set_facecolor(PURPLE)
            cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f4f0f5")
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _bars(path, title, names, values, fmt, color):
    fig, ax = plt.subplots(figsize=(9, 0.38 * len(names) + 1.2))
    bars = ax.barh(names[::-1], values[::-1], color=color)
    ax.bar_label(bars, labels=[fmt(v) for v in values[::-1]], padding=4)
    ax.set_title(title, fontsize=14, fontweight="bold", color=PURPLE)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xticks([])
    ax.margins(x=0.12)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def pct(v):
    return "<0.1%" if 0 < v < 0.001 else f"{v:.1%}"


def export_all(out, stamp, sim, standings, preds):
    ranked = sim.sort_values("elo", ascending=False)
    _bars(out / "elo.png", f"Elo Premier League 26/27 ({stamp})",
          list(ranked.team), list(ranked.elo), lambda v: f"{v:.0f}", PURPLE)
    top = sim.head(8)
    _bars(out / "champion.png", f"Xác suất vô địch ({stamp})",
          list(top.team), list(top.champion), pct, "#00a86b")
    _table_png(out / "forecast.png", f"Dự báo cuối mùa ({stamp})",
               ["Đội", "Điểm TB", "Vô địch", "Top 4", "Xuống hạng"],
               [[r.team, f"{r.exp_pts:.1f}", pct(r.champion), pct(r.top4), pct(r.relegation)]
                for r in sim.itertuples()], [.28, .18, .18, .18, .18])
    _table_png(out / "standings.png", f"Bảng xếp hạng hiện tại ({stamp})",
               ["#", "Đội", "Tr", "T", "H", "B", "HS", "Điểm"],
               [[i + 1, r.team, r.P, r.W, r.D, r.L, r.GD, r.Pts] for i, r in enumerate(standings.itertuples())],
               [.07, .33, .1, .1, .1, .1, .1, .1])
    if len(preds):
        _table_png(out / "next_matches.png", f"Dự đoán các trận sắp tới ({stamp})",
                   ["Ngày", "Chủ nhà", "Khách", "Thắng", "Hoà", "Thua", "Tỉ số"],
                   [["?" if str(r.date) == "NaT" else f"{r.date:%d/%m}", r.home, r.away,
                     pct(r.p_home), pct(r.p_draw), pct(r.p_away), r.score]
                    for r in preds.head(10).itertuples()], [.09, .21, .21, .13, .12, .12, .12])
