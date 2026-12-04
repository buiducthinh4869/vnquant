# vnquant daily cycle for Windows Task Scheduler (Mon-Fri, after the measured data update time).
# Runs "python -m vnq cycle", then commits and pushes site/data and results/frozen if they changed.
# ASCII only (Windows PowerShell 5.1). Log: data\logs\cycle_YYYYMMDD.log
param([string]$Force = "")

$ErrorActionPreference = "Continue"
$root = "D:\vnquant"
Set-Location $root
$day = Get-Date -Format "yyyyMMdd"
$log = Join-Path $root "data\logs\cycle_$day.log"
New-Item -ItemType Directory -Force (Join-Path $root "data\logs") | Out-Null

$args2 = "-m vnq cycle"
if ($Force -ne "") { $args2 = "$args2 --force $Force" }
cmd /c ".venv\Scripts\python.exe $args2 >> `"$log`" 2>&1"
$code = $LASTEXITCODE
if ($code -ne 0) {
    Add-Content -Path $log -Value "cycle failed with exit code $code" -Encoding ascii
    exit $code
}

# commit only derived outputs; data/, *.parquet, *.duckdb and .env are gitignored
cmd /c "git add site/data results/frozen results/experiments.jsonl >> `"$log`" 2>&1"
cmd /c "git diff --cached --quiet"
if ($LASTEXITCODE -eq 0) {
    Add-Content -Path $log -Value "nothing to commit" -Encoding ascii
    exit 0
}
cmd /c "git commit -m `"data: forecasts $day`" >> `"$log`" 2>&1"
$remote = (cmd /c "git remote")
if ($remote -match "origin") {
    cmd /c "git push origin main >> `"$log`" 2>&1"
}
exit 0
