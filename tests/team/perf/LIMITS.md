# Performance and Recovery: Limits Set Before Testing

Status: committed BEFORE any measured k6 run.

## Operation under test
Lend a book to a reader: POST /order/lend/ (view `order_lend`, form fields
`reader`, `book`, `days`). A successful lend answers with an HTTP 302 redirect
to the loans list.
The loan is then closed through `order_close` (route `close/<order_id>/`) only
to restore the starting data, so every iteration starts from the same state.
Close requests are tagged separately and excluded from all results.

## Workloads
| Workload | Simulated users | Warm-up (ignored) | Measured | Runs |
|----------|-----------------|-------------------|----------|------|
| A        | 1               | 10 s              | 60 s     | 2    |
| B        | 5 at the same time | 10 s           | 60 s     | 2    |

Each user logs in once, then repeats lend -> close -> 1 s think time.
Each user has its own book and reader, so users never compete for the same
book row. The database is reset and reseeded before every run.
Same build, machine and starting data for all four runs.

## Limits (apply to both workloads)
| Measure | Limit |
|---------|-------|
| Response time | p95 of lend <= 500 ms |
| Unexpected failures | < 1 % of lend requests |

p95 is the response time that 95 out of every 100 measured lend requests
finished within.

"Unexpected failure" means any lend response other than the HTTP 302 redirect
that a valid lend returns, such as a 5xx error, a timeout, a dropped
connection, or an HTTP 200 (the form shown again with an error, which is how
this application reports a rejected lend). The test data is designed so that
no rejection should occur, so any rejection during a run is treated as
unexpected.

## Why these limits suit this operation
- Lending is an interactive action performed by a librarian at a desk. Under
  about half a second it feels immediate; much beyond that the librarian is
  left waiting with a reader in front of them.
- Lend is state-changing (it creates a loan, reduces available copies and
  writes an audit entry), so an unexpected failure is costly. That is why the
  failure limit is strict at 1 %.
- Five simultaneous users is assumed to be a realistic peak for a
  single-library MIS (a few staff at the desk at once), and the same limits
  are used for one and five users so the two workloads are directly comparable.
- The 500 ms limit is a target, not a prediction of our results. It was fixed
  before testing and the runs will be reported against it, pass or fail.

## Environment
- OS: Windows 11 Pro
- CPU / RAM: Intel Core i7-10610U @ 1.80 GHz, 16 GB (16,157 MB)
- Python / Django: 3.13.9 / 5.2.8
- Stack: Docker containers: web (gunicorn, port 8000, image library-django:dev),
  PostgreSQL 18 (pgvector/pgvector:0.8.7-pg18), Redis 8.10.2, Celery worker
- Gunicorn workers: [FILL: number of workers]
- Image built from: [FILL: image ID from `docker image ls library-django`]
- Load generator: Grafana k6 v2.4.0 (commit dd9395906d, go1.26.11,
  windows/amd64), run on the SAME machine as the app and database (a
  limitation: the load generator competes with the server for CPU)
- Machine state during runs: plugged in, best-performance power mode, other
  applications closed
- Baseline branch / commit: maha/performance / 980ea2624ea7eabbb521b0da599280416d5c6380