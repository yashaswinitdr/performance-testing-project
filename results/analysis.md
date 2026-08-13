# Load Test Results & Bottleneck Analysis

**Target:** `https://api.demoblaze.com` (public demo e-commerce API)
**Tool:** Locust 2.46.3 (Python), headless mode
**Load:** 10 virtual users, spawn rate 2/sec, 5-minute duration, 1–3s think-time between actions
**Run date:** 2026-08-11

## Summary Metrics

| Endpoint | # Requests | Failures | Avg (ms) | Median (ms) | p95 (ms) | p99 (ms) | Max (ms) | Throughput (req/s) |
|---|---|---|---|---|---|---|---|---|
| `GET /entries` (catalog) | 518 | 0 | 231 | 150 | 740 | 1200 | 1532 | 1.73 |
| `POST /view` (product detail) | 412 | 0 | 236 | 150 | 750 | 1300 | 1703 | 1.38 |
| `POST /login` | 265 | 1 (0.38%) | 222 | 150 | 650 | 990 | 1493 | 0.89 |
| `POST /addtocart` | 131 | 0 | 226 | 120 | 960 | 1400 | 1547 | 0.44 |
| **Aggregated** | **1326** | **1 (0.08%)** | **230** | **150** | **720** | **1200** | **1703** | **4.43** |

Full raw data: [`demoblaze_stats.csv`](demoblaze_stats.csv),
[`demoblaze_stats_history.csv`](demoblaze_stats_history.csv), interactive
report: [`report.html`](report.html), console screenshot:
[`performance_test_screenshot.png`](performance_test_screenshot.png).

## Analysis — Potential Bottlenecks

1. **Heavy median-to-tail spread (the main signal here).** Median latency
   sits around 150ms across every endpoint, but p95/p99 are 5–8x higher
   (650–1700ms). That gap — not the median itself — is what would be
   investigated first: a large majority of requests are fast, while a
   consistent minority are much slower. That pattern usually points to
   **queuing or contention** (e.g., a limited worker/connection pool that a
   request occasionally has to wait for) rather than every request being
   uniformly slow, which would instead suggest an under-provisioned
   resource affecting all traffic equally.

2. **`/view` and `/addtocart` have the worst tails**, despite `/view` and
   `/entries` doing comparable work (both return product data). `/view`'s
   p99.9/100% (1700ms) and `/addtocart`'s p95 (960ms) being the highest
   suggests these two per-item lookups may hit a slower code path (e.g., a
   per-request DB lookup keyed by `id`/`prod_id`) than `/entries`, which
   likely benefits from returning one cacheable, pre-computed catalog
   payload rather than doing a lookup per call. On a system we owned, the
   next step would be to profile exactly these two handlers and check
   whether the DB query for a single item is indexed and whether a
   response cache is in front of it.

3. **`/login` produced the only error** (a transient `502 Bad Gateway`)
   even at just 10 concurrent users and under 1 req/sec. A single
   occurrence at this load isn't conclusive, but it flags `/login` as the
   endpoint most worth targeting in a follow-up **stress test** (ramping
   VUs specifically against `/login`) to see whether the error rate climbs
   as concurrency increases — which would confirm it as an actual capacity
   limit rather than one-off network noise.

4. **Throughput (4.43 req/s aggregate) is not yet a system limit.** This
   was a deliberately light load test (10 users, multi-second think-time),
   not a stress test, so the flat throughput here reflects the traffic we
   generated, not a ceiling the target hit. A real bottleneck-finding
   exercise would follow the plan's stress-testing step: keep raising VUs
   until throughput stops increasing while latency and error rate keep
   climbing — that inflection point is where the true capacity limit (CPU,
   DB connections, thread pool, etc.) would reveal itself.

5. **Limits of this test.** Because this is a third-party public demo site
   rather than infrastructure we control, we only have the client-side
   view (response times, status codes) and none of the server-side signals
   (CPU, DB query time, connection-pool usage) called out in the strategic
   plan's "layered monitoring" section. On an owned system, those metrics
   would be pulled in alongside this same load-test data (e.g., via
   Grafana/Prometheus) to confirm *which* resource is actually saturating
   during the same time window, rather than inferring it indirectly from
   latency shape alone as done here.

## Suggested Next Steps

- Re-run as a **stress test**: ramp from 10 → 50 → 100+ VUs and watch for
  the point where p95/p99 latency and error rate (especially on `/login`)
  spike disproportionately to the increase in load.
- Add a **soak test** (moderate load held for 1+ hours) to check for
  degradation over time, which a 5-minute run cannot reveal.
- If this were an owned system: attach a profiler to the `/view` and
  `/addtocart` handlers specifically, and check DB query plans for the
  per-item lookup they perform.
