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
| Dependency audit | pip-audit 2.10.1 | Known vulnerabilities in `requirements.txt` | Done |
| Dynamic scan | OWASP ZAP baseline scan (passive), not signed in | Common web weaknesses of the sign-in and register pages | Done |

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

pip-audit 2.10.1, run on 2026-11-28 from the repository root against the app's `requirements.txt`
(52 pinned lines, 53 packages audited including their dependencies):

    pip-audit -r requirements.txt -f json -o tests\team\evidence\security\pip-audit.json

Result: no known vulnerabilities found (53 packages audited, 0 vulnerabilities). Limits: Python
packages only, against the advisories known on the run date. The Docker image's system packages
and the Tailwind script that the pages load from a CDN were not audited.

Evidence: `tests/team/evidence/security/pip-audit.txt` and `pip-audit.json`.

## 5. Dynamic scan (OWASP ZAP baseline)

ZAP 2.17.0, baseline scan (passive: it crawls and inspects the
responses and sends no attacks), run on 2026-11-29 against
`http://host.docker.internal:8000`, **not signed in**, from a clean baseline:

    docker run --rm -v "%cd%\tests\team\evidence\security:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t http://host.docker.internal:8000 -r zap-report.html -J zap-report.json

Scan configuration: the stack allows the host name `host.docker.internal` (`ALLOWED_HOSTS` in the
local, untracked `.env`), because ZAP reaches the app through that name. A first scan without it
received `400 Bad Request` for every request (Django refuses unknown host names) and was discarded.
The stack runs with `DEBUG=True`, the value in `.env.example` for local development.

Scope: 9 URLs (the root, the sign-in and register pages, `robots.txt` and `sitemap.xml`). The signed-in
pages were not scanned.

Result: 0 failures, 10 warnings, 58 rules passed.

| ZAP alert (ZAP's own risk rating) | Count | Where | Assessment |
| --- | --- | --- | --- |
| Content Security Policy (CSP) Header Not Set (Medium) | 5 | Sign-in, register, root, 404 pages | SEC-01 |
| Sub Resource Integrity Attribute Missing (Medium) | 5 | Sign-in, register, root | SEC-03 |
| Cross-Domain JavaScript Source File Inclusion (Low) | 4 | Sign-in, register, root | SEC-03 |
| Cookie No HttpOnly Flag (Low) | 5 | Sign-in, register, root | SEC-04 |
| Permissions Policy Header Not Set (Low) | 5 | Sign-in, register, root, 404 pages | SEC-06 |
| Cross-Origin-Embedder-Policy Header Missing or Invalid (Low) | 4 | Sign-in, register, root | SEC-06 |
| Cross-Origin-Resource-Policy Header Missing or Invalid (Low) | 4 | Sign-in, register, root | SEC-06 |
| User Controllable HTML Element Attribute, Potential XSS (Informational) | 6 | Register page (all six form fields) | SEC-05 |
| Non-Storable Content (Informational) | 3 | Redirects and pages | Informational. No action. |
| Storable and Cacheable Content (Informational) | 5 | Pages | Informational. No action. |
| Authentication Request Identified (Informational) | 1 | Sign-in | ZAP found the sign-in form. Not a weakness. |
| Session Management Response Identified (Informational) | 6 | Sign-in, register, root | ZAP found the session cookie. Not a weakness. |

Evidence: `tests/team/evidence/security/zap-report.html` and `zap-report.json`. The risk ratings above are the ones in the report.

## 6. Findings

| ID | Where | Observation | Standard | Severity | Root cause | Outcome and linked risk |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-01 | All pages (sign-in page measured; confirmed by ZAP on sign-in, register and 404 pages) | No Content-Security-Policy header is sent. ZAP rates it Medium. | OWASP Top 10 A05 Security Misconfiguration | Low | The header is not configured in the app. The pages load Tailwind from cdn.tailwindcss.com, which a policy would have to allow. We rate it Low, not Medium: the header is a second layer of defence, and ZAP reported no injection alert apart from the informational hint in SEC-05. | Open. Defence in depth. No linked risk in the register. |
| SEC-02 | All pages (sign-in page measured) | No Strict-Transport-Security header is sent. | OWASP Top 10 A05 Security Misconfiguration | Informational | The stack is tested over HTTP on localhost, where the header does not apply. | Only meaningful over HTTPS. The deployed setup was not tested. No linked risk. |
| SEC-03 | Base template (all pages) | The pages load a script from another domain (the Tailwind CDN) without an integrity attribute, so a changed or compromised file would run on every page, including librarian sessions. ZAP rates the missing integrity attribute Medium. The browser console also warns that this CDN script is not meant for production. | OWASP Top 10 A08 Software and Data Integrity Failures | Medium | Tailwind is loaded as a CDN script in the template, with no pinned file and no integrity attribute. | Open. Possible fix: build the styles into a local file, or pin the script with an integrity attribute. |
| SEC-04 | Sign-in, register, root | ZAP reports a cookie without the HttpOnly flag: csrftoken. ZAP rates it Low. | OWASP Top 10 A05 Security Misconfiguration | Low | settings.py does not set CSRF_COOKIE_HTTPONLY, so Django's default (False) applies. The session cookie is not reported. | Framework default, not changed. The app's script takes the CSRF token from a form field, so turning the flag on would probably be possible; not tested. No linked risk. |
| SEC-05 | Register page | ZAP reports possible user-controlled HTML attributes (passive hint, 6 hits: first name, middle name, last name, email, password, confirm password). ZAP rates it Informational. | OWASP Top 10 A03 Injection | Informational | Not a vulnerability: Django escapes the output of template variables. | Checked by hand on `<fill: date>`: the input "><b>x came back escaped (&quot;&gt;&lt;b&gt;x) and no markup was rendered. ZAP's passive hint is a false positive. No linked risk. |
| SEC-06 | All pages | No Permissions-Policy, Cross-Origin-Embedder-Policy or Cross-Origin-Resource-Policy header is sent. ZAP rates each Low. | OWASP Top 10 A05 Security Misconfiguration | Low | The headers are not configured in the app. | Defence in depth. No linked risk. |
| SEC-07 | GET /api/v1/version/ | The endpoint answers anyone, without signing in. | OWASP Top 10 A05 Security Misconfiguration | Informational | By design: the code states that the commit hash of a public repository is not sensitive, and the health check needs it. | Accepted exposure. |

Related integrity findings from the test basis (`TEST_BASIS.md`, section 5.2), logged as GitHub
Issues: the API accepts loan periods and due dates that the web forms refuse (V1, V2; risk R5),
a closed loan's return date can be rewritten (V5), and a loan created with a return date skips
the overdue check (V6). Issues: `<fill: issue numbers>`.

## 7. Link to the risk register

| Risk | Evidence from this area |
| --- | --- |
| R6 A reader does librarian actions | Access matrix: reader denied on every librarian page (404) and librarian API operation (403); 51 of 51 checks as expected. |
| R5 The 1 to 30 day loan limit can be bypassed | Confirmed through the API (V1, V2), see the issues above. |

## 8. Limits of this evidence

- The access matrix uses the rules in the code as its oracle. It does not show that the rules are right.
- ZAP ran as a passive baseline scan, not signed in, over 9 URLs. It does not test the signed-in
  pages or try attacks.
- The stack runs in local development mode over HTTP with `DEBUG=True`. Results about headers
  (HSTS) and cookies (Secure flag) describe this setup, not a deployed one.
- pip-audit covers Python packages only, on the run date.
- Severity is our judgement. Where it differs from ZAP's own rating, the finding says why.
