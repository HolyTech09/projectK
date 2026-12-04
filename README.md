# projectK

**Español** | [English](README.en.md)

Visualización para AIMP basada en projectM (los presets de MilkDrop) que **no tumba ni cuelga AIMP**.

## Qué hace distinto al plugin projectM original

- **Si un preset truena**, se atrapa el error, el preset se salta y la música y la imagen siguen.
  Ya no hace falta reinstalar el plugin.
- **Si un preset congela la imagen** (el driver de video se queda pegado), a los 10 segundos se
  abandona ese render, se arranca uno nuevo y AIMP nunca se cuelga.
- **Lista negra automática**: los presets que tronaron, congelaron o no cargan se anotan y no
  vuelven a salir.
- **Bitácora**: dice qué preset falló, cuándo y en qué parte del código.
- Todo el dibujo ocurre en un hilo propio; AIMP solo espera unos milisegundos por cuadro.
- **Mejor sincronía con la música**: cada cuadro recibe solo el audio nuevo (sin mezclar capturas
  viejas), las bandas usan ambos canales, `beat_sensitivity` sí funciona, los presets reciben los
  fps reales y se puede compensar el retraso de audio (`audio_delay_ms`).

## Versiones de AIMP probadas

| Versión de AIMP | Resultado |
|---|---|
| v5.40.2727 (08.09.2026) | Desarrollado y probado en esta versión: funciona |
| v5.40.2731 (12.11.2026) | Pendiente de probar |

El plugin solo usa la interfaz estable del SDK de AIMP para visualizaciones
(`IAIMPExtensionEmbeddedVisualization`), así que debería seguir funcionando en versiones nuevas.
Al arrancar anota en `bitacora.txt` la versión de AIMP con la que se cargó (`Versión de AIMP: ...`).
Después de actualizar AIMP, revisa que la bitácora diga "Presets cargados" sin errores.

## Controles (con el ratón sobre la visualización)

| Acción | Resultado |
|---|---|
| Clic | Siguiente preset |
| Shift + clic | Preset anterior |
| Ctrl + clic | Descartar el preset actual para siempre |
| Clic central | Mostrar el nombre del preset |

## Archivos

- Plugin: `C:\Program Files\AIMP\Plugins\aimp_projectK\`
- Presets: usa los de `Plugins\aimp_projectK\presets`; si no existe esa carpeta, los del plugin
  original `Plugins\aimp_projectM\presets` (no hace falta copiarlos).
- Datos: `%APPDATA%\AIMP\aimp_projectK\`
  - `lista_negra.txt`: presets descartados (ruta relativa: `clasicos\...` o `propios\...`; una línea
    con solo el nombre veta todas las copias con ese nombre). Borra una línea para devolver ese preset.
    - Si un preset se congela **al cargarse**, se veta a la primera.
    - Si truena, o se congela mientras se dibuja, primero queda como sospechoso en `sospechosos.txt`
      y se veta solo si el mismo archivo vuelve a fallar en 30 días. La culpa puede ser del driver.
    - Si la falla ocurre durante la transición entre dos presets, se sospecha de los dos.
  - `bitacora.txt`: historial de fallas.
  - `aimp_projectK.cfg`: si copias aquí el `.cfg`, tus ajustes tienen prioridad sobre los de fábrica
    y no se pierden al reinstalar.

## Ajustes (`aimp_projectK.cfg`)

Los mismos del plugin original (`preset_duration`, `max_resolution`, `beat_sensitivity`, etc.) más:

- `shuffle`: 1 = orden aleatorio, 0 = alfabético.
- `presets_clasicos` / `presets_propios`: 1/0 para usar o no los presets clásicos de MilkDrop y los
  hechos por projectK (carpeta `presets_projectK`, uno por género musical).
- `title_on_change`: 1 = muestra el nombre del preset cada vez que cambia; 0 (normal) = solo con clic central.
- `fps_max`: cuadros por segundo máximos (0 = los que pida AIMP).
- `beat_sensitivity` (0 a 4, normal 1): cuánto reaccionan los presets a los golpes. Más alto =
  saltos más marcados; 0 = sin reacción.
- `audio_delay_ms` (0 a 400): retrasa el audio que ve la visualización. Súbelo si la imagen se
  adelanta a lo que oyes (típico con audífonos Bluetooth: 150 a 250).
- `debug_audio`: 0 = normal; 1 = cada 15 s escribe en la bitácora cómo llega el audio y cómo va
  el render; 2 = además guarda `niveles.csv` (nivel de graves/medios/agudos por cuadro).
- `max_crashes`: fallas seguidas permitidas antes de detenerse y mostrar un mensaje.

## Presets propios

`presets_projectK/` trae 1016 presets originales: 8 por cada uno de 127 géneros. Van de lo latino
y mexicano (Salsa, Cumbia, Bachata, Banda, Norteño, Corridos Tumbados, Son Jarocho, Tango...) a la
electrónica (House, Techno, Trance, Drum and Bass, Dubstep, Synthwave...), el rock y el metal, lo
urbano (Trap, Reggaetón, Funk, Afrobeats, Reggae...), el jazz, la música del mundo (K-Pop,
Bollywood, Fado, Céltica...) y la clásica (Barroco, Ópera, Minimalismo...).
Son abstractos y psicodélicos, y cada género se distingue por su paleta, su forma de moverse y cómo
responde al ritmo. Se generan con código (`herramientas/presets/gen_<género>.py` sobre
`herramientas/milk.py`) y se validan con `herramientas/validar.py`. Ver
[`herramientas/GUIA_PRESETS.md`](herramientas/GUIA_PRESETS.md).

Un preset de cada género:

![Un preset por género](docs/generos_projectK.png)

## Documentación

Hay seis artículos técnicos, con sus experimentos, en [`docs/articulos`](docs/articulos/README.md)
([en inglés](docs/articulos/en/README.md)). Tratan la arquitectura tolerante a fallas, la sincronía
audio-imagen, los cambios a projectM, el banco de pruebas de presets, los presets por género, y el
trabajo relacionado con sus lecciones.

## Para ti, querido agente

Si eres un agente (Claude, Codex o cualquier otro), entonces lee primero [`AGENTS.md`](AGENTS.md)
(`CLAUDE.md` lo importa). Ahí está la regla principal (nunca tumbar ni colgar AIMP), la estructura del repo, cómo compilar y
probar sin AIMP, las invariantes que no hay que romper, cómo regenerar el parche de projectM y cómo
se generan los presets.

## Compilar e instalar

1. `obtener_dependencias.ps1`: descarga projectM 4.1.8 (y le aplica el parche) y GLEW 2.2.0 en
   `deps\`. El AIMP SDK se descarga a mano de aimp.ru y se descomprime en `deps\aimp_sdk`.
2. `compilar.bat` (requiere VS 2022 Build Tools con C++, CMake y Ninja).
3. `Instalar.bat` (pide permisos de administrador, cierra y vuelve a abrir AIMP).

Pruebas sin abrir AIMP: `build\simulador.exe <dll> <carpeta_perfil> <carpeta_salida> [opciones]`.
Opciones: `--bpm N` (bombo y hi-hat a ese tempo), `--tono` (tono fijo), `--volumen V`,
`--fps N` (ritmo de Draw), `--segundos S`, `--continuo` (capturas contiguas en vez de "tiempo real").
Con `PROJECTK_PRUEBA_CRASH=N` o `PROJECTK_PRUEBA_CONGELAR=N` se provoca una falla en el cuadro N.

## Créditos y licencia

Usa [projectM](https://github.com/projectM-visualizer/projectm) 4.1.8 (LGPL 2.1) con un parche
propio (`patches/projectm_projectK.patch`: dibujo a un FBO, `beat_sensitivity`,
bandas estéreo, búfer de 512 muestras, lectura de niveles y reloj para pruebas) y GLEW. Los presets
clásicos de MilkDrop son de sus autores originales y no se incluyen aquí. El código propio, las
herramientas y los presets de `presets_projectK` están bajo licencia MIT ([LICENSE](LICENSE)). El
parche a projectM queda bajo LGPL 2.1, igual que projectM.

Pruebas de presets sin AIMP: `python herramientas/validar.py <carpeta_o_preset>` (usa
`build\probador.exe`) da las métricas de cada preset y una hoja de miniaturas.
