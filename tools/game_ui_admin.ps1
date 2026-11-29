param([Parameter(ValueFromRemainingArguments = $true)][string[]]$UiArgs)

$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $env:TEMP 'game_ui.log'
$err = Join-Path $env:TEMP 'game_ui.err.log'
$exitFile = Join-Path $env:TEMP 'game_ui.exit'
$wrapper = Join-Path $env:TEMP 'game_ui_admin_cmd.cmd'
$python = Join-Path $root '.venv\Scripts\python.exe'
$quoted = ($UiArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '

$lines = @(
    '@echo off'
    'set PYTHONIOENCODING=utf-8'
    'cd /d "' + $root + '"'
    '"' + $python + '" tools/game_ui.py ' + $quoted + ' > "' + $log + '" 2>&1'
    'echo %ERRORLEVEL% > "' + $exitFile + '"'
)
Set-Content -LiteralPath $wrapper -Value $lines -Encoding ASCII
if (Test-Path -LiteralPath $exitFile) { Remove-Item -LiteralPath $exitFile -Force }
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
if (Test-Path -LiteralPath $err) { Remove-Item -LiteralPath $err -Force }

$p = Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', ('"' + $wrapper + '"') -Verb RunAs -Wait -PassThru
if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log }
if (Test-Path -LiteralPath $exitFile) { $code = (Get-Content -LiteralPath $exitFile).Trim() } else { $code = $p.ExitCode }
exit $code
