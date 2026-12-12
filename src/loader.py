"""Data loading and structural integrity validation for web traffic datasets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import pandas as pd

REQUIRED_SESSIONS_COLS = {
    "session_id",
    "user_id",
    "date",
    "start_time",
    "device",
    "browser",
    "channel",
    "medium",
    "landing_page",
    "pages_viewed",
    "engagement_time_sec",
    "engaged_session",
    "purchased",
    "revenue_inr",
}

REQUIRED_PAGE_VIEWS_COLS = {
    "session_id",
    "hit_number",
    "page_path",
    "page_type",
    "seconds_on_page",
}


@dataclass(frozen=True)
class ValidationReport:
    """Summary of dataset validation checks."""

    sessions_rows: int
    page_views_rows: int
    date_min: str
    date_max: str
    null_sessions_cells: int
    null_page_views_cells: int
    unmatched_sessions: int
    pages_viewed_mismatches: int
    engagement_time_mismatches: int
    purchase_confirmation_mismatches: int

    def is_valid(self) -> bool:
        """Return True when all integrity checks pass."""
        return (
            self.null_sessions_cells == 0
            and self.null_page_views_cells == 0
            and self.unmatched_sessions == 0
            and self.pages_viewed_mismatches == 0
            and self.engagement_time_mismatches == 0
            and self.purchase_confirmation_mismatches == 0
        )


def load_and_validate_data(
    data_dir: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame, ValidationReport]:
    """Load web_sessions.csv and page_views.csv and run integrity checks.

    Parameters
    ----------
    data_dir:
        Directory containing ``web_sessions.csv`` and ``page_views.csv``.

    Returns
    -------
    tuple[pd.DataFrame, pd.DataFrame, ValidationReport]
        Validated sessions DataFrame, page views DataFrame, and check summary.
    """
    base = Path(data_dir)
    sessions_path = base / "web_sessions.csv"
    page_views_path = base / "page_views.csv"

    if not sessions_path.exists():
        raise FileNotFoundError(f"Missing sessions file: {sessions_path}")
    if not page_views_path.exists():
        raise FileNotFoundError(f"Missing page views file: {page_views_path}")

    sessions = pd.read_csv(sessions_path)
    page_views = pd.read_csv(page_views_path)

    missing_s = REQUIRED_SESSIONS_COLS - set(sessions.columns)
    missing_h = REQUIRED_PAGE_VIEWS_COLS - set(page_views.columns)
    if missing_s:
        raise ValueError(f"web_sessions.csv missing columns: {sorted(missing_s)}")
    if missing_h:
        raise ValueError(f"page_views.csv missing columns: {sorted(missing_h)}")

    if sessions["session_id"].duplicated().any():
        raise ValueError("Duplicate session_id found in web_sessions.csv")
    if page_views.duplicated(["session_id", "hit_number"]).any():
        raise ValueError("Duplicate (session_id, hit_number) found in page_views.csv")

    sessions["date"] = pd.to_datetime(sessions["date"], format="%Y-%m-%d")
    page_views = page_views.sort_values(["session_id", "hit_number"]).reset_index(
        drop=True
    )

    pv_agg = (
        page_views.groupby("session_id", as_index=False)
        .agg(
            pv_count=("hit_number", "count"),
            pv_seconds=("seconds_on_page", "sum"),
        )
    )
    merged = sessions[["session_id", "pages_viewed", "engagement_time_sec"]].merge(
        pv_agg, on="session_id", how="outer"
    )

    confirmed_sessions = set(
        page_views.loc[page_views["page_path"] == "/order-confirmed", "session_id"]
    )
    purchased_sessions = set(
        sessions.loc[sessions["purchased"] == "Yes", "session_id"]
    )

    report = ValidationReport(
        sessions_rows=len(sessions),
        page_views_rows=len(page_views),
        date_min=sessions["date"].min().strftime("%Y-%m-%d"),
        date_max=sessions["date"].max().strftime("%Y-%m-%d"),
        null_sessions_cells=int(sessions.isna().sum().sum()),
        null_page_views_cells=int(page_views.isna().sum().sum()),
        unmatched_sessions=int(
            merged["pv_count"].isna().sum() + merged["pages_viewed"].isna().sum()
        ),
        pages_viewed_mismatches=int(
            (merged["pages_viewed"] != merged["pv_count"]).sum()
        ),
        engagement_time_mismatches=int(
            (merged["engagement_time_sec"] != merged["pv_seconds"]).sum()
        ),
        purchase_confirmation_mismatches=len(confirmed_sessions ^ purchased_sessions),
    )

    if not report.is_valid():
        raise ValueError(f"Dataset integrity validation failed: {report}")

    return sessions, page_views, report


def validation_to_dict(report: ValidationReport) -> Dict[str, int | str | bool]:
    """Convert ValidationReport to a JSON-serializable dictionary."""
    return {
        "sessions_rows": report.sessions_rows,
        "page_views_rows": report.page_views_rows,
        "date_min": report.date_min,
        "date_max": report.date_max,
        "null_sessions_cells": report.null_sessions_cells,
        "null_page_views_cells": report.null_page_views_cells,
        "unmatched_sessions": report.unmatched_sessions,
        "pages_viewed_mismatches": report.pages_viewed_mismatches,
        "engagement_time_mismatches": report.engagement_time_mismatches,
        "purchase_confirmation_mismatches": report.purchase_confirmation_mismatches,
        "is_valid": report.is_valid(),
    }
