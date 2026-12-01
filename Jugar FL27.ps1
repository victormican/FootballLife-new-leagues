
$ErrorActionPreference = 'SilentlyContinue'
$game = Split-Path -Parent $MyInvocation.MyCommand.Path
$max = 4
$settle = 60
for ($i = 1; $i -le $max; $i++) {
    Get-Process FL_2027, sider | Stop-Process -Force
    Start-Sleep -Seconds 3
    Write-Host ("Intento " + $i + " de " + $max + " ...")
    Start-Process -FilePath (Join-Path $game 'FL 2027 start.exe') -WorkingDirectory $game | Out-Null
    $seen = $false
    for ($t = 0; $t -lt 40; $t++) {
        Start-Sleep -Seconds 2
        $p = Get-Process FL_2027 | Where-Object { $_.MainWindowTitle } | Select-Object -First 1
        if ($p) { $seen = $true; break }
    }
    if (-not $seen) { Write-Host "El juego se cerro antes de la ventana; reintentando."; continue }
    Write-Host ("Ventana a los " + (($t + 1) * 2) + "s; comprobando que se mantiene " + $settle + "s ...")
    Start-Sleep -Seconds $settle
    $p = Get-Process FL_2027 | Where-Object { $_.MainWindowTitle } | Select-Object -First 1
    if ($p) { Write-Host ("Arrancado en el intento " + $i + "."); exit 0 }
    Write-Host "Se cerro despues de la ventana; reintentando."
}
Write-Host "No arranco tras $max intentos."
Read-Host "Pulsa Enter para cerrar"
exit 1
