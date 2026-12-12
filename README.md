# Web Traffic Analytics — VirtualWorks Task 3

End-to-end Python analytics pipeline, visualizations, and automated reporting for a fictional online stationery store (`1-31 October 2026`).

**Source:** VirtualWorks practice traffic data, October 2026 (`web_sessions.csv` + `page_views.csv`)

---

## Key Findings (1-31 October 2026)

| Metric | Value (1-31 October 2026) | How Calculated |
|---|---|---|
| **Users** | `6,439` | Distinct `user_id` in `web_sessions.csv` |
| **Sessions** | `12,480` | Total rows in `web_sessions.csv` |
| **Page views** | `32,789` | Total rows in `page_views.csv` |
| **Average engagement time / session** | `102.89 s (1m 43s)` | Mean of `engagement_time_sec` |
| **Engagement rate** | `76.82%` (`9,587 / 12,480`) | `engaged_session == 'Yes'` / total sessions |
| **Bounce rate** | `23.18%` (`2,893 / 12,480`) | `1 - engagement_rate` |
| **Purchases / Conversion rate** | `651` (`5.22%`) | `purchased == 'Yes'` / total sessions (`INR 562,632` total revenue) |

### Visitor Journey & Bottlenecks (1-31 October 2026)

| Step | Sessions Reaching It | % of Previous Step |
|---|---|---|
| Product page (`/product/*`) | `7,291` (`58.42%` of sessions) | — (entry step) |
| Cart (`/cart`) | `3,018` (`24.18%` of sessions) | `41.39%` (`-58.61%` drop) |
| Checkout (`/checkout`) | `1,696` (`13.59%` of sessions) | `56.20%` (`-43.80%` drop) |
| Payment (`/checkout/payment`) | `1,164` (`9.33%` of sessions) | `68.63%` (`-31.37%` drop) |
| Order confirmed (`/order-confirmed`) | `651` (`5.22%` of sessions) | `55.93%` (`-44.07%` drop) |

### Mobile vs Desktop Highlight (1-31 October 2026)

- **Mobile** brings **64.47%** of sessions (`8,046`) and engages at the same rate as Desktop (`76.83%` vs `76.64%`), yet converts at **4.21%** vs Desktop's **7.64%** (`291` orders).
- The bottleneck is specifically at **Payment → Order confirmed**: Desktop completes **79.08%** (`291 / 368`), whereas Mobile completes only **46.69%** (`339 / 726`, a **53.31% drop-off**).

---

## Project Structure

```text
Web-Traffic-Analytics/
├── data/
│   ├── web_sessions.csv          # 12,480 session records (1-31 Oct 2026)
│   ├── page_views.csv            # 32,789 hit-level page views
│   └── metrics_guide.md          # Metric definitions reference
├── src/
│   ├── __init__.py
│   ├── loader.py                 # CSV loading & cross-file integrity checks
│   ├── metrics.py                # KPIs, top pages/sources, funnel, device breakdown
│   ├── charts.py                 # 4 publication-ready matplotlib/seaborn charts
│   └── report_builder.py         # CSV/JSON exports, Markdown & filled DOCX report
├── tests/
│   └── test_analytics.py         # Pytest suite validating metrics and pipeline
├── outputs/
│   ├── charts/                   # Generated PNG charts
│   └── *.csv / summary_metrics.json
├── reports/
│   ├── traffic_report_template.docx
│   ├── web_traffic_report.docx   # Populated Task 3 Word report
│   └── web_traffic_report.md     # Full Markdown report
├── main.py                       # Pipeline CLI entry point
└── requirements.txt
```

---

## Quickstart

```bash
pip install -r requirements.txt
python main.py
python -m pytest -v
```
