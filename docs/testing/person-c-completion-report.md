Person C Testing Completion Report

Project: Library Django
Contributor: Maha Sharif
Report date: 29 November 2026
Scope: Person C testing responsibilities

1. Work completed

Area

Work and current status

Baseline and setup

Baseline documentation and environment/setup work completed. The contribution was prepared for review; PR review/merge status should be confirmed.

Use-case specification

Two assigned use cases prepared. Integration of all six team use cases and final review remained outstanding in the latest progress check.

Playwright automation

18 automated tests for UC-01 and UC-02 passed. Review of another team member's scripts and final PR integration remained outstanding.

Usability and accessibility

Usability/accessibility checks and findings prepared. Final task-banner and focus-ring screenshots were still outstanding in the latest progress check.

Security

Access matrix containing 51 checks prepared; pip-audit reported zero vulnerabilities; ZAP passive scan and security-control findings documented. Manual verification of SEC-05 and final issue/PR references remained outstanding.

Performance

Four k6 workload runs completed successfully: two runs with one virtual user and two runs with five virtual users. All four met the predefined response-time and failure-rate limits.

Recovery

Controlled audit-store failure/recovery test passed. The failed transaction rolled back, retry created one loan, and repeating the request did not create a duplicate.

2. Performance test results

Operation: Lending a book to a reader (POST /order/lend/)

Acceptance criteria:

95th-percentile response time: no more than 500 ms.

Unexpected failure rate: below 1%.

Workload | Run | Requests | p95 | Throughput | Failure rate | Result
1 virtual user | 1 | 98 | 146.6 ms | 1.63 req/s | 0.00% | PASS
1 virtual user | 2 | 98 | 141.5 ms | 1.63 req/s | 0.00% | PASS
5 virtual users | 1 | 483 | 155.5 ms | 8.05 req/s | 0.00% | PASS
5 virtual users | 2 | 480 | 134.5 ms | 8.00 req/s | 0.00% | PASS

All four runs passed both acceptance criteria. The highest observed p95 was 155.5 ms.

3. Recovery test

A controlled failure was injected into audit-record creation during a lending transaction.

The test verified that:

The injected failure produced the expected server error.

The loan transaction rolled back.

Book availability and audit-record counts remained unchanged after the failed transaction.

Retrying after restoring the audit operation created exactly one loan.

Repeating the request did not create a duplicate loan.

Result: PASS. The Django test completed successfully. Evidence is retained in tests/team/perf/results/recovery_test.txt, with the test source in tests/team/perf/test_recovery.py.

4. Test environment and limitations

The performance workload used the tested application image and a controlled dataset. Each virtual user used a separate book and its own pool of readers. The load generator and application ran on the same Windows host, so they competed for host resources. The tests covered lending, not book returns. Results should therefore be interpreted within this test environment and workload rather than as a production-capacity guarantee.

5. Outstanding work and submission checks

The latest progress review identified the following items to verify before final submission:

Confirm the baseline and other contribution pull requests have been reviewed and merged as required.

Merge the six team use cases and complete the final use-case review.

Review the remaining team Playwright scripts.

Add the outstanding usability screenshots.

Complete the SEC-05 manual check and ensure security findings have their issue references.

Include the performance source files, findings, raw results, summaries, and recovery evidence in the final submission package.

Confirm the final report and package are committed and included in the submission.

6. Overall conclusion

The performance and controlled recovery activities passed their predefined checks. The other testing areas have documented work, but the outstanding review, integration, and evidence items above must be checked before describing the complete Person C allocation as fully finished.

Performance and recovery outcome: PASS.
Overall Person C submission: Partially complete pending the outstanding checks listed above.