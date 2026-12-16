# Instala "projectK" en AIMP. Usa los presets del plugin aimp_projectM si ya está instalado.
$ErrorActionPreference = 'Stop'
$raiz    = $PSScriptRoot
$dll     = Join-Path $raiz 'build\Release\aimp_projectK.dll'
$destino = 'C:\Program Files\AIMP\Plugins\aimp_projectK'
$fondo   = Join-Path $raiz 'build\Release\projectK Fondo.exe'

if (-not (Test-Path $dll)) { Write-Host "Falta compilar: no existe $dll"; exit 1 }

$aimp = Get-Process AIMP -ErrorAction SilentlyContinue
if ($aimp) {
    Write-Host 'Cerrando AIMP...'
    $aimp | ForEach-Object { $_.CloseMainWindow() | Out-Null }
    Start-Sleep -Seconds 3
    Get-Process AIMP -ErrorAction SilentlyContinue | Stop-Process -Force
}

# projectK Fondo (fondo de pantalla vivo): se cierra antes de reemplazar el .exe.
$fondoInstalado = Join-Path $destino 'projectK Fondo.exe'
if (Get-Process 'projectK Fondo' -ErrorAction SilentlyContinue) {
    Write-Host 'Cerrando projectK Fondo...'
    if (Test-Path $fondoInstalado) { & $fondoInstalado --salir; Start-Sleep -Seconds 2 }
    Get-Process 'projectK Fondo' -ErrorAction SilentlyContinue | Stop-Process -Force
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
if (Test-Path $fondo) {
    Copy-Item $fondo $destino -Force
    Copy-Item (Join-Path $raiz 'projectK Fondo.cfg') $destino -Force
    # Arranca con Windows, salvo que la persona lo haya apagado desde su menú.
    $marca = Join-Path $env:APPDATA 'projectK\fondo_sin_arranque'
    if (-not (Test-Path $marca)) {
        Set-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'projectK Fondo' -Value "`"$fondoInstalado`""
        # Se abre a través de explorer para que NO corra como administrador.
        Start-Process explorer.exe "`"$fondoInstalado`""
    }
}
Write-Host "Instalado en $destino"

if (-not (Test-Path 'C:\Program Files\AIMP\Plugins\aimp_projectM\presets') -and -not (Test-Path "$destino\presets")) {
    Write-Host 'OJO: no hay presets. Copia archivos .milk en' "$destino\presets"
}
# A través de explorer, para que AIMP no quede corriendo como administrador.
if ($aimp) { Start-Process explorer.exe '"C:\Program Files\AIMP\AIMP.exe"' }
