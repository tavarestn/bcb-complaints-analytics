"""Run the SQL analyses in DuckDB and write charts plus a findings report.

    python -m bcb_complaints.analyze
"""
from __future__ import annotations

from importlib import resources
from pathlib import Path

import duckdb
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DARK, GREEN, GREY = "#163300", "#9FE870", "#9AA39A"
METHOD_BREAK = "2024-Q2"  # BCB switched to extrapolated upheld complaints from this quarter


def run_sql(df: pd.DataFrame, name: str) -> pd.DataFrame:
    con = duckdb.connect()
    con.register("ranking", df)
    return con.execute((resources.files("bcb_complaints") / "sql" / f"{name}.sql").read_text()).df()


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)


def charts(latest: pd.DataFrame, trend: pd.DataFrame, df: pd.DataFrame, out: Path) -> None:
    # 1. Latest ranking
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    d = latest.sort_values("complaint_index")
    colors = [DARK if s == "Digital / fintech" else (GREEN if s == "Incumbent bank" else GREY) for s in d.segment]
    ax.barh(d.institution, d.complaint_index, color=colors)
    ax.invert_yaxis(); _style(ax)
    ax.set_xlabel("Upheld regulated complaints per million clients", fontsize=8)
    period = df.loc[df.year * 10 + df.quarter == (df.year * 10 + df.quarter).max(), "period"].iloc[0]
    ax.set_title(f"Complaint index, large institutions, {period}", fontsize=10)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=DARK, label="Digital / fintech"), Patch(color=GREEN, label="Incumbent bank"),
                       Patch(color=GREY, label="Other")], frameon=False, fontsize=7, loc="upper right")
    fig.tight_layout(); fig.savefig(out / "latest_ranking.png"); plt.close(fig)

    # 2. Segment trend
    fig, ax = plt.subplots(figsize=(7.5, 3.4), dpi=150)
    for seg, col in (("Digital / fintech", DARK), ("Incumbent bank", GREEN)):
        s = trend[trend.segment == seg]
        ax.plot(s.period, s.weighted_index, marker="o", ms=3, color=col, lw=2, label=seg)
    periods = list(dict.fromkeys(trend.period))
    if METHOD_BREAK in periods:
        x = periods.index(METHOD_BREAK) - 0.5
        ax.axvline(x, color=GREY, ls="--", lw=1)
        ax.text(x + 0.1, ax.get_ylim()[1] * 0.92, "methodology change", fontsize=7, color=GREY)
    ax.set_ylabel("Client-weighted index", fontsize=8); _style(ax)
    ax.set_xticks(range(len(periods)), periods, rotation=60, fontsize=7)
    ax.legend(frameon=False, fontsize=8); ax.set_title("Incumbent banks vs digital players", fontsize=10)
    fig.tight_layout(); fig.savefig(out / "segment_trend.png"); plt.close(fig)

    # 3. Scale vs complaints
    fig, ax = plt.subplots(figsize=(6.5, 4), dpi=150)
    ax.scatter(latest.clients_millions, latest.complaint_index,
               c=[DARK if s == "Digital / fintech" else (GREEN if s == "Incumbent bank" else GREY)
                  for s in latest.segment], s=40)
    for r in latest.itertuples():
        ax.annotate(r.institution, (r.clients_millions, r.complaint_index), fontsize=7,
                    xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("Clients (millions)", fontsize=8); ax.set_ylabel("Complaint index", fontsize=8); _style(ax)
    ax.set_title("Size does not explain complaint levels", fontsize=10)
    fig.tight_layout(); fig.savefig(out / "scale_vs_index.png"); plt.close(fig)


def findings(latest: pd.DataFrame, trend: pd.DataFrame, vol: pd.DataFrame) -> list[str]:
    best, worst = latest.iloc[0], latest.iloc[-1]
    last = trend[trend.period == trend.period.iloc[-1]].set_index("segment").weighted_index
    corr = latest[["clients_millions", "complaint_index"]].corr().iloc[0, 1]
    steady = vol.sort_values("std_dev").iloc[0]
    volatile = vol.sort_values("std_dev").iloc[-1]
    return [
        f"Lowest index among large institutions: **{best.institution}** ({best.complaint_index:.2f}); "
        f"highest: **{worst.institution}** ({worst.complaint_index:.2f}), a {worst.complaint_index / best.complaint_index:.0f}x gap.",
        f"Client-weighted index in the latest quarter: digital players **{last.get('Digital / fintech', float('nan')):.1f}** "
        f"vs incumbent banks **{last.get('Incumbent bank', float('nan')):.1f}**.",
        f"Correlation between number of clients and complaint index: **{corr:.2f}**. Scale is not the driver; "
        "operations and product are.",
        f"Most stable over the last eight quarters: **{steady.institution}** (std. dev. {steady.std_dev}); "
        f"most volatile: **{volatile.institution}** (range {volatile.best} to {volatile.worst}).",
        "The index jumps for every large institution present on both sides of 2024-Q2, when the Central Bank started using extrapolated "
        "upheld complaints. Compare institutions within the same methodology period, not across the break.",
    ]


def main(processed: str = "data/processed/ranking_quarterly.csv", out: str = "docs") -> list[str]:
    df = pd.read_csv(processed)
    out_dir = Path(out); out_dir.mkdir(parents=True, exist_ok=True)
    latest, trend, vol = run_sql(df, "latest_ranking"), run_sql(df, "segment_trend"), run_sql(df, "volatility")
    charts(latest, trend, df, out_dir)
    f = findings(latest, trend, vol)
    lines = ["# Findings", "", *[f"{i}. {t}" for i, t in enumerate(f, 1)], "",
             "## Latest ranking", "", latest.to_markdown(index=False), "",
             "## Stability over the last eight quarters", "", vol.to_markdown(index=False), "",
             "![Latest ranking](latest_ranking.png)", "", "![Segment trend](segment_trend.png)", "",
             "![Scale vs index](scale_vs_index.png)"]
    (out_dir / "FINDINGS.md").write_text("\n".join(lines) + "\n")
    return f


if __name__ == "__main__":
    for line in main():
        print("-", line)
