@echo off
:: Compila projectK (Release, x64). Resultado: build\Release\aimp_projectK.dll
setlocal
cd /d "%~dp0"
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
set "PATH=%LOCALAPPDATA%\Programs\Python\Python314\Scripts;%PATH%"
if not exist build\build.ninja (
  cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release || exit /b 1
)
cmake --build build --target aimp_projectK simulador probador projectK_Fondo || exit /b 1
if not exist build\Release mkdir build\Release
copy /y build\aimp_projectK.dll build\Release\ >nul
copy /y build\aimp_projectK.pdb build\Release\ >nul
copy /y "build\projectK Fondo.exe" build\Release\ >nul
echo LISTO: build\Release\aimp_projectK.dll
