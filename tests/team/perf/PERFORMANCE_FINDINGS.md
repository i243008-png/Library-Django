C:\SEM 5\SQE\Project\Library-Django>powercfg /getactivescheme
Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)
C:\SEM 5\SQE\Project\Library-Django>findstr /N /I "sleep READERS_PER_USER USERS" tests\team\perf\lend.js tests\team\perf\perf_seed.py
tests\team\perf\lend.js:3:import { check, sleep } from 'k6';
tests\team\perf\lend.js:394:    sleep(THINK_TIME_SECONDS);
tests\team\perf\perf_seed.py:20:USERS = 5
tests\team\perf\perf_seed.py:21:READERS_PER_USER = 150
tests\team\perf\perf_seed.py:36:    for u in range(1, USERS + 1):
tests\team\perf\perf_seed.py:49:        for i in range(1, READERS_PER_USER + 1):

C:\SEM 5\SQE\Project\Library-Django>dir /S /B *completion* *final* *report*
C:\SEM 5\SQE\Project\Library-Django\.github\ISSUE_TEMPLATE\bug_report.md
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\cli\autocompletion.py
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\cli\__pycache__\autocompletion.cpython-313.pyc
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\commands\completion.py
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\models\installation_report.py
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\models\__pycache__\installation_report.cpython-313.pyc
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\resolution\resolvelib\reporter.py
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_internal\resolution\resolvelib\__pycache__\reporter.cpython-313.pyc
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_vendor\resolvelib\reporters.py
C:\SEM 5\SQE\Project\Library-Django\.venv\Lib\site-packages\pip\_vendor\resolvelib\__pycache__\reporters.cpython-313.pyc
C:\SEM 5\SQE\Project\Library-Django\docs\testing\test-summary-report-v2.0.md
C:\SEM 5\SQE\Project\Library-Django\specs\005-tech-debt-fixes\contracts\jira-reporting.md
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\playwright-report
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\@playwright\test\reporter.d.ts
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\@playwright\test\reporter.js
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\@playwright\test\reporter.mjs
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\@types\node\test\reporters.d.ts
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\playwright\lib\cli\reportActions.js
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\playwright\types\testReporter.d.ts
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\playwright-core\lib\vite\htmlReport
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\playwright-core\lib\vite\htmlReport\report.css
C:\SEM 5\SQE\Project\Library-Django\tests\team\e2e\node_modules\playwright-core\lib\vite\htmlReport\report.js

C:\SEM 5\SQE\Project\Library-Django>git status --short
?? library_backup_before_perf.sql
?? perf_info.txt
?? perf_info2.txt
?? perf_info3.txt
?? perf_info4.txt
?? tests/team/e2e/
?? tests/team/perf/ids_current.json
?? tests/team/perf/lend.js
?? tests/team/perf/perf_seed.py
?? tests/team/perf/results/
?? tests/team/perf/run_perf.ps1
?? tests/team/perf/summarise.py
?? tests/team/perf/test_recovery.py

C:\SEM 5\SQE\Project\Library-Django>