# Create a Desktop shortcut for PC Health Check.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$batPath = Join-Path $PSScriptRoot "start-dashboard.bat"
if (-not (Test-Path $batPath)) {
    Write-Host "Missing start-dashboard.bat next to this script." -ForegroundColor Red
    exit 1
}

$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "PC Health Check.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $batPath
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.WindowStyle = 1
$shortcut.Description = "Launch local PC Health Check dashboard (http://127.0.0.1:8501)"
$shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
$shortcut.Save()

Write-Host "Desktop shortcut created:" -ForegroundColor Green
Write-Host "  $shortcutPath"
Write-Host "Double-click it to start the dashboard."
