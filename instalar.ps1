# Instala "projectK" en AIMP. Usa los presets del plugin aimp_projectM si ya está instalado.
$ErrorActionPreference = 'Stop'
$raiz    = $PSScriptRoot
$dll     = Join-Path $raiz 'build\Release\aimp_projectK.dll'
$destino = 'C:\Program Files\AIMP\Plugins\aimp_projectK'

if (-not (Test-Path $dll)) { Write-Host "Falta compilar: no existe $dll"; exit 1 }

$aimp = Get-Process AIMP -ErrorAction SilentlyContinue
if ($aimp) {
    Write-Host 'Cerrando AIMP...'
    $aimp | ForEach-Object { $_.CloseMainWindow() | Out-Null }
    Start-Sleep -Seconds 3
    Get-Process AIMP -ErrorAction SilentlyContinue | Stop-Process -Force
}

New-Item -ItemType Directory -Force $destino | Out-Null
Copy-Item $dll $destino -Force
Copy-Item ($dll -replace '\.dll$', '.pdb') $destino -Force -ErrorAction SilentlyContinue   # para que la bitácora diga dónde falló
Copy-Item (Join-Path $raiz 'aimp_projectK.cfg') $destino -Force
Copy-Item (Join-Path $raiz 'README.md') $destino -Force
# Presets propios (por género): se reemplaza la carpeta completa para no dejar presets viejos.
$propios = Join-Path $raiz 'presets_projectK'
if (Test-Path $propios) {
    Remove-Item "$destino\presets_projectK" -Recurse -Force -ErrorAction SilentlyContinue
    Copy-Item $propios "$destino\presets_projectK" -Recurse -Force
}
Write-Host "Instalado en $destino"

if (-not (Test-Path 'C:\Program Files\AIMP\Plugins\aimp_projectM\presets') -and -not (Test-Path "$destino\presets")) {
    Write-Host 'OJO: no hay presets. Copia archivos .milk en' "$destino\presets"
}
if ($aimp) { Start-Process 'C:\Program Files\AIMP\AIMP.exe' }
