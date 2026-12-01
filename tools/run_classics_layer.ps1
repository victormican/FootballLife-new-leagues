# Mount the Classics layer as a livecpk root in front of the world, and boot the game.
param(
    [string]$Layer = '',
    [switch]$Restore
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$game = 'D:\SP Football Life 2027 - pruebas'
$sider = Join-Path $game 'SiderAddons'
$ini = Join-Path $sider 'sider.ini'
$backup = Join-Path $sider 'sider.ini.before-classics'
$capsBackup = Join-Path (Join-Path $sider 'modules') 'fl26caps.lua.before-classics'
$capsSet = Join-Path $sider 'modules\fl26caps.lua'
$line = 'cpk.root = ".\livecpk\_FL26Classics"'
$dest = Join-Path $sider 'livecpk\_FL26Classics'

if ($Restore) {
    if (Test-Path $backup) { Copy-Item $backup $ini -Force; Write-Output 'restored sider.ini' }
    if (Test-Path $capsBackup) { Copy-Item $capsBackup $capsSet -Force; Write-Output 'restored fl26caps.lua' }
    if (Test-Path $dest) { Remove-Item $dest -Recurse -Force; Write-Output 'removed the classics root' }
    exit 0
}

if (-not $Layer) { $Layer = Join-Path $root 'out\classics-layer\_FL26Classics' }
if (-not (Test-Path (Join-Path $Layer 'common\etc\pesdb\Team.bin'))) { throw "no layer at $Layer" }
if (-not (Test-Path $backup)) { Copy-Item $ini $backup -Force }

New-Item -ItemType Directory -Force -Path (Join-Path $dest 'common\etc\pesdb') | Out-Null
Copy-Item (Join-Path $Layer 'common\etc\pesdb\*.bin') (Join-Path $dest 'common\etc\pesdb') -Force

$text = Get-Content $ini -Raw
if ($text -notmatch [regex]::Escape('_FL26Classics')) {
    $nl = [Environment]::NewLine
    $text = $text -replace [regex]::Escape('cpk.root = ".\livecpk\_FL26SouthAmerica"'), ($line + $nl + 'cpk.root = ".\livecpk\_FL26SouthAmerica"')
    Set-Content $ini $text -NoNewline
    Write-Output 'sider.ini: classics root in front of the world'
} else { Write-Output 'sider.ini: classics root already there' }

$set = Get-ChildItem (Join-Path $root 'sider') -Filter '*teams17300*.lua' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($set) {
    if (-not (Test-Path $capsBackup)) { Copy-Item $capsSet $capsBackup -Force }
    Copy-Item $set.FullName $capsSet -Force
    Write-Output ('caps set: ' + $set.Name)
}

Get-Process FL_2027, sider -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Start-Process -FilePath (Join-Path $game 'FL 2027 start.exe') -WorkingDirectory $game | Out-Null
Write-Output 'booted'
