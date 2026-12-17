# Arma el .zip para un release de GitHub: lo mismo que usa Instalar.bat, ya compilado.
# Uso: powershell -File herramientas\empaquetar.ps1 [-Version 1.0.0]
# Sale en build\projectK-<version>.zip. Quien lo baje solo descomprime y abre Instalar.bat.
param([string]$Version = (Get-Date -Format 'yyyy.MM.dd'))
$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot -Parent
$rel  = Join-Path $raiz 'build\Release'
foreach ($f in 'aimp_projectK.dll', 'projectK Fondo.exe') {
    if (-not (Test-Path (Join-Path $rel $f))) { throw "Falta compilar: no existe build\Release\$f (corre compilar.bat)" }
}

$nombre  = "projectK-$Version"
$trabajo = Join-Path $raiz "build\paquete\$nombre"
Remove-Item (Join-Path $raiz 'build\paquete') -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force (Join-Path $trabajo 'build\Release') | Out-Null

foreach ($f in 'aimp_projectK.dll', 'aimp_projectK.pdb', 'projectK Fondo.exe') {
    $o = Join-Path $rel $f
    if (Test-Path $o) { Copy-Item $o (Join-Path $trabajo 'build\Release') }
}
foreach ($f in 'Instalar.bat', 'instalar.ps1', 'aimp_projectK.cfg', 'projectK Fondo.cfg', 'README.md', 'README.en.md', 'LICENSE') {
    Copy-Item (Join-Path $raiz $f) $trabajo
}
Copy-Item (Join-Path $raiz 'presets_projectK') (Join-Path $trabajo 'presets_projectK') -Recurse
# Las carpetas de validación son de trabajo, no van en el paquete.
Get-ChildItem $trabajo -Recurse -Directory -Filter 'validacion_*' | Remove-Item -Recurse -Force

$zip = Join-Path $raiz "build\$nombre.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Compress-Archive -Path $trabajo -DestinationPath $zip
Write-Host ("Listo: {0} ({1:N1} MB)" -f $zip, ((Get-Item $zip).Length / 1MB))
