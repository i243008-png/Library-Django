# Performance test runner for Library-Django.
# Runs 1 VU x2, then 5 VUs x2. Each run starts from the documented baseline.
#
# Run from the repository root:
# powershell -NoProfile -ExecutionPolicy Bypass -File ".\tests\team\perf\run_perf.ps1"
#
# Smoke test only:
# powershell -NoProfile -ExecutionPolicy Bypass -File ".\tests\team\perf\run_perf.ps1" -Smoke

param(
    [switch]$Smoke,
    [int[]]$VuList = @(1, 5),
    [int]$Runs = 2,
    [int]$CooldownSeconds = 60,
    [int]$TimeoutSeconds = 900
)

$repoRoot = git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0 -or -not $repoRoot) {
    throw "Could not locate the Git repository. Run this script from inside the project."
}
Set-Location $repoRoot

# docker-compose.yml defaults DJANGO_SEED to false.
# Set this in the PowerShell process BEFORE every Compose invocation.
$env:DJANGO_SEED = "true"
Write-Host "DJANGO_SEED is set to true for baseline creation."

$compose = @("compose", "-f", "docker-compose.yml")
$k6 = "C:\Program Files\k6\k6.exe"
if (-not (Test-Path $k6)) {
    $k6 = "k6"
}

$out = "tests/team/perf/results"
$idsFile = "tests/team/perf/ids_current.json"
New-Item -ItemType Directory -Force -Path $out | Out-Null

function Reset-Stack {
    Write-Host "Reset 1/4: docker compose down -v"
    docker @compose down -v
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose down -v failed."
    }

    Write-Host "Reset 2/4: docker compose up -d (DJANGO_SEED=true)"
    docker @compose up -d
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose up failed."
    }

    Write-Host "Reset 3/4: waiting for the application (up to $TimeoutSeconds seconds)"
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $ready = $false

    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest `
                -Uri "http://localhost:8000/api/v1/version/" `
                -UseBasicParsing `
                -TimeoutSec 5

            if ($response.StatusCode -eq 200) {
                $ready = $true
                break
            }
        }
        catch {
            # App may still be starting. Retry until timeout.
        }
        Start-Sleep -Seconds 5
    }

    if (-not $ready) {
        docker @compose logs --no-color web
        throw "The application did not become ready. See web logs above."
    }

    # Verify Compose passed the override into the actual web container.
    $seedSetting = docker @compose exec -T web printenv DJANGO_SEED
    if ($LASTEXITCODE -ne 0 -or ($seedSetting -join "").Trim() -ne "true") {
        throw "DJANGO_SEED is not true inside the web container. Stop before testing."
    }
    Write-Host "Confirmed: DJANGO_SEED=true inside the web container."

    Write-Host "Reset 4/4: checking documented baseline data"
    Get-Content "tests/team/baseline/check_seed.py" -Raw |
        docker @compose exec -T web python manage.py shell

    if ($LASTEXITCODE -ne 0) {
        throw "Baseline data check failed. Performance test will not start."
    }

    Write-Host "BASELINE CLEAN. Ready for performance seeding."
}

function Add-PerfSeed {
    Write-Host "Adding synthetic performance data..."
    $seedOutput = Get-Content "tests/team/perf/perf_seed.py" -Raw |
        docker @compose exec -T web python manage.py shell

    if ($LASTEXITCODE -ne 0) {
        throw "Performance seed failed: $seedOutput"
    }

    $jsonLine = ($seedOutput | Select-String "^PERF_JSON ").Line
    if (-not $jsonLine) {
        throw "Performance seed did not print PERF_JSON. Output: $seedOutput"
    }

    $jsonLine.Substring("PERF_JSON ".Length) |
        Out-File -Encoding ascii $idsFile

    Write-Host "Performance seed completed and IDs saved."
}

if ($Smoke) {
    # Smoke mode intentionally does not reset volumes or baseline data.
    Add-PerfSeed
    & $k6 run -e "VUS=1" -e "SMOKE=1" "tests/team/perf/lend.js"
    if ($LASTEXITCODE -ne 0) {
        throw "k6 smoke test failed."
    }
    Write-Host "Smoke check finished. This is not a measured performance result."
    exit
}

# Capture environment evidence once.
& $k6 version | Out-File "$out/k6_version.txt"
if ($LASTEXITCODE -ne 0) {
    throw "Could not run k6. Check that k6 is installed and on PATH."
}

docker @compose images | Out-File "$out/environment_images.txt"
git rev-parse HEAD | Out-File "$out/environment_commit.txt"

foreach ($vus in $VuList) {
    foreach ($run in 1..$Runs) {
        Write-Host ""
        Write-Host "===== $vus VU, run $run ====="

        Reset-Stack
        Add-PerfSeed

        Copy-Item $idsFile "$out/ids_${vus}vu_run$run.json"

        docker top library-django-web-1 |
            Out-File "$out/processes_${vus}vu_run$run.txt"

        Write-Host "Cooling down for $CooldownSeconds seconds..."
        Start-Sleep -Seconds $CooldownSeconds

        Write-Host "Starting k6: $vus VUs, run $run"
        & $k6 run -e "VUS=$vus" `
            --out "json=$out/raw_${vus}vu_run$run.json" `
            --summary-export "$out/summary_${vus}vu_run$run.json" `
            "tests/team/perf/lend.js" *> "$out/console_${vus}vu_run$run.txt"

        $k6ExitCode = $LASTEXITCODE
        Write-Host "k6 exit code: $k6ExitCode"
        if ($k6ExitCode -ne 0) {
            Write-Warning "This k6 run did not pass cleanly. Check $out\console_${vus}vu_run$run.txt"
        }
    }
}

$rawFiles = Get-ChildItem $out -Filter "raw_*.json" |
    ForEach-Object { $_.FullName }

if (-not $rawFiles) {
    throw "No raw k6 result files were generated."
}

python "tests/team/perf/summarise.py" @rawFiles |
    Tee-Object "$out/results_table.txt"

if ($LASTEXITCODE -ne 0) {
    throw "Could not summarize k6 results."
}

Write-Host ""
Write-Host "All requested performance runs have finished."
