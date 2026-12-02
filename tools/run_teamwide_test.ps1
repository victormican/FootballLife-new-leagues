# Install the 17,060 caps set and boot the team-row-16,384 test.
param([switch]$Restore)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$game = 'D:\SP Football Life 2027 - pruebas'
$sider = Join-Path $game 'SiderAddons'
$modules = Join-Path $sider 'modules'
$ini = Join-Path $sider 'sider.ini'
$backup = Join-Path $sider 'sider.ini.before-teamwide'
$capsBackup = Join-Path $modules 'fl26caps.lua.before-teamwide'
if ($Restore) {
    if (Test-Path $backup) { Copy-Item $backup $ini -Force; Write-Output 'restored sider.ini' }
    if (Test-Path $capsBackup) { Copy-Item $capsBackup (Join-Path $modules 'fl26caps.lua') -Force; Write-Output 'restored fl26caps.lua' }
    exit 0
}
$set = Get-ChildItem (Join-Path $root 'sider') -Filter '*teams17060*.lua' |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $set) { throw 'no teams17060 teamwide15 set in sider/' }
if (-not (Test-Path $capsBackup)) { Copy-Item (Join-Path $modules 'fl26caps.lua') $capsBackup -Force }
if (-not (Test-Path $backup)) { Copy-Item $ini $backup -Force }
Copy-Item $set.FullName (Join-Path $modules 'fl26caps.lua') -Force
Copy-Item (Join-Path $sider 'sider.teamwide.ini') $ini -Force
Write-Output ('caps set: ' + $set.Name)
Get-Process FL_2027, sider -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Start-Process -FilePath (Join-Path $game 'FL 2027 start.exe') -WorkingDirectory $game | Out-Null
$env:FL26_GAME = $game
Start-Sleep -Seconds 15
& (Join-Path $root 'tools\game_ui.py') shot --name teamwide-boot-1
& (Join-Path $root 'tools\game_ui_admin.ps1') focus --part 'SP Football Life 2027'
Start-Sleep -Milliseconds 500
& (Join-Path $root 'tools\game_ui_admin.ps1') key --keys tab
& (Join-Path $root 'tools\game_ui_admin.ps1') key --keys tab
& (Join-Path $root 'tools\game_ui_admin.ps1') key --keys enter
Start-Sleep -Seconds 60
& (Join-Path $root 'tools\game_ui.py') shot --name teamwide-boot-2
$p = Get-Process FL_2027 -ErrorAction SilentlyContinue | Select-Object -First 1
Write-Output ('alive=' + [bool]$p + ' pid=' + $(if ($p) { $p.Id } else { 0 }))
Get-Content (Join-Path $sider 'sider.log') -Tail 8 -ErrorAction SilentlyContinue
