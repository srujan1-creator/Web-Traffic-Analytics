"""Visualization generator for Web Traffic Analytics (1-31 October 2026)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.metrics import AnalyticsResults

PALETTE = {
    "navy": "#1E3A5F",
    "teal": "#0D9488",
    "amber": "#D97706",
    "coral": "#DC2626",
    "slate": "#64748B",
    "mobile": "#2563EB",
    "desktop": "#059669",
    "bg": "#FFFFFF",
}


def _configure_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": PALETTE["bg"],
            "axes.facecolor": PALETTE["bg"],
            "axes.edgecolor": "#CBD5E1",
            "grid.color": "#E2E8F0",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
        }
    )


def plot_daily_trend(daily_trend: pd.DataFrame, out_path: Path) -> Path:
    """Plot daily sessions and conversion rate across 1-31 October 2026."""
    _configure_style()
    fig, ax1 = plt.subplots(figsize=(11, 4.8))

    ax1.bar(
        daily_trend["date"],
        daily_trend["sessions"],
        color="#93C5FD",
        edgecolor="#3B82F6",
        alpha=0.85,
        label="Daily Sessions",
        width=0.75,
    )
    ax1.set_ylabel("Sessions", color=PALETTE["navy"], fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=PALETTE["navy"])
    ax1.set_ylim(0, daily_trend["sessions"].max() * 1.2)

    ax2 = ax1.twinx()
    ax2.plot(
        daily_trend["date"],
        daily_trend["conversion_rate_pct"],
        color=PALETTE["coral"],
        marker="o",
        linewidth=2,
        markersize=4.5,
        label="Conversion Rate (%)",
    )
    ax2.set_ylabel("Conversion Rate (%)", color=PALETTE["coral"], fontweight="bold")
    ax2.tick_params(axis="y", labelcolor=PALETTE["coral"])
    ax2.set_ylim(0, max(daily_trend["conversion_rate_pct"].max() * 1.35, 10))
    ax2.grid(False)

    ax1.xaxis.set_major_locator(mdates.DayLocator(interval=3))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    plt.setp(ax1.get_xticklabels(), rotation=35, ha="right")

    ax1.set_title(
        "Daily Sessions & Conversion Rate (1-31 October 2026)",
        pad=14,
    )

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

    fig.text(
        0.99,
        0.01,
        "Source: VirtualWorks practice traffic data, October 2026",
        ha="right",
        fontsize=8,
        color=PALETTE["slate"],
    )
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def plot_top_pages_and_sources(
    top_pages: pd.DataFrame, traffic_sources: pd.DataFrame, out_path: Path
) -> Path:
    """Plot Top 5 Pages by views and Top Traffic Sources side by side."""
    _configure_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0))

    pages_sorted = top_pages.sort_values("page_views", ascending=True)
    bars1 = ax1.barh(
        pages_sorted["page_path"],
        pages_sorted["page_views"],
        color=PALETTE["navy"],
        alpha=0.9,
    )
    ax1.set_title("Top 5 Pages by Page Views\n(1-31 October 2026)")
    ax1.set_xlabel("Page Views")
    ax1.set_xlim(0, pages_sorted["page_views"].max() * 1.24)
    for bar, (_, row) in zip(bars1, pages_sorted.iterrows()):
        ax1.text(
            bar.get_width() + 70,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['page_views']):,} ({row['share_of_views_pct']:.1f}%)",
            va="center",
            fontsize=9,
            fontweight="bold",
        )

    src_sorted = traffic_sources.sort_values("sessions", ascending=True)
    colors = [
        PALETTE["teal"] if i >= len(src_sorted) - 3 else "#94A3B8"
        for i in range(len(src_sorted))
    ]
    bars2 = ax2.barh(src_sorted["channel"], src_sorted["sessions"], color=colors)
    ax2.set_title("Traffic Sources by Sessions (Top 3 Highlighted)\n(1-31 October 2026)")
    ax2.set_xlabel("Sessions")
    ax2.set_xlim(0, src_sorted["sessions"].max() * 1.32)
    for bar, (_, row) in zip(bars2, src_sorted.iterrows()):
        ax2.text(
            bar.get_width() + 75,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['sessions']):,} ({row['session_share_pct']:.1f}% | {row['conversion_rate_pct']:.1f}% CVR)",
            va="center",
            fontsize=8.5,
            fontweight="bold",
        )

    fig.text(
        0.99,
        0.01,
        "Source: VirtualWorks practice traffic data, October 2026",
        ha="right",
        fontsize=8,
        color=PALETTE["slate"],
    )
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def plot_visitor_funnel(funnel: pd.DataFrame, out_path: Path) -> Path:
    """Plot horizontal visitor journey funnel with step continuation & drop-off."""
    _configure_style()
    fig, ax = plt.subplots(figsize=(10.5, 5.2))

    ordered = funnel.iloc[::-1].reset_index(drop=True)
    colors = ["#DC2626", "#EA580C", "#D97706", "#0D9488", "#1E3A5F"]
    bars = ax.barh(
        ordered["step"],
        ordered["sessions_reaching"],
        color=colors[: len(ordered)],
        height=0.62,
    )
    ax.set_xlim(0, ordered["sessions_reaching"].max() * 1.42)
    ax.set_xlabel("Unique Sessions Reaching Step")
    ax.set_title(
        "Visitor Journey Funnel & Step Continuation (1-31 October 2026)",
        pad=12,
    )

    for bar, (_, row) in zip(bars, ordered.iterrows()):
        cnt = int(row["sessions_reaching"])
        pct_tot = row["pct_of_total_sessions"]
        if pd.isna(row["pct_of_previous_step"]):
            label = f"{cnt:,} sessions ({pct_tot:.1f}% of all visits)"
        else:
            label = (
                f"{cnt:,} ({row['pct_of_previous_step']:.1f}% of prev | "
                f"-{row['drop_off_pct']:.1f}% drop)"
            )
        ax.text(
            bar.get_width() + 110,
            bar.get_y() + bar.get_height() / 2,
            label,
            va="center",
            fontsize=9.5,
            fontweight="bold",
        )

    fig.text(
        0.99,
        0.01,
        "Source: VirtualWorks practice traffic data, October 2026",
        ha="right",
        fontsize=8,
        color=PALETTE["slate"],
    )
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def plot_mobile_vs_desktop(
    device_summary: pd.DataFrame, device_funnel: pd.DataFrame, out_path: Path
) -> Path:
    """Plot Mobile vs Desktop KPI comparison and funnel continuation gap."""
    _configure_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2))

    md_sum = device_summary[device_summary["device"].isin(["mobile", "desktop"])].copy()
    metrics_to_plot = [
        ("Engagement Rate (%)", "engagement_rate_pct"),
        ("Bounce Rate (%)", "bounce_rate_pct"),
        ("Conversion Rate (%)", "conversion_rate_pct"),
    ]
    x_positions = range(len(metrics_to_plot))
    width = 0.35

    mob_vals = [float(md_sum.loc[md_sum["device"] == "mobile", col].iloc[0]) for _, col in metrics_to_plot]
    desk_vals = [float(md_sum.loc[md_sum["device"] == "desktop", col].iloc[0]) for _, col in metrics_to_plot]

    b1 = ax1.bar(
        [x - width / 2 for x in x_positions],
        mob_vals,
        width=width,
        label="Mobile (8,046 sessions)",
        color=PALETTE["mobile"],
    )
    b2 = ax1.bar(
        [x + width / 2 for x in x_positions],
        desk_vals,
        width=width,
        label="Desktop (3,810 sessions)",
        color=PALETTE["desktop"],
    )
    ax1.set_xticks(list(x_positions))
    ax1.set_xticklabels([m[0] for m in metrics_to_plot])
    ax1.set_ylabel("Percentage (%)")
    ax1.set_ylim(0, 95)
    ax1.set_title("Mobile vs Desktop Key Rates\n(1-31 October 2026)")
    ax1.legend(frameon=True)

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                h + 1.5,
                f"{h:.2f}%",
                ha="center",
                fontsize=8.5,
                fontweight="bold",
            )

    md_funnel = device_funnel[
        device_funnel["device"].isin(["mobile", "desktop"])
        & device_funnel["pct_of_previous_step"].notna()
    ].copy()
    steps = ["Cart", "Checkout", "Payment", "Order confirmed"]
    step_labels = [
        "Product →\nCart",
        "Cart →\nCheckout",
        "Checkout →\nPayment",
        "Payment →\nConfirmed",
    ]
    x2 = range(len(steps))
    mob_f = [
        float(
            md_funnel.loc[
                (md_funnel["device"] == "mobile") & (md_funnel["step"] == st),
                "pct_of_previous_step",
            ].iloc[0]
        )
        for st in steps
    ]
    desk_f = [
        float(
            md_funnel.loc[
                (md_funnel["device"] == "desktop") & (md_funnel["step"] == st),
                "pct_of_previous_step",
            ].iloc[0]
        )
        for st in steps
    ]

    f1 = ax2.bar(
        [x - width / 2 for x in x2],
        mob_f,
        width=width,
        label="Mobile",
        color=PALETTE["mobile"],
    )
    f2 = ax2.bar(
        [x + width / 2 for x in x2],
        desk_f,
        width=width,
        label="Desktop",
        color=PALETTE["desktop"],
    )
    ax2.set_xticks(list(x2))
    ax2.set_xticklabels(step_labels)
    ax2.set_ylabel("Continuation from Previous Step (%)")
    ax2.set_ylim(0, 95)
    ax2.set_title("Step-to-Step Funnel Continuation: Mobile vs Desktop\n(1-31 October 2026)")
    ax2.legend(frameon=True)

    for bars in (f1, f2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                h + 1.5,
                f"{h:.1f}%",
                ha="center",
                fontsize=8.5,
                fontweight="bold",
            )

    fig.text(
        0.99,
        0.01,
        "Source: VirtualWorks practice traffic data, October 2026",
        ha="right",
        fontsize=8,
        color=PALETTE["slate"],
    )
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def generate_all_charts(
    results: AnalyticsResults, charts_dir: str | Path
) -> Dict[str, Path]:
    """Generate all report charts and return a mapping of chart names to paths."""
    out = Path(charts_dir)
    out.mkdir(parents=True, exist_ok=True)

    return {
        "daily_trend": plot_daily_trend(
            results.daily_trend, out / "01_daily_traffic_and_conversions.png"
        ),
        "top_pages_sources": plot_top_pages_and_sources(
            results.top_pages,
            results.traffic_sources,
            out / "02_top_pages_and_sources.png",
        ),
        "visitor_funnel": plot_visitor_funnel(
            results.funnel, out / "03_visitor_journey_funnel.png"
        ),
        "mobile_vs_desktop": plot_mobile_vs_desktop(
            results.device_summary,
            results.device_funnel,
            out / "04_mobile_vs_desktop_comparison.png",
        ),
    }
