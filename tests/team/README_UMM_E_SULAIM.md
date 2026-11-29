# Umm-e-Sulaim's part - quick map
- api/openapi.yaml - team OpenAPI spec (borrow, return, issue, books)
- api/generator/generate_cases.py - EP + 3-point BVA generator; demo_spec_change.py - changed-constraint demo
- api/test_*.py - API + integration tests (pytest + requests); api_coverage.py - coverage report
- usecases/ - my 2 use cases (uc-ummesulaim.md) + Playwright tests
- docs/ - test plan, estimates, traceability, defect process, RCA/Pareto/GQM tools, weekly report, AI-use record

## Install and run

Open PowerShell in the repository root with Docker Desktop running. The commands use the repository's virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tests/team/api/requirements-team.txt -r tests/team/usecases/requirements-uc.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

For a clean run on a disposable local test database, run the baseline reset. It deletes the library stack's local database and backup volumes. Wait for `BASELINE CLEAN`.

```powershell
powershell -ExecutionPolicy Bypass -File tests/team/baseline/reset.ps1
```

Generate the data, run the API tests, calculate coverage from the resulting call log, and run the changed-constraint demo. To preserve the checked-in evidence, use a disposable working copy. The API suite can report failures for known defects. Keep the report and review those failures before interpreting coverage.

```powershell
Set-Location tests/team/api
..\..\..\.venv\Scripts\python.exe generator/generate_cases.py
..\..\..\.venv\Scripts\python.exe -m pytest --html=results/report.html --self-contained-html
..\..\..\.venv\Scripts\python.exe api_coverage.py
..\..\..\.venv\Scripts\python.exe generator/demo_spec_change.py
Set-Location ../../..
```

Run the browser use cases from the repository root. For an independent clean-baseline run, reset the disposable local database again before this command.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/team/usecases/test_uc05_uc06.py -q
```

The exact direct API test dependency versions from the current local environment are in `api/requirements-team.txt`. The historical HTML report has limited package metadata.
