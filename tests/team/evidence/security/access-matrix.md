# Access matrix (results)

Run: 2026-11-28T17:51:32.095Z. Each cell: expected, then actual. Expected values are the rules written in the code.

| Request | Anonymous | Reader | Librarian |
| --- | --- | --- | --- |
| GET /order/lend/ | 302 / 302 OK | 404 / 404 OK | 200 / 200 OK |
| GET /order/all/ | 302 / 302 OK | 404 / 404 OK | 200 / 200 OK |
| GET /order/my/ | 302 / 302 OK | 200 / 200 OK | 200 / 200 OK |
| GET /order/close/{id}/ | 302 / 302 OK | 404 / 404 OK | 200 / 200 OK |
| GET /order/update/{id}/ | 302 / 302 OK | 404 / 404 OK | 200 / 200 OK |
| GET /order/reservations/desk/ | 302 / 302 OK | 404 / 404 OK | 200 / 200 OK |
| GET /book/ | 302 / 302 OK | 200 / 200 OK | 200 / 200 OK |
| GET /api/v1/order/ | 401 / 401 OK | 200 / 200 OK | 200 / 200 OK |
| POST /api/v1/order/ (empty body) | 401 / 401 OK | 403 / 403 OK | 400 / 400 OK |
| PATCH /api/v1/order/{missing id}/ | 401 / 401 OK | 403 / 403 OK | 404 / 404 OK |
| DELETE /api/v1/order/{missing id}/ | 401 / 401 OK | 403 / 403 OK | 404 / 404 OK |
| GET /api/v1/order/{own loan}/ | 401 / 401 OK | 200 / 200 OK | 200 / 200 OK |
| GET /api/v1/order/{another reader's loan}/ | 401 / 401 OK | 404 / 404 OK | 200 / 200 OK |
| GET /api/v1/user/ | 401 / 401 OK | 403 / 403 OK | 200 / 200 OK |
| GET /api/v1/book/ | 401 / 401 OK | 200 / 200 OK | 200 / 200 OK |
| POST /api/v1/book/ (empty body) | 401 / 401 OK | 403 / 403 OK | 400 / 400 OK |
| GET /api/v1/version/ | 200 / 200 OK | 200 / 200 OK | 200 / 200 OK |
