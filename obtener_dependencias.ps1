# Descarga las dependencias de projectK en deps\ (no se incluyen en el repositorio).
#   - projectM 4.1.8 (LGPL 2.1) + submódulo projectm-eval, con el parche de projectK aplicado.
#   - GLEW 2.2.0 (BSD/MIT).
#   - AIMP SDK: se descarga a mano (ver mensaje al final).
$ErrorActionPreference = 'Stop'
$raiz = $PSScriptRoot
$deps = Join-Path $raiz 'deps'
New-Item -ItemType Directory -Force $deps | Out-Null

$pm = Join-Path $deps 'projectm'
if (-not (Test-Path $pm)) {
    git clone --branch v4.1.8 --depth 1 --recurse-submodules --shallow-submodules `
        https://github.com/projectM-visualizer/projectm.git $pm
    git -C $pm apply --whitespace=nowarn (Join-Path $raiz 'patches\projectm_projectK.patch')
    Write-Host 'projectM 4.1.8 descargado y parcheado.'
} else { Write-Host 'deps\projectm ya existe (no se toca).' }

$glew = Join-Path $deps 'glew'
if (-not (Test-Path $glew)) {
    $tgz = Join-Path $env:TEMP 'glew-2.2.0.tgz'
    Invoke-WebRequest 'https://github.com/nigels-com/glew/releases/download/glew-2.2.0/glew-2.2.0.tgz' -OutFile $tgz
    tar -xzf $tgz -C $deps
    Rename-Item (Join-Path $deps 'glew-2.2.0') 'glew'
    Remove-Item $tgz
    Write-Host 'GLEW 2.2.0 descargado.'
} else { Write-Host 'deps\glew ya existe (no se toca).' }

if (-not (Test-Path (Join-Path $deps 'aimp_sdk\Sources\Cpp'))) {
    Write-Host ''
    Write-Host 'Falta el AIMP SDK: descárgalo de https://www.aimp.ru (Download > SDK) y descomprímelo'
    Write-Host "en $deps\aimp_sdk (debe quedar $deps\aimp_sdk\Sources\Cpp\apiPlugin.h)."
}
