"""Unit and integration tests for Web Traffic Analytics."""

from __future__ import annotations

from pathlib import Path
import shutil

import pytest

from main import run_pipeline
from src.loader import load_and_validate_data
from src.metrics import compute_all_analytics

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


@pytest.fixture(scope="module")
def validated_data():
    return load_and_validate_data(DATA_DIR)


@pytest.fixture(scope="module")
def analytics_results(validated_data):
    sessions, page_views, _ = validated_data
    return compute_all_analytics(sessions, page_views)


def test_validation_integrity(validated_data):
    sessions, page_views, report = validated_data
    assert report.is_valid()
    assert report.sessions_rows == 12480
    assert report.page_views_rows == 32789
    assert report.date_min == "2026-10-01"
    assert report.date_max == "2026-10-31"
    assert len(sessions) == 12480
    assert len(page_views) == 32789


def test_core_kpis(analytics_results):
    k = analytics_results.kpis
    assert k["users"] == 6439
    assert k["sessions"] == 12480
    assert k["page_views"] == 32789
    assert k["avg_engagement_time_sec"] == pytest.approx(102.88918269, rel=1e-4)
    assert k["engagement_rate"] == pytest.approx(9587 / 12480, rel=1e-6)
    assert k["bounce_rate"] == pytest.approx(1.0 - k["engagement_rate"], rel=1e-6)
    assert k["purchases"] == 651
    assert k["total_revenue_inr"] == 562632


def test_top_pages_and_sources(analytics_results):
    pages = analytics_results.top_pages
    assert len(pages) == 5
    assert pages.iloc[0]["page_path"] == "/"
    assert int(pages.iloc[0]["page_views"]) == 4259
    assert pages.iloc[1]["page_path"] == "/cart"

    sources = analytics_results.traffic_sources
    assert sources.iloc[0]["channel"] == "Organic Search"
    assert int(sources.iloc[0]["sessions"]) == 4692
    assert list(sources["channel"].head(3)) == ["Organic Search", "Direct", "Social"]


def test_visitor_journey_funnel(analytics_results):
    funnel = analytics_results.funnel.set_index("step")
    assert int(funnel.loc["Product page", "sessions_reaching"]) == 7291
    assert int(funnel.loc["Cart", "sessions_reaching"]) == 3018
    assert int(funnel.loc["Checkout", "sessions_reaching"]) == 1696
    assert int(funnel.loc["Payment", "sessions_reaching"]) == 1164
    assert int(funnel.loc["Order confirmed", "sessions_reaching"]) == 651
    assert funnel.loc["Cart", "pct_of_previous_step"] == pytest.approx(
        3018 / 7291 * 100.0, rel=1e-4
    )
    assert funnel.loc["Order confirmed", "pct_of_previous_step"] == pytest.approx(
        651 / 1164 * 100.0, rel=1e-4
    )


def test_mobile_vs_desktop_comparison(analytics_results):
    summary = analytics_results.device_summary.set_index("device")
    assert int(summary["sessions"].sum()) == 12480
    assert int(summary.loc["mobile", "sessions"]) == 8046
    assert int(summary.loc["desktop", "sessions"]) == 3810
    assert summary.loc["desktop", "conversion_rate_pct"] > summary.loc[
        "mobile", "conversion_rate_pct"
    ]

    dfunnel = analytics_results.device_funnel
    mob_pay_conv = dfunnel[
        (dfunnel["device"] == "mobile") & (dfunnel["step"] == "Order confirmed")
    ]["pct_of_previous_step"].iloc[0]
    desk_pay_conv = dfunnel[
        (dfunnel["device"] == "desktop") & (dfunnel["step"] == "Order confirmed")
    ]["pct_of_previous_step"].iloc[0]
    assert mob_pay_conv == pytest.approx(339 / 726 * 100.0, rel=1e-4)
    assert desk_pay_conv == pytest.approx(291 / 368 * 100.0, rel=1e-4)


def test_end_to_end_pipeline(tmp_path):
    shutil.copytree(DATA_DIR, tmp_path / "data")
    (tmp_path / "reports").mkdir()
    template_src = PROJECT_ROOT / "reports" / "traffic_report_template.docx"
    if template_src.exists():
        shutil.copy(template_src, tmp_path / "reports" / "traffic_report_template.docx")

    run_pipeline(tmp_path)

    assert (tmp_path / "outputs" / "summary_metrics.json").exists()
    assert (tmp_path / "outputs" / "top_pages.csv").exists()
    assert (tmp_path / "outputs" / "funnel_steps.csv").exists()
    assert (tmp_path / "outputs" / "charts" / "03_visitor_journey_funnel.png").exists()
    assert (tmp_path / "outputs" / "charts" / "04_mobile_vs_desktop_comparison.png").exists()
    assert (tmp_path / "reports" / "web_traffic_report.md").exists()
    if template_src.exists():
        assert (tmp_path / "reports" / "web_traffic_report.docx").exists()
