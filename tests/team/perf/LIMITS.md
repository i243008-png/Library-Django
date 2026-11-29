# Performance and Recovery: Limits Set Before Testing

Status: committed BEFORE any measured k6 run.

## Operation under test
Lend a book to a reader: POST /order/lend/ (view `order_lend`, form fields
`reader`, `book`, `days`). A successful lend answers with an HTTP 302 redirect
to the loans list. Only this request is timed. Sign-in happens once per
simulated user and is excluded.

## Workloads
| Workload | Simulated users | Warm-up (ignored) | Measured | Runs |
|----------|-----------------|-------------------|----------|------|
| A        | 1               | 10 s              | 60 s     | 2    |
| B        | 5 at the same time | 10 s           | 60 s     | 2    |

Each user signs in once as the librarian, then repeats: lend its own book to a
different reader, wait 1 s. Each user has its own book (1,000 copies) because
lend() locks the book row, so users never queue behind each other. Every
lend uses a fresh reader, so no "reader already holds the book" refusal occurs
and no return step is needed. Open loans therefore accumulate during a run
(about 70 per user); the availability check counts them through an indexed
relation, and this is stated as a limitation. The return operation is not
load-tested (the brief asks for one operation).
Same build, machine and starting data for all four runs; the database is reset
and reseeded before every run.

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
- Host OS: Windows 11 Pro
- Host CPU / RAM: Intel Core i7-10610U @ 1.80 GHz, 16 GB (16,157 MB)
- Application: upstream image ghcr.io/arezzon/library-django:main, image ID
  30cb89b78f84 (sha256:30cb89b78f84233e7ea025bf9b76722a24c0d0c89387dbdeb103cfaa39d781a3),
  created 2026-11-16, MIT licence. Its revision label is upstream commit
  41387855b3154761925b4eb8a00660e7e661a5c8, which is the baseline recorded in
  TEST_BASIS_DRAFT.md. The working tree (branch maha/performance, from main
  980ea2624ea7eabbb521b0da599280416d5c6380) has no application-code differences
  from that baseline (`git diff 41387855.. main -- library` is empty); the
  commits on top are tests and documentation only.
- Runtime inside the container: Python 3.12.16, Django 5.2.18, gunicorn with
  1 master and 3 worker processes (`docker top`)
- Stack (Docker Compose): web (gunicorn, port 8000), worker (Celery),
  PostgreSQL 18 (pgvector/pgvector:0.8.7-pg18), Redis 8.10.2
- Load generator: Grafana k6 v2.4.0 (commit dd9395906d, go1.26.11,
  windows/amd64), run on the SAME machine as the app and database (a
  limitation: the load generator competes with the server for CPU)
- Machine state during runs: plugged in, energy saver off, power mode
  [FILL: Best performance / Balanced], minikube stopped, other applications closed
- Reset before every run: same steps as tests/team/baseline/reset.ps1 (down -v,
  up -d, wait for the API, check_seed.py) on docker-compose.yml, whose image
  revision label was verified; the seeded data is then extended by
  tests/team/perf/perf_seed.py (10 readers, 10 books)