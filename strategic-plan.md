# Performance Bottleneck Identification — Strategic Plan

## 1. Purpose

Performance issues (slow responses, timeouts, crashes under load) directly
harm user experience and can take down a system in production. This document
lays out a repeatable methodology for finding performance bottlenecks before
they reach users, and applies it to a hands-on load test against a public
demo target.

## 2. Performance Testing Methodologies

| Type | Goal | How it's run |
|---|---|---|
| **Load testing** | Verify the system behaves correctly under an *expected* concurrent-user load. | Ramp up to a target number of virtual users (VUs) and hold steady, measuring latency/error rate/throughput. |
| **Stress testing** | Find the *breaking point* — the load level at which the system degrades or fails. | Keep increasing VUs/RPS past expected levels until errors spike or response time collapses. |
| **Soak (endurance) testing** | Catch problems that only appear over time — memory leaks, connection-pool exhaustion, disk fill-up, log growth. | Run a moderate, sustained load for hours/days rather than minutes. |
| **Spike testing** | Verify the system survives a sudden, short burst of traffic (e.g., a flash sale, a viral link). | Jump from baseline to a much higher VU count almost instantly, then back down. |
| **Scalability testing** | Determine how performance changes as resources (CPU, nodes, DB replicas) are added. | Repeat a fixed load test at different infrastructure sizes and compare. |

## 3. Strategies for Identifying Bottlenecks

1. **Baseline first.** Measure single-user response times before adding load,
   so degradation under load can be attributed correctly.
2. **Layered monitoring.** Watch metrics at every tier simultaneously so a
   slowdown can be traced to its source rather than guessed at:
   - **Client/network:** DNS, TLS handshake, TTFB, total request time.
   - **Application/web server:** request queue depth, thread/worker pool
     utilization, GC pauses (for managed runtimes).
   - **Database:** query latency, lock waits, connection-pool saturation,
     slow-query logs.
   - **Infrastructure:** CPU, memory, disk I/O, network I/O, container/pod
     restarts.
3. **Profiling.** Use application profilers (e.g., `py-spy`, `cProfile`,
   Java Flight Recorder, Chrome DevTools Performance tab) on the
   slowest endpoints identified by the load test to see where time is
   actually spent (CPU-bound code vs. I/O wait vs. lock contention).
4. **Correlate load-test output with resource graphs.** Overlay the load
   tool's RPS/latency timeline against server CPU/memory/DB graphs (e.g., in
   Grafana) to see which resource saturates first as load increases — that
   resource is the bottleneck.
5. **Isolate variables.** Change one thing at a time (cache on/off, DB index
   added, replica count) and re-run the same test to confirm the fix's
   effect, rather than changing several things and guessing which helped.
6. **Iterate.** Fix the top bottleneck, re-test, and repeat — the bottleneck
   often moves to a different component once the first one is resolved.

## 4. Key Metrics to Monitor

| Metric | Why it matters |
|---|---|
| **Response time (avg, median, p90/p95/p99)** | Averages hide tail latency; p95/p99 reveal the worst experience a meaningful slice of users actually gets. |
| **Throughput (requests/sec, transactions/sec)** | Shows how much load the system is actually sustaining, and whether throughput plateaus (a sign of saturation) as VUs increase. |
| **Error rate (%)** | Rising errors under load (5xx, timeouts, connection resets) are often the clearest signal that a limit has been hit. |
| **Resource utilization (CPU %, memory, disk I/O, network I/O)** | Identifies *which* physical resource is the constraint. |
| **Concurrent users / active connections** | Correlates the above metrics to "how much load was actually applied" at each point in time. |
| **Database metrics (query latency, connection pool usage, lock waits)** | The DB is the most common real-world bottleneck; these pinpoint it specifically. |

(This plan tracks all six; the hands-on test below captures response time,
throughput, and error rate directly from the load tool, and discusses the
others as what *would* be layered in against a real target system.)

## 5. Tools

- **Load generation:** Locust (Python, used here), k6 (JS), Apache JMeter,
  Gatling.
- **APM / tracing:** Grafana + Prometheus, Datadog, New Relic, OpenTelemetry.
- **Profiling:** py-spy / cProfile (Python), async-profiler / JFR (Java),
  Chrome DevTools (frontend/Node).
- **System-level monitoring:** `htop`/Task Manager, `iostat`, cloud provider
  dashboards (CloudWatch, Azure Monitor, GCP Ops).

## 6. Target Used for the Hands-On Test

**Target:** [demoblaze.com](https://www.demoblaze.com) / its backing API at
`api.demoblaze.com`.

Demoblaze is a publicly hosted demo e-commerce site that its maintainers
publish specifically for QA/test-automation practice (it's used across
countless test-automation courses and tutorials for exactly this purpose),
which makes it an appropriate and low-risk public target for a short,
light load test — unlike scanning/load-testing an arbitrary production
site without authorization.

To stay within "safe, non-disruptive" bounds, the test below used a small
number of virtual users (10), a gradual spawn rate, and a short duration
(5 minutes), simulating realistic think-time between actions rather than
hammering the API as fast as possible.

## 7. Simulated User Journey

The Locust script (`locustfile.py`) simulates four weighted actions per
virtual user, matching how a real shopper would actually spend their time
on the site (mostly browsing, occasionally logging in or adding to cart):

1. **View product catalog** — `GET /entries` (weight 4)
2. **View a single product** — `POST /view` (weight 3)
3. **Log in** — `POST /login` (weight 2)
4. **Add item to cart** — `POST /addtocart` (weight 1)

## 8. Execution Plan

1. `pip install locust` in an isolated virtual environment.
2. Run headless for 5 minutes at 10 users, spawn rate 2 users/sec:
   ```bash
   locust -f locustfile.py --headless -u 10 -r 2 -t 5m \
       --csv=results/demoblaze --html=results/report.html
   ```
3. Capture Locust's live/summary console output (response time percentiles,
   RPS, failure count) as the deliverable screenshot.
4. Review the generated CSV/HTML report for per-endpoint breakdowns.
5. Analyze results against the metrics/methodology above (see
   `results/analysis.md` after the run).

## 9. Expected Analysis Outputs

- Per-endpoint p50/p95/p99 response times, to spot which action (catalog
  browse vs. login vs. add-to-cart) is slowest.
- Overall error rate — any non-200 responses or connection failures.
- Throughput (RPS) achieved at 10 concurrent users, as a baseline for a
  future stress test that would ramp VUs until errors/latency spike.
