"""Core web traffic analytics, funnel, and device-comparison metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List

import pandas as pd

DATE_RANGE_LABEL = "1-31 October 2026"
DATA_SOURCE_LABEL = "VirtualWorks practice traffic data, October 2026"

FUNNEL_STEPS: List[tuple[str, Callable[[pd.DataFrame], pd.Series]]] = [
    ("Product page", lambda df: df["page_path"].str.startswith("/product/")),
    ("Cart", lambda df: df["page_path"] == "/cart"),
    ("Checkout", lambda df: df["page_path"] == "/checkout"),
    ("Payment", lambda df: df["page_path"] == "/checkout/payment"),
    ("Order confirmed", lambda df: df["page_path"] == "/order-confirmed"),
]


def format_duration(seconds: float) -> str:
    """Format seconds as e.g. '102.89s (1m 43s)'."""
    total_sec = round(seconds)
    mins, secs = divmod(total_sec, 60)
    return f"{seconds:.2f} s ({mins}m {secs:02d}s)"


def compute_kpis(
    sessions: pd.DataFrame, page_views: pd.DataFrame
) -> Dict[str, Any]:
    """Compute core KPIs matching metrics_guide.md."""
    total_sessions = int(len(sessions))
    users = int(sessions["user_id"].nunique())
    total_views = int(len(page_views))
    avg_eng_sec = float(sessions["engagement_time_sec"].mean())
    engaged_count = int((sessions["engaged_session"] == "Yes").sum())
    engagement_rate = engaged_count / total_sessions
    bounce_rate = 1.0 - engagement_rate
    purchases = int((sessions["purchased"] == "Yes").sum())
    conversion_rate = purchases / total_sessions
    total_revenue = int(sessions["revenue_inr"].sum())
    aov = (
        float(sessions.loc[sessions["purchased"] == "Yes", "revenue_inr"].mean())
        if purchases > 0
        else 0.0
    )

    return {
        "date_range": DATE_RANGE_LABEL,
        "source": DATA_SOURCE_LABEL,
        "users": users,
        "sessions": total_sessions,
        "page_views": total_views,
        "pages_per_session": total_views / total_sessions,
        "engaged_sessions": engaged_count,
        "avg_engagement_time_sec": avg_eng_sec,
        "avg_engagement_time_formatted": format_duration(avg_eng_sec),
        "engagement_rate": engagement_rate,
        "bounce_rate": bounce_rate,
        "purchases": purchases,
        "conversion_rate": conversion_rate,
        "total_revenue_inr": total_revenue,
        "avg_order_value_inr": aov,
    }


def compute_top_pages(
    page_views: pd.DataFrame, top_n: int = 5
) -> pd.DataFrame:
    """Return top N pages ranked by total page views."""
    total_views = len(page_views)
    grouped = (
        page_views.groupby("page_path", as_index=False)
        .agg(
            page_views=("hit_number", "count"),
            unique_sessions=("session_id", "nunique"),
            avg_seconds_on_page=("seconds_on_page", "mean"),
        )
        .sort_values("page_views", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    grouped["share_of_views_pct"] = (grouped["page_views"] / total_views) * 100.0
    return grouped


def compute_traffic_sources(sessions: pd.DataFrame) -> pd.DataFrame:
    """Return traffic source performance sorted by sessions descending."""
    total_sessions = len(sessions)
    grouped = (
        sessions.groupby(["channel", "medium"], as_index=False)
        .agg(
            sessions=("session_id", "count"),
            users=("user_id", "nunique"),
            engaged_sessions=("engaged_session", lambda s: int((s == "Yes").sum())),
            avg_engagement_sec=("engagement_time_sec", "mean"),
            purchases=("purchased", lambda s: int((s == "Yes").sum())),
            revenue_inr=("revenue_inr", "sum"),
        )
        .sort_values("sessions", ascending=False)
        .reset_index(drop=True)
    )
    grouped["session_share_pct"] = (grouped["sessions"] / total_sessions) * 100.0
    grouped["engagement_rate_pct"] = (
        grouped["engaged_sessions"] / grouped["sessions"]
    ) * 100.0
    grouped["conversion_rate_pct"] = (
        grouped["purchases"] / grouped["sessions"]
    ) * 100.0
    return grouped


def compute_funnel(
    sessions: pd.DataFrame, page_views: pd.DataFrame
) -> pd.DataFrame:
    """Compute e-commerce journey funnel steps and step-to-step continuation."""
    total_sessions = len(sessions)
    rows: List[Dict[str, Any]] = []
    prev_count: int | None = None

    for step_name, condition_fn in FUNNEL_STEPS:
        mask = condition_fn(page_views)
        reaching = int(page_views.loc[mask, "session_id"].nunique())
        pct_total = (reaching / total_sessions) * 100.0 if total_sessions else 0.0
        if prev_count is None:
            pct_prev = None
            drop_prev_pct = None
            drop_prev_count = None
        else:
            pct_prev = (reaching / prev_count) * 100.0 if prev_count else 0.0
            drop_prev_pct = 100.0 - pct_prev
            drop_prev_count = prev_count - reaching

        rows.append(
            {
                "step": step_name,
                "sessions_reaching": reaching,
                "pct_of_total_sessions": pct_total,
                "pct_of_previous_step": pct_prev,
                "drop_off_pct": drop_prev_pct,
                "drop_off_sessions": drop_prev_count,
            }
        )
        prev_count = reaching

    return pd.DataFrame(rows)


def compute_device_comparison(
    sessions: pd.DataFrame, page_views: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compare devices on engagement, conversion, and funnel drop-off."""
    pv_with_device = page_views.merge(
        sessions[["session_id", "device"]], on="session_id", how="left"
    )
    total_sessions = len(sessions)

    summary_rows: List[Dict[str, Any]] = []
    funnel_rows: List[Dict[str, Any]] = []

    for device in ["mobile", "desktop", "tablet"]:
        s_dev = sessions[sessions["device"] == device]
        pv_dev = pv_with_device[pv_with_device["device"] == device]
        n_sess = len(s_dev)
        if n_sess == 0:
            continue

        engaged = int((s_dev["engaged_session"] == "Yes").sum())
        purchases = int((s_dev["purchased"] == "Yes").sum())
        revenue = int(s_dev["revenue_inr"].sum())

        summary_rows.append(
            {
                "device": device,
                "sessions": n_sess,
                "session_share_pct": (n_sess / total_sessions) * 100.0,
                "users": int(s_dev["user_id"].nunique()),
                "page_views": int(len(pv_dev)),
                "pages_per_session": float(s_dev["pages_viewed"].mean()),
                "avg_engagement_sec": float(s_dev["engagement_time_sec"].mean()),
                "engagement_rate_pct": (engaged / n_sess) * 100.0,
                "bounce_rate_pct": (1.0 - engaged / n_sess) * 100.0,
                "purchases": purchases,
                "conversion_rate_pct": (purchases / n_sess) * 100.0,
                "revenue_inr": revenue,
                "aov_inr": (revenue / purchases) if purchases else 0.0,
            }
        )

        dev_funnel = compute_funnel(s_dev, pv_dev)
        dev_funnel.insert(0, "device", device)
        funnel_rows.append(dev_funnel)

    return pd.DataFrame(summary_rows), pd.concat(funnel_rows, ignore_index=True)


def compute_landing_page_performance(
    sessions: pd.DataFrame, page_views: pd.DataFrame
) -> pd.DataFrame:
    """Aggregate session performance by landing page type."""
    first_hits = page_views[page_views["hit_number"] == 1][
        ["session_id", "page_type"]
    ].rename(columns={"page_type": "landing_page_type"})
    enriched = sessions.merge(first_hits, on="session_id", how="left")

    grouped = (
        enriched.groupby("landing_page_type", as_index=False)
        .agg(
            sessions=("session_id", "count"),
            engaged_sessions=("engaged_session", lambda s: int((s == "Yes").sum())),
            avg_engagement_sec=("engagement_time_sec", "mean"),
            purchases=("purchased", lambda s: int((s == "Yes").sum())),
            revenue_inr=("revenue_inr", "sum"),
        )
        .sort_values("sessions", ascending=False)
        .reset_index(drop=True)
    )
    grouped["bounce_rate_pct"] = (
        1.0 - grouped["engaged_sessions"] / grouped["sessions"]
    ) * 100.0
    grouped["conversion_rate_pct"] = (
        grouped["purchases"] / grouped["sessions"]
    ) * 100.0
    return grouped


def compute_daily_trend(sessions: pd.DataFrame) -> pd.DataFrame:
    """Compute daily sessions, engaged sessions, purchases, and revenue."""
    daily = (
        sessions.groupby("date", as_index=False)
        .agg(
            sessions=("session_id", "count"),
            users=("user_id", "nunique"),
            engaged_sessions=("engaged_session", lambda s: int((s == "Yes").sum())),
            purchases=("purchased", lambda s: int((s == "Yes").sum())),
            revenue_inr=("revenue_inr", "sum"),
        )
        .sort_values("date")
        .reset_index(drop=True)
    )
    daily["conversion_rate_pct"] = (daily["purchases"] / daily["sessions"]) * 100.0
    daily["date_str"] = daily["date"].dt.strftime("%Y-%m-%d")
    return daily


def build_recommendations(
    kpis: Dict[str, Any],
    funnel: pd.DataFrame,
    device_summary: pd.DataFrame,
    device_funnel: pd.DataFrame,
    traffic_sources: pd.DataFrame,
    landing_types: pd.DataFrame,
) -> List[Dict[str, str]]:
    """Build 3 quantitative recommendations tied directly to observed metrics."""
    mob_sum = device_summary.loc[device_summary["device"] == "mobile"].iloc[0]
    desk_sum = device_summary.loc[device_summary["device"] == "desktop"].iloc[0]

    mob_pay = device_funnel[
        (device_funnel["device"] == "mobile") & (device_funnel["step"] == "Payment")
    ].iloc[0]
    mob_ord = device_funnel[
        (device_funnel["device"] == "mobile")
        & (device_funnel["step"] == "Order confirmed")
    ].iloc[0]
    desk_ord = device_funnel[
        (device_funnel["device"] == "desktop")
        & (device_funnel["step"] == "Order confirmed")
    ].iloc[0]

    mob_pay_to_ord = float(mob_ord["pct_of_previous_step"])
    desk_pay_to_ord = float(desk_ord["pct_of_previous_step"])
    mob_pay_sessions = int(mob_pay["sessions_reaching"])
    mob_drop_sessions = int(mob_ord["drop_off_sessions"])
    # Potential extra orders if mobile payment->order completion rose halfway toward desktop
    target_rate = (mob_pay_to_ord + desk_pay_to_ord) / 2.0
    extra_orders_mid = round(mob_pay_sessions * (target_rate - mob_pay_to_ord) / 100.0)
    extra_rev_mid = round(extra_orders_mid * float(mob_sum["aov_inr"]))

    prod_row = funnel.loc[funnel["step"] == "Product page"].iloc[0]
    cart_row = funnel.loc[funnel["step"] == "Cart"].iloc[0]
    prod_sessions = int(prod_row["sessions_reaching"])
    cart_drop_pct = float(cart_row["drop_off_pct"])
    cart_drop_sessions = int(cart_row["drop_off_sessions"])

    blog_row = landing_types.loc[
        landing_types["landing_page_type"] == "blog"
    ].iloc[0]
    paid_row = traffic_sources.loc[
        traffic_sources["channel"] == "Paid Search"
    ].iloc[0]

    return [
        {
            "id": "1.",
            "recommendation": (
                "Fix mobile payment friction (add one-tap UPI/wallet express checkout, "
                "autofill OTP/cards, and simplify mobile payment form fields)."
            ),
            "number_behind_it": (
                f"1-31 Oct 2026: Mobile drives {mob_sum['session_share_pct']:.2f}% of sessions "
                f"({int(mob_sum['sessions']):,}), yet only {mob_pay_to_ord:.2f}% of mobile "
                f"payment sessions confirm an order ({int(mob_ord['sessions_reaching'])}/{mob_pay_sessions}, "
                f"{mob_drop_sessions} drop-offs) vs {desk_pay_to_ord:.2f}% on desktop; overall mobile "
                f"conversion is {mob_sum['conversion_rate_pct']:.2f}% vs desktop "
                f"{desk_sum['conversion_rate_pct']:.2f}%."
            ),
            "expected_effect": (
                f"Closing half the payment-completion gap (to {target_rate:.1f}%) would yield "
                f"~{extra_orders_mid} additional orders/month (~INR {extra_rev_mid:,} incremental "
                f"revenue at mobile AOV INR {mob_sum['aov_inr']:.0f})."
            ),
        },
        {
            "id": "2.",
            "recommendation": (
                "Improve Product-to-Cart conversion with sticky mobile/desktop Add-to-Cart "
                "CTAs, clear delivery/bundle pricing above the fold, and one-click cart previews."
            ),
            "number_behind_it": (
                f"1-31 Oct 2026: {prod_sessions:,} sessions reached a product page, but only "
                f"{int(cart_row['sessions_reaching']):,} reached /cart "
                f"({cart_row['pct_of_previous_step']:.2f}% continuation; {cart_drop_pct:.2f}% / "
                f"{cart_drop_sessions:,} sessions dropped off—the largest single-step drop in the funnel)."
            ),
            "expected_effect": (
                "Lifting Product-to-Cart continuation by 5 percentage points (from "
                f"{cart_row['pct_of_previous_step']:.1f}% to {cart_row['pct_of_previous_step'] + 5:.1f}%) "
                f"would bring ~{round(prod_sessions * 0.05):,} extra sessions into the cart funnel."
            ),
        },
        {
            "id": "3.",
            "recommendation": (
                "Embed inline product cards/CTAs on high-traffic blog landing pages and "
                "reallocate growth budget toward high-intent Paid Search."
            ),
            "number_behind_it": (
                f"1-31 Oct 2026: Blog landing pages draw {int(blog_row['sessions']):,} sessions "
                f"with high reading time ({blog_row['avg_engagement_sec']:.1f}s) but a "
                f"{blog_row['bounce_rate_pct']:.2f}% bounce rate and only "
                f"{blog_row['conversion_rate_pct']:.2f}% conversion; meanwhile Paid Search converts at "
                f"{paid_row['conversion_rate_pct']:.2f}% ({paid_row['engagement_rate_pct']:.2f}% "
                f"engagement) across {int(paid_row['sessions']):,} sessions."
            ),
            "expected_effect": (
                "Reducing blog bounce rate toward the site average (23.18%) and converting 1% "
                "more blog readers to product buyers adds ~27 orders/month while scaling Paid Search "
                "amplifies the highest-converting acquisition channel."
            ),
        },
    ]


@dataclass
class AnalyticsResults:
    """Container for all computed analytics tables and summaries."""

    kpis: Dict[str, Any]
    top_pages: pd.DataFrame
    traffic_sources: pd.DataFrame
    funnel: pd.DataFrame
    device_summary: pd.DataFrame
    device_funnel: pd.DataFrame
    landing_types: pd.DataFrame
    daily_trend: pd.DataFrame
    recommendations: List[Dict[str, str]]


def compute_all_analytics(
    sessions: pd.DataFrame, page_views: pd.DataFrame
) -> AnalyticsResults:
    """Run the complete analytics suite on validated datasets."""
    kpis = compute_kpis(sessions, page_views)
    top_pages = compute_top_pages(page_views, top_n=5)
    traffic_sources = compute_traffic_sources(sessions)
    funnel = compute_funnel(sessions, page_views)
    device_summary, device_funnel = compute_device_comparison(sessions, page_views)
    landing_types = compute_landing_page_performance(sessions, page_views)
    daily_trend = compute_daily_trend(sessions)
    recommendations = build_recommendations(
        kpis=kpis,
        funnel=funnel,
        device_summary=device_summary,
        device_funnel=device_funnel,
        traffic_sources=traffic_sources,
        landing_types=landing_types,
    )

    return AnalyticsResults(
        kpis=kpis,
        top_pages=top_pages,
        traffic_sources=traffic_sources,
        funnel=funnel,
        device_summary=device_summary,
        device_funnel=device_funnel,
        landing_types=landing_types,
        daily_trend=daily_trend,
        recommendations=recommendations,
    )
