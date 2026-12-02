# AI-use record - Umm-e-Sulaim Rana (24i-3062)
Rule: tool, purpose, output, what I checked or changed. Keep the prompts (paste or save the chat link).
**Status column: only write "Checked" after you really did the check. Do not edit evidence.**

| # | Tool | Purpose | Output received | What I checked / changed | Status |
|---|---|---|---|---|---|
| 1 | Claude | Read the Django Library Orders code and derive requirements, 4 business rules, roles | Test basis in test_plan.md section 2 | Compare every rule with order/services.py, models.py yourself; note what you changed | TO VERIFY |
| 2 | Claude | Write OpenAPI spec | tests/team/api/openapi.yaml | Open http://localhost:8000/api/docs/ and compare each path/status/field with the real app | TO VERIFY |
| 3 | Claude | Write the generator | generator/generate_cases.py | Run it, read cases.md, explain one field by hand | TO VERIFY |
| 4 | Claude | Write API tests | test_*.py | Run them, read each assertion, fix wrong expectations | TO VERIFY |
| 5 | Claude | Write test plan, estimates, templates, use cases, Playwright tests | docs/*, usecases/* | Change numbers to your real ones; run by hand once | TO VERIFY |

## Example of an output I changed or rejected (the viva asks for one)
(Write one real example here after you run the tests - e.g. "the test expected X, the app really returns Y, so I changed the assertion".)

## Codex-assisted final review

| Tool | Purpose | Output | Verification and changes | Status |
|---|---|---|---|---|
| OpenAI Codex | Verify local work and the team PR | Identified commit ab953a5 and PR #18 | Codex compared local Git history, the remote branch, and the snapshot. Umm-e-Sulaim used GitHub to open the PR and PowerShell to commit the documentation updates. | Verified in Git |
| OpenAI Codex | Align use cases, plan, and traceability | Updated the UC-05/UC-06 specification, test plan, and traceability table | Codex compared the IDs and rules against the team test basis. The documentation now identifies the reservation flow as supplementary and records partial coverage where relevant. Umm-e-Sulaim ran the document diffs before committing. | Verified against the saved team test basis |
| OpenAI Codex | Verify browser tests and summarize saved API evidence | Ran UC-05/UC-06 in Chromium and inspected the saved reports | Codex observed 15 passes and one pytest warning on the current local data. The baseline check had failed three checks before that run. API totals are from the saved report. | Browser run completed; saved API report inspected |

Correction made during this review: the earlier use-case draft grouped duplicate reservations and duplicate loans under BR5. The shared test basis defines BR5 as duplicate open loans for the same book. The revised use-case document treats duplicate reservations and repeat issuance as separate checks.

Prompt record: retain the referenced Django Library Assignment chat and this Codex chat. The earlier Claude rows above are pending personal verification. This section records the work carried out or observed during the Codex review.
