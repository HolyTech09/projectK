# Instructions for AI coding agents (Claude, Codex, etc.)

This file is for AI agents working in this repository. Humans should start with
[README.en.md](README.en.md) / [README.md](README.md).

## What this is

projectK is an AIMP visualization plugin (a Windows DLL, C++17, x64) that embeds a statically
linked, patched libprojectM 4.1.8 to play MilkDrop presets. **Rule number one: the plugin must
never crash or hang AIMP.** Every change is judged against that rule first. Visual quality and
features come second.

## Language

- Code identifiers, comments, log messages, file names and commit messages are in **Spanish**.
  Keep it that way; don't rename things to English.
- User-facing text (error dialogs, README.md) is Spanish. The English versions are
  [README.en.md](README.en.md), [docs/articulos/en/](docs/articulos/en/README.md) and
  [herramientas/PRESET_GUIDE.md](herramientas/PRESET_GUIDE.md).
- **If you change a document that has a translation, update both versions in the same commit.**

## Layout

| Path | What |
|---|---|
| `src/plugin.cpp` | AIMP COM interfaces (`IAIMPPlugin`, embedded visualization), entry point. Runs on AIMP's thread. |
| `src/motor.cpp/.h` | Engine: `Motor` (AIMP thread side, watchdog) and `Render` (own thread, hidden WGL window, projectM, FBO). Most robustness logic lives here. |
| `src/ajustes.cpp/.h` | `.cfg` settings, blacklist / suspects (`ListaNegra`), log (`bitacora`), UTF-8 helpers. |
| `src/medicion.cpp/.h` | Audio/render statistics (`debug_audio`). |
| `test/simulador.cpp` | Loads the DLL and drives it like AIMP does, without AIMP. Main test harness. |
| `test/probador.cpp` | Renders single presets offscreen and outputs metrics. Used by `herramientas/validar.py`. |
| `patches/projectm_projectK.patch` | Our changes to projectM v4.1.8 (LGPL 2.1). |
| `presets_projectK/<Genre>/` | 1016 original presets, 8 per genre, 127 genres. **Generated** — see below. |
| `herramientas/` | Python preset generator (`milk.py`, `presets/gen_*.py`), validator, contact sheet. |
| `investigacion/eN_*/` | Experiment scripts and data behind each article in `docs/articulos/`. |
| `deps/`, `build/` | Not in git. Created by `obtener_dependencias.ps1` / `compilar.bat`. |

## Build, test, install

```powershell
.\obtener_dependencias.ps1      # once: projectM 4.1.8 + patch, GLEW 2.2.0 into deps\ (AIMP SDK: manual, deps\aimp_sdk)
cmd /c compilar.bat             # VS 2022 Build Tools x64, CMake, Ninja -> build\Release\aimp_projectK.dll
```

Test without AIMP:

```powershell
build\simulador.exe build\Release\aimp_projectK.dll <profile_dir> <out_dir> --segundos 20 --bpm 120
$env:PROJECTK_PRUEBA_CRASH = 50     # inject a crash at frame 50 (also PROJECTK_PRUEBA_CONGELAR, _CRASH_CARGA, _CONGELAR_CARGA, _CRASH_FUERA)
python investigacion\e1_robustez\prueba_culpa.py   # blame/blacklist regression test (expects all checks to pass)
python herramientas\validar.py presets_projectK\Salsa  # preset metrics + thumbnails
```

Installing (`instalar.ps1` / `Instalar.bat`) **closes and reopens the user's AIMP** and writes to
`C:\Program Files\AIMP\Plugins`. Ask the user before running it. After installing, check
`%APPDATA%\AIMP\aimp_projectK\bitacora.txt` for "Presets cargados" and no errors.

## Invariants — don't break these

1. **AIMP's thread never blocks for long.** `Motor::dibujar` only waits milliseconds for a frame.
   No unbounded waits, joins or locks on AIMP's thread. Locks shared with the render thread are
   `std::timed_mutex` with a short try-lock (`CANDADO` macro): if the render thread died holding
   one, skip the operation instead of hanging.
2. **Every call into projectM, OpenGL or WGL goes through SEH protection** (`protegido()` /
   `proteger()`; the whole render loop is inside `proteger_red`). A crash in a preset or driver
   must turn into "skip preset / restart renderer", never into a process crash. Do not add C++
   objects with non-trivial destructors inside `__try` frames.
3. **Freeze watchdog:** if the render thread doesn't finish a frame in `LIMITE_CONGELADO_MS`
   (10 s, measured with `ms_reloj()`, which excludes suspend time), the thread is abandoned (never
   killed or joined) and a new one is started. Abandoned threads must not touch shared state
   afterwards (`c_->salir`).
4. **Blame the right preset.** Failures while loading blame the preset being loaded (hook
   `projectm_projectk_antes_de_cargar`, added by our patch); while drawing, the active one; during
   a soft cut, both; otherwise nobody. Crashes first mark a preset as suspect; it is banned after
   `FALLAS_PARA_VETAR` (2) failures within 30 days. Freezes while loading ban immediately.
   Blacklist keys are relative paths (`clasicos\...`, `propios\...`), lowercased with `\`.
5. **Test-fault hooks** (`PROJECTK_PRUEBA_*` env vars) must never blame or ban real presets,
   unless `PROJECTK_PRUEBA_CULPAR=1` is set on purpose (end-to-end blacklist tests).

After touching `src/motor.cpp`, `src/ajustes.cpp` or the patch, rebuild and run the simulator with
the fault-injection variables and `prueba_culpa.py` before claiming it works.

## AIMP versions

Developed on AIMP v5.40.2727 (08.09.2026); also verified on v5.40.2731 (12.11.2026). The tested-versions table lives in
README.md and README.en.md; update both when you verify a new AIMP version. To verify: install,
let AIMP start the visualization, then check `bitacora.txt` for the `Versión de AIMP:` line,
"Presets cargados" and no `CRASH`/`CONGELADO` lines. Only use the AIMP SDK visualization interface
and core services that exist in the SDK version under `deps/aimp_sdk`; query optional services
with `QueryInterface` and handle their absence.

## projectM patch

Edit inside `deps/projectm` (a git clone of v4.1.8), then regenerate the patch **from bash** so it
keeps LF line endings:

```bash
cd deps/projectm && git diff > ../../patches/projectm_projectK.patch
```

PowerShell redirection writes CRLF/UTF-16 and breaks `git apply`. Verify it applies to a clean
v4.1.8 clone.

## Presets

- Don't hand-edit `.milk` files in `presets_projectK/`. Change `herramientas/presets/gen_<genre>.py`
  (built on `herramientas/milk.py`), regenerate, then validate with `herramientas/validar.py`.
  Rules and metrics are in [herramientas/GUIA_PRESETS.md](herramientas/GUIA_PRESETS.md).
- The owner wants **abstract, psychedelic** presets: no recognizable objects, scenes, landscapes
  or "AI-looking" figurative imagery.
- Classic MilkDrop presets are third-party and are not committed.

## Git

- Remote: `github.com/HolyTech09/projectK`, branch `main`. Commit or push only when the user asks.
- `.gitattributes` keeps `*.patch` and `*.milk` byte-exact (`-text`). Don't commit `deps/`,
  `build/` or `validacion*/` folders.
- License: MIT for our code and presets; the projectM patch stays LGPL 2.1.
