# vnquant daily run (prompt v2, Buoc 4). ASCII only (Windows PowerShell 5.1).
# Every trading day after the data are available: daily, qa, score, publish, commit, push.
# Friday evening: also rank-weekly. Last Friday of the month: also form-baskets (before score).
# A failed step does not stop the steps that can still run; failures go to site/data/run_status.json,
# which the page shows in its status line ("Du lieu ngay X chua cap nhat vi ...").
param([switch]$NoPush)
$ErrorActionPreference = "Continue"
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo
$Py = Join-Path $Repo ".venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$Log = Join-Path $Repo ("data\logs\run_" + (Get-Date -Format "yyyyMMdd") + ".txt")
$Failed = @()

function Invoke-Step([string]$Name, [string[]]$VnqArgs) {
    $t = Get-Date -Format "HH:mm:ss"
    Add-Content -Path $Log -Value "=== $t $Name"
    & $Py -m vnq @VnqArgs *>> $Log
    if ($LASTEXITCODE -ne 0) {
        Add-Content -Path $Log -Value "!!! $Name failed (exit $LASTEXITCODE)"
        $script:Failed += $Name
        return $false
    }
    return $true
}

$okDaily = Invoke-Step "daily" @("daily")
if ($okDaily) { Invoke-Step "normalize" @("normalize") | Out-Null; Invoke-Step "db" @("db") | Out-Null }
Invoke-Step "qa" @("qa") | Out-Null

$today = Get-Date
$isFriday = $today.DayOfWeek -eq "Friday"
$lastFriday = $isFriday -and ($today.AddDays(7).Month -ne $today.Month)
if ($okDaily) {
    if ($isFriday -or $lastFriday) {
        # month features and estimates use the data just taken; quarter and year are refreshed monthly
        Invoke-Step "features" @("features", "--freq", "month") | Out-Null
        Invoke-Step "model prep" @("model", "prep") | Out-Null
        # v3: ICC, block B and the Kalman update for struct-1.0, before baskets and the weekly ranking are frozen
        Invoke-Step "model v3-live" @("model", "v3-live") | Out-Null
    }
    if ($lastFriday) {
        Invoke-Step "model fm" @("model", "fm") | Out-Null   # monthly: payoffs of the periods that ended this month
        Invoke-Step "form-baskets" @("form-baskets") | Out-Null
    }
    if ($isFriday) { Invoke-Step "rank-weekly" @("rank-weekly") | Out-Null }
}
Invoke-Step "score" @("score") | Out-Null
Invoke-Step "publish" @("publish") | Out-Null

$status = @{ date = (Get-Date -Format "yyyy-MM-dd"); at = (Get-Date -Format "s"); failed = $Failed }
$json = $status | ConvertTo-Json -Compress
[IO.File]::WriteAllText((Join-Path $Repo "site\data\run_status.json"), $json, (New-Object Text.UTF8Encoding $false))

git add -- ledger site/data 2>> $Log
git commit -m ("data: daily run " + (Get-Date -Format "yyyy-MM-dd")) -- ledger site/data *>> $Log
if (-not $NoPush) { git push *>> $Log }
if ($Failed.Count -gt 0) { exit 1 }
