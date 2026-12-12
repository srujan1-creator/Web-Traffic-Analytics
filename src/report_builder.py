"""Export structured CSV/JSON outputs, Markdown report, and filled Word report."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import docx
from docx.shared import Inches
import pandas as pd

from src.loader import ValidationReport, validation_to_dict
from src.metrics import AnalyticsResults, DATE_RANGE_LABEL, DATA_SOURCE_LABEL


def _insert_paragraph_after(paragraph: docx.text.paragraph.Paragraph, text: str = ""):
    new_p = docx.oxml.OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    p = docx.text.paragraph.Paragraph(new_p, paragraph._parent)
    if text:
        p.add_run(text)
    return p


def _insert_table_after(
    anchor_paragraph: docx.text.paragraph.Paragraph,
    headers: list[str],
    rows: list[list[str]],
    doc: docx.Document,
):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    for j, h in enumerate(headers):
        tbl.rows[0].cells[j].text = h
        for run in tbl.rows[0].cells[j].paragraphs[0].runs:
            run.bold = True
    for i, row_vals in enumerate(rows, start=1):
        for j, val in enumerate(row_vals):
            tbl.rows[i].cells[j].text = val
    anchor_paragraph._p.addnext(tbl._tbl)
    return tbl


def export_tabular_outputs(
    results: AnalyticsResults,
    validation: ValidationReport,
    outputs_dir: str | Path,
) -> None:
    """Save JSON KPI summary and CSV tables to outputs/."""
    out = Path(outputs_dir)
    out.mkdir(parents=True, exist_ok=True)

    summary_payload = {
        "validation": validation_to_dict(validation),
        "kpis": results.kpis,
        "recommendations": results.recommendations,
    }
    (out / "summary_metrics.json").write_text(
        json.dumps(summary_payload, indent=2), encoding="utf-8"
    )

    results.top_pages.to_csv(out / "top_pages.csv", index=False)
    results.traffic_sources.to_csv(out / "traffic_sources.csv", index=False)
    results.funnel.to_csv(out / "funnel_steps.csv", index=False)
    results.device_summary.to_csv(out / "device_summary.csv", index=False)
    results.device_funnel.to_csv(out / "device_funnel.csv", index=False)
    results.landing_types.to_csv(out / "landing_page_types.csv", index=False)
    results.daily_trend.to_csv(out / "daily_trend.csv", index=False)


def build_docx_report(
    results: AnalyticsResults,
    chart_paths: Dict[str, Path],
    template_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Populate traffic_report_template.docx and save to output_path."""
    doc = docx.Document(str(template_path))
    k = results.kpis
    dr = DATE_RANGE_LABEL

    # Update header metadata paragraphs
    if len(doc.paragraphs) >= 3:
        doc.paragraphs[1].text = (
            f"Data Analytics internship, Task 3 | Source: {DATA_SOURCE_LABEL}"
        )
        doc.paragraphs[2].text = f"Date range: {dr}"

    # Table 0: Key numbers
    t0 = doc.tables[0]
    kpi_rows = [
        (
            "Users",
            f"{k['users']:,} ({dr})",
            "Count of distinct user_id in web_sessions.csv",
        ),
        (
            "Sessions",
            f"{k['sessions']:,} ({dr})",
            "Total rows (visits) in web_sessions.csv",
        ),
        (
            "Page views",
            f"{k['page_views']:,} ({dr})",
            "Total rows (page hits) in page_views.csv",
        ),
        (
            "Average engagement time per session",
            f"{k['avg_engagement_time_formatted']} ({dr})",
            "Mean of engagement_time_sec across all 12,480 sessions",
        ),
        (
            "Engagement rate",
            f"{k['engagement_rate']*100:.2f}% ({k['engaged_sessions']:,} / {k['sessions']:,}; {dr})",
            "Sessions with engaged_session = 'Yes' divided by total sessions",
        ),
        (
            "Bounce rate",
            f"{k['bounce_rate']*100:.2f}% ({k['sessions'] - k['engaged_sessions']:,} / {k['sessions']:,}; {dr})",
            "1 - engagement rate (share of non-engaged sessions)",
        ),
    ]
    for idx, (metric, val, calc) in enumerate(kpi_rows, start=1):
        t0.rows[idx].cells[0].text = metric
        t0.rows[idx].cells[1].text = val
        t0.rows[idx].cells[2].text = calc

    # Section 2: Top 5 pages and top 3 traffic sources (insert tables & chart after P6)
    p_sec2 = doc.paragraphs[6]
    p_sec2.text = (
        f"Top 5 pages (by page views) and top 3 traffic sources (by sessions) for {dr}:"
    )

    pages_rows = [
        [
            r["page_path"],
            f"{int(r['page_views']):,} ({r['share_of_views_pct']:.2f}%; {dr})",
            f"{int(r['unique_sessions']):,} ({dr})",
            f"{r['avg_seconds_on_page']:.1f} s",
        ]
        for _, r in results.top_pages.iterrows()
    ]
    top3_src = results.traffic_sources.head(3)
    src_rows = [
        [
            f"{r['channel']} ({r['medium']})",
            f"{int(r['sessions']):,} ({r['session_share_pct']:.2f}%; {dr})",
            f"{r['engagement_rate_pct']:.2f}%",
            f"{r['conversion_rate_pct']:.2f}% ({int(r['purchases'])} orders)",
        ]
        for _, r in top3_src.iterrows()
    ]

    # Insert in reverse order after p_sec2 so reading order is Pages table -> Sources table -> Chart
    p_chart2 = _insert_paragraph_after(p_sec2)
    p_chart2.add_run().add_picture(
        str(chart_paths["top_pages_sources"]), width=Inches(6.3)
    )
    _insert_table_after(
        p_sec2,
        ["Traffic Source (Channel / Medium)", "Sessions (Share)", "Engagement Rate", "Conversion Rate"],
        src_rows,
        doc,
    )
    p_src_hdr = _insert_paragraph_after(p_sec2, "Top 3 Traffic Sources (1-31 October 2026):")
    p_src_hdr.runs[0].bold = True
    _insert_table_after(
        p_sec2,
        ["Page Path", "Page Views (Share)", "Unique Sessions", "Avg Time on Page"],
        pages_rows,
        doc,
    )
    p_pg_hdr = _insert_paragraph_after(p_sec2, "Top 5 Pages (1-31 October 2026):")
    p_pg_hdr.runs[0].bold = True

    # Table 1: Visitor journey and drop-off
    t1 = doc.tables[1]
    for idx, (_, r) in enumerate(results.funnel.iterrows(), start=1):
        t1.rows[idx].cells[0].text = r["step"]
        t1.rows[idx].cells[1].text = (
            f"{int(r['sessions_reaching']):,} ({r['pct_of_total_sessions']:.2f}% of all sessions; {dr})"
        )
        if pd.isna(r["pct_of_previous_step"]):
            t1.rows[idx].cells[2].text = f"— (entry step; {r['pct_of_total_sessions']:.2f}% of 12,480 sessions)"
        else:
            t1.rows[idx].cells[2].text = (
                f"{r['pct_of_previous_step']:.2f}% continued ({r['drop_off_pct']:.2f}% / "
                f"{int(r['drop_off_sessions']):,} dropped off; {dr})"
            )

    p_funnel_note = doc.paragraphs[9]
    p_funnel_note.text = (
        f"Note ({dr}): Product -> Cart has the largest drop-off (-58.61%, 4,273 sessions), "
        "while Payment -> Order confirmed loses 44.07% of payment sessions (513 of 1,164). "
        "80 sessions landed directly on /cart without an earlier product page view."
    )
    p_chart3 = _insert_paragraph_after(p_funnel_note)
    p_chart3.add_run().add_picture(
        str(chart_paths["visitor_funnel"]), width=Inches(6.1)
    )

    # Section 4: Mobile vs Desktop
    p_sec4 = doc.paragraphs[11]
    mob = results.device_summary.loc[results.device_summary["device"] == "mobile"].iloc[0]
    desk = results.device_summary.loc[results.device_summary["device"] == "desktop"].iloc[0]
    mob_f = results.device_funnel[results.device_funnel["device"] == "mobile"].set_index("step")
    desk_f = results.device_funnel[results.device_funnel["device"] == "desktop"].set_index("step")

    p_sec4.text = (
        f"Device comparison ({dr}; excluding 624 tablet sessions / 5.00% shown in full CSV): "
        f"Mobile brings {int(mob['sessions']):,} sessions ({mob['session_share_pct']:.2f}%) vs "
        f"Desktop's {int(desk['sessions']):,} sessions ({desk['session_share_pct']:.2f}%). "
        f"Engagement rates are nearly identical ({mob['engagement_rate_pct']:.2f}% vs "
        f"{desk['engagement_rate_pct']:.2f}%), though Desktop visitors stay longer "
        f"({desk['avg_engagement_sec']:.2f}s vs {mob['avg_engagement_sec']:.2f}s). "
        f"Upper-funnel reach is similar, but Desktop converts at {desk['conversion_rate_pct']:.2f}% "
        f"vs Mobile's {mob['conversion_rate_pct']:.2f}% because Payment -> Order confirmed "
        f"completes at {desk_f.loc['Order confirmed', 'pct_of_previous_step']:.2f}% on Desktop "
        f"compared with only {mob_f.loc['Order confirmed', 'pct_of_previous_step']:.2f}% on Mobile."
    )

    dev_rows = [
        ["Sessions (share)", f"{int(mob['sessions']):,} ({mob['session_share_pct']:.2f}%; {dr})", f"{int(desk['sessions']):,} ({desk['session_share_pct']:.2f}%; {dr})"],
        ["Users", f"{int(mob['users']):,} ({dr})", f"{int(desk['users']):,} ({dr})"],
        ["Avg engagement time", f"{mob['avg_engagement_sec']:.2f} s ({dr})", f"{desk['avg_engagement_sec']:.2f} s ({dr})"],
        ["Engagement / Bounce rate", f"{mob['engagement_rate_pct']:.2f}% / {mob['bounce_rate_pct']:.2f}% ({dr})", f"{desk['engagement_rate_pct']:.2f}% / {desk['bounce_rate_pct']:.2f}% ({dr})"],
        ["Product -> Cart continuation", f"{mob_f.loc['Cart', 'pct_of_previous_step']:.2f}% ({dr})", f"{desk_f.loc['Cart', 'pct_of_previous_step']:.2f}% ({dr})"],
        ["Cart -> Checkout continuation", f"{mob_f.loc['Checkout', 'pct_of_previous_step']:.2f}% ({dr})", f"{desk_f.loc['Checkout', 'pct_of_previous_step']:.2f}% ({dr})"],
        ["Checkout -> Payment continuation", f"{mob_f.loc['Payment', 'pct_of_previous_step']:.2f}% ({dr})", f"{desk_f.loc['Payment', 'pct_of_previous_step']:.2f}% ({dr})"],
        ["Payment -> Order confirmed", f"{mob_f.loc['Order confirmed', 'pct_of_previous_step']:.2f}% ({dr})", f"{desk_f.loc['Order confirmed', 'pct_of_previous_step']:.2f}% ({dr})"],
        ["Purchases (Conversion rate)", f"{int(mob['purchases']):,} ({mob['conversion_rate_pct']:.2f}%; {dr})", f"{int(desk['purchases']):,} ({desk['conversion_rate_pct']:.2f}%; {dr})"],
        ["Revenue (INR) / AOV", f"INR {int(mob['revenue_inr']):,} / INR {mob['aov_inr']:.2f} ({dr})", f"INR {int(desk['revenue_inr']):,} / INR {desk['aov_inr']:.2f} ({dr})"],
    ]
    p_chart4 = _insert_paragraph_after(p_sec4)
    p_chart4.add_run().add_picture(
        str(chart_paths["mobile_vs_desktop"]), width=Inches(6.3)
    )
    _insert_table_after(
        p_sec4,
        ["Metric (1-31 October 2026)", "Mobile", "Desktop"],
        dev_rows,
        doc,
    )

    # Table 2: Recommendations
    t2 = doc.tables[2]
    for idx, rec in enumerate(results.recommendations, start=1):
        t2.rows[idx].cells[0].text = f"{rec['id']} {rec['recommendation']}"
        t2.rows[idx].cells[1].text = rec["number_behind_it"]
        t2.rows[idx].cells[2].text = rec["expected_effect"]

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return out


def build_markdown_report(
    results: AnalyticsResults,
    output_path: str | Path,
) -> Path:
    """Write a complete Markdown version of the Task 3 Web Traffic Report."""
    k = results.kpis
    dr = DATE_RANGE_LABEL
    mob = results.device_summary.loc[results.device_summary["device"] == "mobile"].iloc[0]
    desk = results.device_summary.loc[results.device_summary["device"] == "desktop"].iloc[0]
    tab = results.device_summary.loc[results.device_summary["device"] == "tablet"].iloc[0]
    mob_f = results.device_funnel[results.device_funnel["device"] == "mobile"].set_index("step")
    desk_f = results.device_funnel[results.device_funnel["device"] == "desktop"].set_index("step")

    lines = [
        "# Web Traffic Report",
        "",
        f"**Data Analytics Internship — Task 3**  ",
        f"**Source:** {DATA_SOURCE_LABEL}  ",
        f"**Date Range:** {dr}",
        "",
        "---",
        "",
        "## 1. Key Numbers",
        "",
        "| Metric | Value (1-31 October 2026) | How Calculated |",
        "|---|---|---|",
        f"| Users | {k['users']:,} ({dr}) | Count of distinct `user_id` in `web_sessions.csv` |",
        f"| Sessions | {k['sessions']:,} ({dr}) | Total rows in `web_sessions.csv` |",
        f"| Page views | {k['page_views']:,} ({dr}) | Total rows in `page_views.csv` |",
        f"| Average engagement time per session | {k['avg_engagement_time_formatted']} ({dr}) | Mean of `engagement_time_sec` across {k['sessions']:,} sessions |",
        f"| Engagement rate | {k['engagement_rate']*100:.2f}% ({k['engaged_sessions']:,} / {k['sessions']:,}; {dr}) | Sessions with `engaged_session = Yes` / total sessions |",
        f"| Bounce rate | {k['bounce_rate']*100:.2f}% ({k['sessions'] - k['engaged_sessions']:,} / {k['sessions']:,}; {dr}) | `1 - engagement_rate` |",
        f"| Purchases & Conversion rate (bonus) | {k['purchases']:,} orders / {k['conversion_rate']*100:.2f}% ({dr}) | Sessions with `purchased = Yes` / total sessions (Total revenue: INR {k['total_revenue_inr']:,}, AOV: INR {k['avg_order_value_inr']:.2f}) |",
        "",
        "![Daily Sessions and Conversion Rate](../outputs/charts/01_daily_traffic_and_conversions.png)",
        "",
        "## 2. Top 5 Pages and Top 3 Traffic Sources",
        "",
        f"### Top 5 Pages ({dr})",
        "",
        "| Rank | Page Path | Page Views | Share of Views | Unique Sessions | Avg Seconds on Page |",
        "|---|---|---|---|---|---|",
    ]

    for idx, (_, r) in enumerate(results.top_pages.iterrows(), start=1):
        lines.append(
            f"| {idx} | `{r['page_path']}` | {int(r['page_views']):,} ({dr}) | "
            f"{r['share_of_views_pct']:.2f}% | {int(r['unique_sessions']):,} ({dr}) | "
            f"{r['avg_seconds_on_page']:.1f} s |"
        )

    lines.extend(
        [
            "",
            f"### Top 3 Traffic Sources ({dr})",
            "",
            "| Rank | Channel (Medium) | Sessions | Share | Engagement Rate | Purchases | Conversion Rate | Revenue (INR) |",
            "|---|---|---|---|---|---|---|---|",
        ]
    )

    for idx, (_, r) in enumerate(results.traffic_sources.head(3).iterrows(), start=1):
        lines.append(
            f"| {idx} | {r['channel']} (`{r['medium']}`) | {int(r['sessions']):,} ({dr}) | "
            f"{r['session_share_pct']:.2f}% | {r['engagement_rate_pct']:.2f}% | "
            f"{int(r['purchases']):,} ({dr}) | {r['conversion_rate_pct']:.2f}% | "
            f"INR {int(r['revenue_inr']):,} |"
        )

    lines.extend(
        [
            "",
            "![Top 5 Pages and Traffic Sources](../outputs/charts/02_top_pages_and_sources.png)",
            "",
            "## 3. Visitor Journey and Drop-off",
            "",
            f"Funnel counts unique sessions reaching each step during {dr}:",
            "",
            "| Step | Sessions Reaching It | % of Previous Step | Drop-off from Previous Step |",
            "|---|---|---|---|",
        ]
    )

    for _, r in results.funnel.iterrows():
        prev_str = (
            f"— (entry step; {r['pct_of_total_sessions']:.2f}% of all {k['sessions']:,} sessions)"
            if pd.isna(r["pct_of_previous_step"])
            else f"{r['pct_of_previous_step']:.2f}% ({dr})"
        )
        drop_str = (
            "—"
            if pd.isna(r["drop_off_pct"])
            else f"-{r['drop_off_pct']:.2f}% ({int(r['drop_off_sessions']):,} sessions)"
        )
        lines.append(
            f"| {r['step']} | {int(r['sessions_reaching']):,} ({r['pct_of_total_sessions']:.2f}% of sessions; {dr}) | "
            f"{prev_str} | {drop_str} |"
        )

    lines.extend(
        [
            "",
            f"> **Key Journey Insight ({dr}):** The largest absolute drop occurs between **Product page** and **Cart** (-58.61%, 4,273 sessions lost), while the steepest late-stage drop is **Payment -> Order confirmed** (-44.07%, 513 of 1,164 payment sessions lost).",
            "",
            "![Visitor Journey Funnel](../outputs/charts/03_visitor_journey_funnel.png)",
            "",
            "## 4. Mobile vs Desktop",
            "",
            f"Comparison across {dr} (with Tablet also shown for completeness: {int(tab['sessions']):,} sessions, {tab['session_share_pct']:.2f}% share, {int(tab['purchases'])} purchases, {tab['conversion_rate_pct']:.2f}% CVR):",
            "",
            "| Metric | Mobile (1-31 Oct 2026) | Desktop (1-31 Oct 2026) | Gap (Desktop vs Mobile) |",
            "|---|---|---|---|",
            f"| Sessions (share) | {int(mob['sessions']):,} ({mob['session_share_pct']:.2f}%) | {int(desk['sessions']):,} ({desk['session_share_pct']:.2f}%) | Mobile +4,236 sessions |",
            f"| Users | {int(mob['users']):,} | {int(desk['users']):,} | Mobile +2,125 users |",
            f"| Avg engagement time | {mob['avg_engagement_sec']:.2f} s | {desk['avg_engagement_sec']:.2f} s | Desktop +{desk['avg_engagement_sec'] - mob['avg_engagement_sec']:.2f} s |",
            f"| Engagement rate | {mob['engagement_rate_pct']:.2f}% | {desk['engagement_rate_pct']:.2f}% | {desk['engagement_rate_pct'] - mob['engagement_rate_pct']:+.2f} pp |",
            f"| Bounce rate | {mob['bounce_rate_pct']:.2f}% | {desk['bounce_rate_pct']:.2f}% | {desk['bounce_rate_pct'] - mob['bounce_rate_pct']:+.2f} pp |",
            f"| Product -> Cart continuation | {mob_f.loc['Cart', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Cart', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Cart', 'pct_of_previous_step'] - mob_f.loc['Cart', 'pct_of_previous_step']:+.2f} pp |",
            f"| Cart -> Checkout continuation | {mob_f.loc['Checkout', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Checkout', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Checkout', 'pct_of_previous_step'] - mob_f.loc['Checkout', 'pct_of_previous_step']:+.2f} pp |",
            f"| Checkout -> Payment continuation | {mob_f.loc['Payment', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Payment', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Payment', 'pct_of_previous_step'] - mob_f.loc['Payment', 'pct_of_previous_step']:+.2f} pp |",
            f"| Payment -> Order confirmed | {mob_f.loc['Order confirmed', 'pct_of_previous_step']:.2f}% | {desk_f.loc['Order confirmed', 'pct_of_previous_step']:.2f}% | **{desk_f.loc['Order confirmed', 'pct_of_previous_step'] - mob_f.loc['Order confirmed', 'pct_of_previous_step']:+.2f} pp** |",
            f"| Purchases | {int(mob['purchases']):,} | {int(desk['purchases']):,} | Mobile +48 orders |",
            f"| Conversion rate | {mob['conversion_rate_pct']:.2f}% | {desk['conversion_rate_pct']:.2f}% | **Desktop +{desk['conversion_rate_pct'] - mob['conversion_rate_pct']:.2f} pp (1.81x)** |",
            f"| Revenue (INR) / AOV | INR {int(mob['revenue_inr']):,} / INR {mob['aov_inr']:.2f} | INR {int(desk['revenue_inr']):,} / INR {desk['aov_inr']:.2f} | Desktop AOV +INR {desk['aov_inr'] - mob['aov_inr']:.2f} |",
            "",
            "![Mobile vs Desktop Comparison](../outputs/charts/04_mobile_vs_desktop_comparison.png)",
            "",
            "## 5. Recommendations",
            "",
            "| Recommendation | The Number Behind It | Expected Effect |",
            "|---|---|---|",
        ]
    )

    for rec in results.recommendations:
        lines.append(
            f"| **{rec['id']}** {rec['recommendation']} | {rec['number_behind_it']} | {rec['expected_effect']} |"
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
