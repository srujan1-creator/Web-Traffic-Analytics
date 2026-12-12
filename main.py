"""CLI entry point for the Web Traffic Analytics pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.charts import generate_all_charts
from src.loader import load_and_validate_data
from src.metrics import compute_all_analytics
from src.report_builder import (
    build_docx_report,
    build_markdown_report,
    export_tabular_outputs,
)


def run_pipeline(project_root: Path) -> None:
    """Execute validation, analytics, chart generation, and report export."""
    data_dir = project_root / "data"
    outputs_dir = project_root / "outputs"
    charts_dir = outputs_dir / "charts"
    reports_dir = project_root / "reports"

    sessions, page_views, validation = load_and_validate_data(data_dir)
    results = compute_all_analytics(sessions, page_views)
    export_tabular_outputs(results, validation, outputs_dir)
    chart_paths = generate_all_charts(results, charts_dir)

    template_path = reports_dir / "traffic_report_template.docx"
    if template_path.exists():
        build_docx_report(
            results=results,
            chart_paths=chart_paths,
            template_path=template_path,
            output_path=reports_dir / "web_traffic_report.docx",
        )

    build_markdown_report(
        results=results,
        output_path=reports_dir / "web_traffic_report.md",
    )

    k = results.kpis
    print(f"Web Traffic Analytics Pipeline Complete ({k['date_range']})")
    print(f"Source: {k['source']}")
    print(
        f"Users: {k['users']:,} | Sessions: {k['sessions']:,} | "
        f"Page views: {k['page_views']:,}"
    )
    print(
        f"Avg engagement time: {k['avg_engagement_time_formatted']} | "
        f"Engagement rate: {k['engagement_rate']*100:.2f}% | "
        f"Bounce rate: {k['bounce_rate']*100:.2f}%"
    )
    print(
        f"Purchases: {k['purchases']:,} ({k['conversion_rate']*100:.2f}% CVR) | "
        f"Total Revenue: INR {k['total_revenue_inr']:,}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run VirtualWorks Task 3 Web Traffic Analytics pipeline."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Project root directory containing data/, outputs/, reports/.",
    )
    args = parser.parse_args()
    run_pipeline(args.root)


if __name__ == "__main__":
    main()
