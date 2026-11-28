# Security testing

SE3002 Software Quality Engineering, Final Project (Fall 2026). Area 3, security.
System under test: Library-Django, Orders module (lend a book, return a book), baseline commit
`41387855b3154761925b4eb8a00660e7e661a5c8` (see `BASELINE.md`). All runs start from the baseline
(`tests/team/baseline/reset.ps1`, output `BASELINE CLEAN`).

## 1. Method

| Technique | Tool | What it covers | Status |
| --- | --- | --- | --- |
| Access matrix: each role against each page and API endpoint | Playwright (own test `tests/team/e2e/tests/security-access.spec.ts`) | Authentication and authorisation of the two workflows | Done |
| Response header check | Playwright (same test) | Security headers of the sign-in page | Done |
| Dependency audit | pip-audit | Known vulnerabilities in `requirements.txt` | `<fill: not run yet>` |
| Dynamic scan | OWASP ZAP baseline scan | Common web weaknesses of the running app | `<fill: not run yet>` |

## 2. Access matrix

Roles: not signed in, reader (`reader@library.com`), librarian (`librarian@library.com`).
The expected values are the rules written in the code (the decorators and permission classes):
pages redirect to the sign-in page when not signed in and answer 404 to a signed-in account
without the role; API operations answer 401 when not signed in, 403 without the role, and 404 for
another reader's loan. The requests only read, or send an empty body that is refused or rejected,
and use a loan id that does not exist for PATCH and DELETE, so no data changes.

Result (run 2026-11-28, Playwright 1.65.1, 6 tests passed): all 17 requests for each of the 3
roles (51 checks) returned the expected status code. A signed-in librarian request without the
CSRF token was refused with 403.

| Request | Anonymous | Reader | Librarian |
| --- | --- | --- | --- |
| GET /order/lend/ | 302 | 404 | 200 |
| GET /order/all/ | 302 | 404 | 200 |
| GET /order/my/ | 302 | 200 | 200 |
| GET /order/close/{id}/ | 302 | 404 | 200 |
| GET /order/update/{id}/ | 302 | 404 | 200 |
| GET /order/reservations/desk/ | 302 | 404 | 200 |
| GET /book/ | 302 | 200 | 200 |
| GET /api/v1/order/ | 401 | 200 | 200 |
| POST /api/v1/order/ (empty body) | 401 | 403 | 400 |
| PATCH /api/v1/order/{missing id}/ | 401 | 403 | 404 |
| DELETE /api/v1/order/{missing id}/ | 401 | 403 | 404 |
| GET /api/v1/order/{own loan}/ | 401 | 200 | 200 |
| GET /api/v1/order/{another reader's loan}/ | 401 | 404 | 200 |
| GET /api/v1/user/ | 401 | 403 | 200 |
| GET /api/v1/book/ | 401 | 200 | 200 |
| POST /api/v1/book/ (empty body) | 401 | 403 | 400 |
| GET /api/v1/version/ | 200 | 200 | 200 |

Evidence: `tests/team/evidence/security/access-matrix.md` and `access-matrix-results.json`.

Limit of this evidence: the expected values come from the rules in the code, so the matrix shows
that the app behaves as its code promises. It does not show that those rules are the right ones.

## 3. Security headers (sign-in page)

| Header | Observed | Note |
| --- | --- | --- |
| X-Content-Type-Options | `nosniff` | Present |
| X-Frame-Options | `DENY` | Present |
| Referrer-Policy | `same-origin` | Present |
| Content-Security-Policy | not sent | See SEC-01 |
| Strict-Transport-Security | not sent | See SEC-02 |

Evidence: `tests/team/evidence/security/security-headers.json`.

## 4. Dependency audit (pip-audit)

## 4. Dependency audit (pip-audit)

pip-audit 2.10.1, run on 2026-11-28 from the repository root against the app's `requirements.txt` (52 pinned lines, 53 packages audited including their dependencies):

    pip-audit -r requirements.txt -f json -o tests\team\evidence\security\pip-audit.json

Result: no known vulnerabilities found (53 packages audited, 0 vulnerabilities). Limits: Python packages only, against the advisories known on the run date. The Docker image's system packages and the Tailwind script that the pages load from a CDN were not audited.

Evidence: `tests/team/evidence/security/pip-audit.txt` and `pip-audit.json`.

## 5. Dynamic scan (OWASP ZAP)

`<fill: ZAP version, scan type (baseline), target, date, alerts by risk level, and the alerts that
were reviewed. Evidence: tests/team/evidence/security/zap-report.html>`

## 6. Findings

| ID | Where | Observation | Standard | Severity | Root cause | Outcome and linked risk |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-01 | All pages (sign-in page measured) | No Content-Security-Policy header is sent. | OWASP Top 10 A05 Security Misconfiguration | Low | The header is not configured in the app. The pages load Tailwind from cdn.tailwindcss.com (the browser console warns about this), which a policy would have to allow. | Observation, defence in depth. No linked risk in the register. |
| SEC-02 | All pages (sign-in page measured) | No Strict-Transport-Security header is sent. | OWASP Top 10 A05 Security Misconfiguration | Informational | The stack is tested over HTTP on localhost, where the header does not apply. | Only meaningful over HTTPS. The deployed setup was not tested. No linked risk. |
| SEC-03 | GET /api/v1/version/ | The endpoint answers anyone, without signing in. | OWASP Top 10 A05 Security Misconfiguration | Informational | By design: the code states that the commit hash of a public repository is not sensitive, and the health check needs it. | Accepted exposure. |

Related integrity findings from the test basis (`TEST_BASIS.md`, section 5.2), logged as GitHub
Issues: the API accepts loan periods and due dates that the web forms refuse (V1, V2; risk R5),
a closed loan's return date can be rewritten (V5), and a loan created with a return date skips
the overdue check (V6). Issues: `<fill: issue numbers>`.

## 7. Link to the risk register

| Risk | Evidence from this area |
| --- | --- |
| R6 A reader does librarian actions | Access matrix: reader denied on every librarian page (404) and librarian API operation (403); 51 of 51 checks as expected. |
| R5 The 1 to 30 day loan limit can be bypassed | Confirmed through the API (V1, V2), see the issues above. |
