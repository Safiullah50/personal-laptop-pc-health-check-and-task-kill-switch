# Start PC Health Check from this project folder using the local venv.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Missing .venv. Create it first, then install requirements." -ForegroundColor Red
    exit 1
}

# Free port 8501 if an old Streamlit is still holding it.
try {
    $conns = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
        $procId = $c.OwningProcess
        if ($procId) {
            Write-Host "Stopping old process on port 8501 (PID $procId)..."
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
        }
    }
} catch {
    # Port cleanup is best-effort.
}

# Drop stale bytecode so imports always match the files on disk.
Get-ChildItem -Path $PSScriptRoot -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

$url = "http://127.0.0.1:8501"

# Open the browser once Streamlit is listening (config uses headless=true).
$browserJob = Start-Job -ScriptBlock {
    param($TargetUrl)
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 1
        try {
            $response = Invoke-WebRequest -Uri $TargetUrl -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                Start-Process $TargetUrl
                return
            }
        } catch {
            # Server not ready yet.
        }
    }
} -ArgumentList $url

Write-Host ""
Write-Host "Starting dashboard at $url" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to quit." -ForegroundColor Yellow
Write-Host ""

try {
    & $venvPython -m streamlit run app.py --server.address 127.0.0.1
} finally {
    if ($browserJob) {
        Stop-Job $browserJob -ErrorAction SilentlyContinue
        Remove-Job $browserJob -Force -ErrorAction SilentlyContinue
    }
}
