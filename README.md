# projectK

**Español** | [English](README.en.md)

projectK son tres cosas que se instalan juntas:

1. **Visualización para AIMP** basada en projectM (los presets de MilkDrop) que **no tumba ni cuelga AIMP**.
2. **[Letras sincronizadas](#letras-sincronizadas-en-la-caja-de-letras-de-aimp)** en la caja de letras de AIMP.
3. **[Fondo de pantalla vivo](#fondo-de-pantalla-vivo-projectk-fondo)**: los mismos efectos detrás de
   los íconos del escritorio, moviéndose con lo que suena en la PC.

![El fondo de pantalla vivo detrás de AIMP, con la caja de letras siguiendo la canción](docs/fondo_projectK.gif)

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
| v5.40.2731 (12.11.2026) | Probado: funciona |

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

## Letras sincronizadas (en la caja de letras de AIMP)

projectK le da letras a la **caja de letras de AIMP** (la ventana "LYRICS BOX"). Es la ventanita
de AIMP que se arrastra, se pega y se esconde igual que el ecualizador. Las letras salen gratis
de [LRCLIB](https://lrclib.net) y avanzan al tiempo de la canción.

Para activarlas, una sola vez:

1. En AIMP: **Opciones → Información adicional → Letras**, palomita en **Buscar en Internet**.
2. Abre la caja de letras de tu skin y pon una canción con voz.

Cómo busca:

- Primero por artista y título. Si las etiquetas del MP3 están mal o vacías, los saca del nombre
  del archivo ("05 - Marc Anthony - Vivir Mi Vida.mp3"). Antes quita lo que estorba: "(Official
  Video)", "[LETRA]", "HD", "ft. Fulano", emojis, y el artista repetido ("José Madero; José Madero").
- Si el nombre dice "Instrumental" o "Karaoke", no busca: avisa que no tiene voz.
- Si no sabe el artista (por ejemplo "Pista 3" de "Intérprete desconocido" y el archivo solo trae
  el título), solo pone letra si 3 o más copias en LRCLIB coinciden en título, duración y tiempos.
  Buscar solo por título trae canciones distintas con el mismo nombre. En las búsquedas más
  sueltas, el artista y el título del resultado tienen que parecerse a los de tu archivo.
- La **duración** de la canción decide entre los resultados. Así encuentra la letra aunque las
  etiquetas no coincidan del todo.
- En LRCLIB la misma canción suele estar subida varias veces por distintas personas, con tiempos
  un poco distintos. projectK elige la versión con la que coinciden más copias. Si hay dos
  grabaciones de la misma canción (por ejemplo la versión salsa y la balada), se queda con los
  tiempos de la que dura lo mismo que tu archivo.
- En la intro y en las partes sin voz se ve "♪ ♪ ♪", para que la caja siempre marque algo.
- Lo que encuentra se guarda en `%APPDATA%\AIMP\aimp_projectK\letras\`. La segunda vez sale al
  instante y sin internet. Si una canción no tiene letra, se vuelve a buscar a los 7 días.
- Si no hay letra, o no hay internet, la caja de AIMP lo dice y AIMP prueba con sus otras fuentes.

La búsqueda corre en un hilo de trabajo de AIMP, con tiempos límite cortos. Si algo falla, solo
no sale la letra: AIMP no se cuelga ni se cierra.

## Fondo de pantalla vivo (projectK Fondo)

`projectK Fondo.exe` dibuja los efectos de projectK como fondo de pantalla, **detrás de los
íconos del escritorio** y en **todos los monitores**. Usa los mismos presets de `presets_projectK`
y se salta los que estén en la lista negra del plugin.

- Es un **programa aparte** de AIMP. Si algo falla en el fondo, AIMP ni se entera.
- Se mueve con **todo el sonido de la PC**: AIMP, YouTube, Spotify o juegos.
- **Se pausa solo** cuando hay un juego o un video en pantalla completa, y regresa al salir. No se
  pausa con el control multimedia de Windows que sale al cambiar de canción, ni con Alt+Tab.
- También **se pausa cuando no se ve**: si ventanas maximizadas tapan todos tus monitores, deja de
  dibujar (casi 0 % de CPU) y regresa en cuanto se vuelve a ver el escritorio.
- **Sin sonido** (más de 5 segundos) baja a 10 cuadros por segundo; al volver la música regresa a 30.
- Arranca con Windows. Junto al reloj sale un ícono redondo de colores. Con clic derecho tiene:
  siguiente efecto, pausar, arrancar con Windows (sí/no) y salir. Al salir regresa tu fondo normal.
  Con doble clic pasa al siguiente efecto.
- Se instala con el mismo `Instalar.bat`. Si apagas "Arrancar con Windows", el instalador ya no lo
  vuelve a prender.
- Ajustes en `projectK Fondo.cfg`, junto al `.exe`: cuadros por segundo (30), resolución interna
  (720), segundos por efecto, sensibilidad al ritmo.
- Bitácora: `%APPDATA%\projectK\fondo_bitacora.txt`.
- Hasta ahora se probó con un solo monitor.
- Un cuadro se dibuja una sola vez y se copia a cada monitor, recortado a su forma para que no se
  deforme. El cuadro va directo de la tarjeta de video al escritorio. Con un monitor de 1080p usa
  alrededor del 15 % de un núcleo del CPU.
- Si el fondo se ve negro o no se ve, pon `gdi=1` en `projectK Fondo.cfg`: usa el modo de antes
  (pintar con GDI), que funciona en todos lados pero gasta un poco más de CPU.
- **Tu propio ícono** junto al reloj: guarda un `icono.ico` o `icono.png` en `%APPDATA%\projectK\`
  (no se pierde al reinstalar), o pon `icono=C:\ruta\a\tu\icono.png` en `projectK Fondo.cfg`.
  Si no hay ninguno, usa el círculo de colores de fábrica.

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
  - `letras\`: letras ya encontradas (una por canción). Bórrala para volver a buscarlas todas.
- Fondo de pantalla: `Plugins\aimp_projectK\projectK Fondo.exe` y su `projectK Fondo.cfg`.
  - Datos: `%APPDATA%\projectK\` (`fondo_bitacora.txt`; `fondo_sin_arranque` si apagaste
    "Arrancar con Windows").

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

**Sin compilar:** baja el `.zip` de la página de [Releases](https://github.com/HolyTech09/projectK/releases),
descomprímelo y abre `Instalar.bat`.

1. `obtener_dependencias.ps1`: descarga projectM 4.1.8 (y le aplica el parche) y GLEW 2.2.0 en
   `deps\`. El AIMP SDK se descarga a mano de aimp.ru y se descomprime en `deps\aimp_sdk`.
2. `compilar.bat` (requiere VS 2022 Build Tools con C++, CMake y Ninja).
3. `Instalar.bat` (pide permisos de administrador, cierra y vuelve a abrir AIMP).
4. Para un release: `powershell -File herramientas\empaquetar.ps1 [-Version 1.0.0]` arma
   `build\projectK-<versión>.zip` con lo ya compilado, listo para subir.

Pruebas sin abrir AIMP: `build\simulador.exe <dll> <carpeta_perfil> <carpeta_salida> [opciones]`.
Opciones: `--bpm N` (bombo y hi-hat a ese tempo), `--tono` (tono fijo), `--volumen V`,
`--fps N` (ritmo de Draw), `--segundos S`, `--continuo` (capturas contiguas en vez de "tiempo real").
Con `PROJECTK_PRUEBA_CRASH=N` o `PROJECTK_PRUEBA_CONGELAR=N` se provoca una falla en el cuadro N.

Prueba de letras sin AIMP: `build\prueba_letras.exe "<artista>" "<título>" <segundos> ["<archivo>"] [carpeta_caché]`.

## Créditos y licencia

Usa [projectM](https://github.com/projectM-visualizer/projectm) 4.1.8 (LGPL 2.1) con un parche
propio (`patches/projectm_projectK.patch`: dibujo a un FBO, `beat_sensitivity`,
bandas estéreo, búfer de 512 muestras, lectura de niveles y reloj para pruebas) y GLEW. Los presets
clásicos de MilkDrop son de sus autores originales y no se incluyen aquí. El código propio, las
herramientas y los presets de `presets_projectK` están bajo licencia MIT ([LICENSE](LICENSE)). El
parche a projectM queda bajo LGPL 2.1, igual que projectM.

Pruebas de presets sin AIMP: `python herramientas/validar.py <carpeta_o_preset>` (usa
`build\probador.exe`) da las métricas de cada preset y una hoja de miniaturas.
