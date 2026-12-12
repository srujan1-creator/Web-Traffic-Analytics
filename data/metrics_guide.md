# Metrics guide (web_sessions.csv + page_views.csv)

Date range of both files: 1-31 October 2026. One row in web_sessions.csv = one visit (session).
One row in page_views.csv = one page seen during a visit; `hit_number` is its order in the visit.

| Metric | Meaning | How to calculate |
|---|---|---|
| Users | Different people (devices) | count of distinct `user_id` |
| Sessions | Visits | number of rows in web_sessions.csv |
| Page views | Pages seen | number of rows in page_views.csv |
| Average engagement time | Time actively on the site per session | mean of `engagement_time_sec` |
| Engaged session | Lasted 10 seconds or more, or 2+ pages, or a purchase | `engaged_session` = Yes |
| Engagement rate | Share of sessions that were engaged | engaged sessions / sessions |
| Bounce rate | Share of sessions that were NOT engaged | 1 - engagement rate |
| Conversion rate | Share of sessions with a purchase | `purchased` = Yes / sessions |

## Google Sheets
- Users: `=COUNTUNIQUE(B2:B)` on the user_id column.
- Top pages: insert a pivot table on page_views (rows: page_path, values: COUNTA of session_id), sort descending.
- Journey: in page_views, a pivot table with rows page_path and values COUNTUNIQUE of session_id gives the sessions that
  reached each page (for example /cart, /checkout, /checkout/payment, /order-confirmed).

## pandas
```python
import pandas as pd
s = pd.read_csv('web_sessions.csv'); h = pd.read_csv('page_views.csv')
users = s.user_id.nunique(); sessions = len(s); views = len(h)
engagement_rate = (s.engaged_session == 'Yes').mean()
top_pages = h.page_path.value_counts().head(5)
steps = ['/cart', '/checkout', '/checkout/payment', '/order-confirmed']
reached = {p: h.loc[h.page_path == p, 'session_id'].nunique() for p in steps}
# by device: join first
h2 = h.merge(s[['session_id', 'device']], on='session_id')
```

Product pages all start with /product/. To count "sessions that saw any product page" use
`h.page_path.str.startswith('/product/')`.
