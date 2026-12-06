param([Parameter(Mandatory=$true)][string]$Steps,[string]$Shot,[string]$Part='football')
$root = Split-Path -Parent $PSScriptRoot
$admin = Join-Path $root 'tools\game_ui_admin.ps1'
$all = $Steps
if ($Shot) { $all = $all + ',shot:' + $Shot }
& powershell -NoProfile -ExecutionPolicy Bypass -File $admin nav --steps $all --part $Part
exit $LASTEXITCODE
