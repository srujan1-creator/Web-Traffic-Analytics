# Web Traffic Report

**Data Analytics Internship — Task 3**  
**Source:** VirtualWorks practice traffic data, October 2026  
**Date Range:** 1-31 October 2026

---

## 1. Key Numbers

| Metric | Value (1-31 October 2026) | How Calculated |
|---|---|---|
| Users | 6,439 (1-31 October 2026) | Count of distinct `user_id` in `web_sessions.csv` |
| Sessions | 12,480 (1-31 October 2026) | Total rows in `web_sessions.csv` |
| Page views | 32,789 (1-31 October 2026) | Total rows in `page_views.csv` |
| Average engagement time per session | 102.89 s (1m 43s) (1-31 October 2026) | Mean of `engagement_time_sec` across 12,480 sessions |
| Engagement rate | 76.82% (9,587 / 12,480; 1-31 October 2026) | Sessions with `engaged_session = Yes` / total sessions |
| Bounce rate | 23.18% (2,893 / 12,480; 1-31 October 2026) | `1 - engagement_rate` |
| Purchases & Conversion rate (bonus) | 651 orders / 5.22% (1-31 October 2026) | Sessions with `purchased = Yes` / total sessions (Total revenue: INR 562,632, AOV: INR 864.26) |

![Daily Sessions and Conversion Rate](../outputs/charts/01_daily_traffic_and_conversions.png)

## 2. Top 5 Pages and Top 3 Traffic Sources

### Top 5 Pages (1-31 October 2026)

| Rank | Page Path | Page Views | Share of Views | Unique Sessions | Avg Seconds on Page |
|---|---|---|---|---|---|
| 1 | `/` | 4,259 (1-31 October 2026) | 12.99% | 4,198 (1-31 October 2026) | 19.3 s |
| 2 | `/cart` | 3,278 (1-31 October 2026) | 10.00% | 3,018 (1-31 October 2026) | 24.5 s |
| 3 | `/offers` | 2,089 (1-31 October 2026) | 6.37% | 2,089 (1-31 October 2026) | 25.8 s |
| 4 | `/checkout` | 1,696 (1-31 October 2026) | 5.17% | 1,696 (1-31 October 2026) | 54.4 s |
| 5 | `/category/pens` | 1,229 (1-31 October 2026) | 3.75% | 1,153 (1-31 October 2026) | 23.9 s |

### Top 3 Traffic Sources (1-31 October 2026)

| Rank | Channel (Medium) | Sessions | Share | Engagement Rate | Purchases | Conversion Rate | Revenue (INR) |
|---|---|---|---|---|---|---|---|
| 1 | Organic Search (`organic`) | 4,692 (1-31 October 2026) | 37.60% | 74.85% | 252 (1-31 October 2026) | 5.37% | INR 219,278 |
| 2 | Direct (`(none)`) | 2,793 (1-31 October 2026) | 22.38% | 78.98% | 128 (1-31 October 2026) | 4.58% | INR 107,858 |
| 3 | Social (`social`) | 2,049 (1-31 October 2026) | 16.42% | 77.45% | 110 (1-31 October 2026) | 5.37% | INR 95,467 |

![Top 5 Pages and Traffic Sources](../outputs/charts/02_top_pages_and_sources.png)

## 3. Visitor Journey and Drop-off

Funnel counts unique sessions reaching each step during 1-31 October 2026:

| Step | Sessions Reaching It | % of Previous Step | Drop-off from Previous Step |
|---|---|---|---|
| Product page | 7,291 (58.42% of sessions; 1-31 October 2026) | — (entry step; 58.42% of all 12,480 sessions) | — |
| Cart | 3,018 (24.18% of sessions; 1-31 October 2026) | 41.39% (1-31 October 2026) | -58.61% (4,273 sessions) |
| Checkout | 1,696 (13.59% of sessions; 1-31 October 2026) | 56.20% (1-31 October 2026) | -43.80% (1,322 sessions) |
| Payment | 1,164 (9.33% of sessions; 1-31 October 2026) | 68.63% (1-31 October 2026) | -31.37% (532 sessions) |
| Order confirmed | 651 (5.22% of sessions; 1-31 October 2026) | 55.93% (1-31 October 2026) | -44.07% (513 sessions) |

> **Key Journey Insight (1-31 October 2026):** The largest absolute drop occurs between **Product page** and **Cart** (-58.61%, 4,273 sessions lost), while the steepest late-stage drop is **Payment -> Order confirmed** (-44.07%, 513 of 1,164 payment sessions lost).

![Visitor Journey Funnel](../outputs/charts/03_visitor_journey_funnel.png)

## 4. Mobile vs Desktop

Comparison across 1-31 October 2026 (with Tablet also shown for completeness: 624 sessions, 5.00% share, 21 purchases, 3.37% CVR):

| Metric | Mobile (1-31 Oct 2026) | Desktop (1-31 Oct 2026) | Gap (Desktop vs Mobile) |
|---|---|---|---|
| Sessions (share) | 8,046 (64.47%) | 3,810 (30.53%) | Mobile +4,236 sessions |
| Users | 4,114 | 1,989 | Mobile +2,125 users |
| Avg engagement time | 96.12 s | 117.76 s | Desktop +21.64 s |
| Engagement rate | 76.83% | 76.64% | -0.19 pp |
| Bounce rate | 23.17% | 23.36% | +0.19 pp |
| Product -> Cart continuation | 41.77% | 40.43% | -1.33 pp |
| Cart -> Checkout continuation | 56.44% | 54.79% | -1.66 pp |
| Checkout -> Payment continuation | 65.52% | 74.80% | +9.27 pp |
| Payment -> Order confirmed | 46.69% | 79.08% | **+32.38 pp** |
| Purchases | 339 | 291 | Mobile +48 orders |
| Conversion rate | 4.21% | 7.64% | **Desktop +3.42 pp (1.81x)** |
| Revenue (INR) / AOV | INR 287,299 / INR 847.49 | INR 260,938 / INR 896.69 | Desktop AOV +INR 49.20 |

![Mobile vs Desktop Comparison](../outputs/charts/04_mobile_vs_desktop_comparison.png)

## 5. Recommendations

| Recommendation | The Number Behind It | Expected Effect |
|---|---|---|
| **1.** Fix mobile payment friction (add one-tap UPI/wallet express checkout, autofill OTP/cards, and simplify mobile payment form fields). | 1-31 Oct 2026: Mobile drives 64.47% of sessions (8,046), yet only 46.69% of mobile payment sessions confirm an order (339/726, 387 drop-offs) vs 79.08% on desktop; overall mobile conversion is 4.21% vs desktop 7.64%. | Closing half the payment-completion gap (to 62.9%) would yield ~118 additional orders/month (~INR 100,004 incremental revenue at mobile AOV INR 847). |
| **2.** Improve Product-to-Cart conversion with sticky mobile/desktop Add-to-Cart CTAs, clear delivery/bundle pricing above the fold, and one-click cart previews. | 1-31 Oct 2026: 7,291 sessions reached a product page, but only 3,018 reached /cart (41.39% continuation; 58.61% / 4,273 sessions dropped off—the largest single-step drop in the funnel). | Lifting Product-to-Cart continuation by 5 percentage points (from 41.4% to 46.4%) would bring ~365 extra sessions into the cart funnel. |
| **3.** Embed inline product cards/CTAs on high-traffic blog landing pages and reallocate growth budget toward high-intent Paid Search. | 1-31 Oct 2026: Blog landing pages draw 2,730 sessions with high reading time (117.1s) but a 32.49% bounce rate and only 2.93% conversion; meanwhile Paid Search converts at 6.69% (81.61% engagement) across 1,180 sessions. | Reducing blog bounce rate toward the site average (23.18%) and converting 1% more blog readers to product buyers adds ~27 orders/month while scaling Paid Search amplifies the highest-converting acquisition channel. |
