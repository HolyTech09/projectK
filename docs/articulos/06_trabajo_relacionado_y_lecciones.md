# 6. Trabajo relacionado, lecciones de ingeniería y trabajo futuro de projectK

**Resumen.** Este artículo sitúa projectK, un plugin de visualización para AIMP construido sobre libprojectM 4.1.8, en tres tradiciones: el ecosistema de MilkDrop (MilkDrop, projectM, AVS, Butterchurn, MilkDrop3), la investigación en visualización musical y detección de ritmo, y la ingeniería de aislamiento de fallas. También extrae lecciones del desarrollo del proyecto. Cada afirmación sobre el proyecto se comprobó en el código o con un experimento propio. Se corrieron dos experimentos:

- **E6.1, auditoría de procedencia y de afirmaciones.** El DLL compilado (SHA-256 `628a2549…cf90`) es idéntico al instalado. Contiene las 8 cadenas de la fuente actual que se buscaron, y su PDB contiene los 4 símbolos del parche. El parche `patches/projectm_projectK.patch` (+58/−8 líneas) coincide exactamente con el árbol `deps/projectm` en `v4.1.8`. En cambio, `build_log.txt` es unas 22,5 h más viejo que el DLL y cita una advertencia sobre `_wfopen` en `ajustes.cpp:129` que ya no existe en la fuente. De los 10 defectos de audio y control que listó el plan de sincronía (D1–D10), el código actual resuelve 6 y deja abiertos D6, D9 y D10. El detector de ritmo propio (fase 3) no existe.
- **E6.2, aislamiento de fallas del anfitrión.** Se corrió el simulador de AIMP 3 veces en cada una de 3 condiciones (9 corridas): normal, crash inyectado y congelamiento inyectado. Las 9 corridas terminaron sin que el anfitrión cayera. Hubo 3 de 3 crashes atrapados y 3 de 3 congelamientos detectados (a los 10 031–10 047 ms; umbral de 10 s), con el hilo abandonado y el render reiniciado. Una repetición independiente del revisor (1 corrida por condición) reprodujo el resultado (congelamiento detectado a los 10 015 ms, p95 de espera de 31,7 ms). La espera dentro de Draw fue de p50 = 1,9–2,6 ms en todas las condiciones. Su p95 fue de 2,7–3,6 ms sin congelamiento y de 31,6–31,7 ms con él. Es decir, está acotada, pero por encima del tope de 25 ms que sugiere el código.
- **Cobertura de audio (de las bitácoras de E6.2).** El plugin informa 71–74 %, pero esa cifra supone que cada Draw trae 512 muestras nuevas. Descontando las capturas que se solapan con la anterior (que el mismo plugin cuenta), la cobertura estimada baja a 63,7–65,2 % sin congelamiento y a 45,9–46,8 % con él.
- **Alcance del SEH (lectura del código).** Solo 9 sitios de `motor.cpp` (8 llamadas a projectM y la falla de prueba) están dentro de `protegido()`; más de 20 llamadas a projectM (configuración, carga de la lista de presets, `projectm_pcm_add_float`, `projectm_set_window_size`) no lo están, y el hilo de render no tiene otro manejador. E6.2 no ejercita esas rutas.

El experimento también mostró dos sesgos. Primero, el simulador recupera los Draw atrasados y oculta la caída de ritmo en las cifras agregadas; la huella de esa recuperación se ve en las capturas solapadas (50–56 % de los Draw con congelamiento frente a 18–26 % sin él). Segundo, la lista negra culpa a un preset inocente en el 100 % de las fallas inyectadas (6 de 6), y por ir por nombre llega a quitar hasta 3 archivos de una vez. Al final se propone un programa de trabajo futuro con música real anotada, una métrica perceptual de sincronía y un estudio con usuarios.

---

## 6.1 Introducción y alcance

projectK tiene dos objetivos, en este orden: **nunca tumbar ni colgar AIMP**, y **sincronizarse bien con la música**. Los artículos anteriores de esta serie miden cada aspecto por separado. Este artículo hace tres cosas:

1. Revisa el trabajo relacionado: de dónde viene la técnica de MilkDrop, qué ofrecen las alternativas y qué dice la literatura sobre detección de ritmo y percepción de la asincronía audiovisual.
2. Extrae lecciones de ingeniería del propio proceso. Las fuentes son los documentos `docs/PLAN_SINCRONIA.md` y `docs/PLAN_SINCRONIA_REVISION.md`, los comentarios del código y dos experimentos de verificación.
3. Propone trabajo futuro concreto y medible.

No se recompiló ni se modificó ningún archivo de código fuente.

## 6.2 Método

**Fuentes primarias.** Se leyeron:

- el código: `src/plugin.cpp`, `src/motor.cpp`/`.h`, `src/ajustes.*` y `src/medicion.*`;
- los programas de prueba `test/simulador.cpp` y `test/probador.cpp`;
- las herramientas: `herramientas/validar.py`, `milk.py` y `GUIA_PRESETS.md`;
- el parche `patches/projectm_projectK.patch` y los dos documentos del plan.

**Referencias.** Las que se citan se confirmaron con búsqueda web cuando había duda sobre el año, el lugar de publicación o los autores. Se omitieron las que no se pudieron confirmar.

**E6.1, auditoría.** El script `investigacion/e6_relacionado/auditoria_binario.py` solo lee archivos y escribe `auditoria.json`. Comprueba:

- el SHA-256 del DLL de `build\` contra el del DLL instalado;
- las fechas de modificación de `src/*` y de los archivos parcheados de `deps/projectm` contra la del DLL;
- la presencia de cadenas de la fuente actual en el binario (UTF-8 o UTF-16);
- la presencia de símbolos del parche en el `.pdb`;
- la igualdad, línea a línea, entre `patches/projectm_projectK.patch` y `git diff` de `deps/projectm` (sin contar las líneas `index` ni los finales de línea);
- el estado de D1–D10, con expresiones regulares sobre el código actual. Por ejemplo, D6 se da por abierto si `SystemNotification(int, IUnknown*) override {}` sigue vacío.

```
python investigacion/e6_relacionado/auditoria_binario.py
```

**E6.2, aislamiento.** El script `investigacion/e6_relacionado/aislamiento_fallas.py` corre `build\simulador.exe` contra el DLL instalado. Se usó ese y no el de `build\` porque desde su carpeta encuentra los presets; E6.1 muestra que su hash es idéntico. Cada corrida usa un perfil nuevo en una carpeta temporal y un `aimp_projectK.cfg` con `debug_audio=1`. Así el propio plugin escribe en su bitácora, cada 15 s, la espera dentro de Draw (p50/p95), el intervalo entre Draw y la cobertura de audio.

- **Condiciones:** normal; `PROJECTK_PRUEBA_CRASH=120` (acceso inválido en el cuadro 120 del render); `PROJECTK_PRUEBA_CONGELAR=120` (`Sleep(INFINITE)` en el cuadro 120).
- **Parámetros:** Draw a 60/s, 20 s en la ronda 1 y 2 s en la ronda 2, 640×360, 3 repeticiones por condición, intercaladas (normal, crash, congelar, normal, …).
- **Corpus:** 2006 presets, de los cuales 1910 son clásicos y 96 propios.

`resumir_bitacoras.py` extrae de las bitácoras el CSV secundario (incluidas las capturas solapadas). `cobertura_con_solape.py` recalcula la cobertura descontando el solape. `figura_aislamiento.py` dibuja la Figura 6.1.

```
python investigacion/e6_relacionado/aislamiento_fallas.py <dir_temporal> 3 20
python investigacion/e6_relacionado/resumir_bitacoras.py <dir_temporal>
python investigacion/e6_relacionado/cobertura_con_solape.py
python investigacion/e6_relacionado/figura_aislamiento.py
```

**Repetición del revisor.** Para comprobar que E6.2 se reproduce, se corrió una vez más cada condición (3 corridas), escribiendo a archivos aparte:

```
python investigacion/e6_relacionado/aislamiento_fallas.py <dir_temporal_2> 1 20 aislamiento_revision.csv
python investigacion/e6_relacionado/resumir_bitacoras.py <dir_temporal_2> aislamiento_bitacoras_revision.csv
```

Durante esa repetición también corrían procesos ajenos (tres `probador.exe` y AIMP abierto).

Resultados: `investigacion/e6_relacionado/aislamiento.csv` y `aislamiento_bitacoras.csv`.

**Condiciones de carga.** Durante E6.2 corrían en la misma máquina, en paralelo, los experimentos de otros artículos de la serie. Había al menos otro `simulador.exe` (artículo 02), dos `probador.exe` (artículos 03, 04 y 05) y un anfitrión instrumentado (artículo 01); se observaron con `Win32_Process`. Por eso E6.2 **no** mide tiempos de sincronía, sino si el anfitrión sobrevive y si su espera queda acotada. Los tiempos absolutos de la sección 6.5 son cotas medidas bajo carga, no valores nominales.

## 6.3 Trabajo relacionado

### 6.3.1 MilkDrop y su linaje

MilkDrop es un plugin de visualización para Winamp escrito por Ryan Geiss, sucesor de su plugin "Geiss" de finales de los noventa [1, 2]. Su técnica tiene cinco piezas, y projectK las hereda todas a través de projectM:

1. **Retroalimentación de imagen.** Cada cuadro parte del anterior, deformado (*warp*) por un campo de movimiento y atenuado (`decay`).
2. **Ecuaciones por cuadro y por vértice de una malla.** Las variables `zoom`, `rot`, `warp`, `cx`, `cy`, `dx`, `dy`, … se evalúan `per_frame` y `per_pixel` sobre una malla de baja resolución (32×24 por defecto en `aimp_projectK.cfg`) y se interpolan.
3. **Ondas y figuras** dibujadas encima.
4. **Sombreadores** HLSL de *warp* y de composición, añadidos en MilkDrop 2.
5. **Variables de audio relativas.** `bass`, `mid` y `treb` valen alrededor de 1 al nivel medio reciente de la canción, así que un preset reacciona igual con volumen alto o bajo (`herramientas/GUIA_PRESETS.md`).

El código fuente se liberó dos veces bajo licencia BSD: la versión 1.04 en mayo de 2005 y la 2.25c en mayo de 2013 [1, 2]. El código de AVS también se liberó en mayo de 2005, con una licencia de estilo BSD [3].

### 6.3.2 projectM y su ecosistema

projectM es una reimplementación multiplataforma de MilkDrop bajo LGPL 2.1, sobre OpenGL [4]. La rama 4.x ofrece una API en C (`projectm_*`) y una biblioteca de listas de presets (`projectm_playlist_*`), y traduce los sombreadores HLSL a GLSL. projectK enlaza la versión 4.1.8 como biblioteca estática (`CMakeLists.txt`) y le aplica un parche de 6 archivos (Tabla 6.2). El parche añade cinco cosas:

- dibujo en un FBO elegido por el anfitrión, mediante una variable `thread_local`;
- `beat_sensitivity` que por fin actúa (en 4.1.8 solo se guardaba; defecto D4);
- bandas calculadas con ambos canales (D7);
- un anillo de 512 muestras en vez de 576 (D1);
- un reloj fijo para el probador y la lectura de los niveles del último cuadro.

En el ecosistema hay anfitriones de projectM para varios reproductores. En foobar2000, el componente `foo_vis_projectM` integra projectM [5], y `foo_vis_milk2` porta MilkDrop 2 y migra su render de DirectX 9 a DirectX 11 [6]. En AIMP existe el plugin `aimp_projectM`, del que projectK toma la carpeta de presets y texturas (`Motor::configurar`) y cuyo formato de configuración conserva.

### 6.3.3 Otros visualizadores

**AVS** (*Advanced Visualization Studio*, de Nullsoft) compone efectos en una cadena con un lenguaje de expresiones, en lugar de usar el modelo de malla con retroalimentación de MilkDrop. Se liberó en 2005 [3].

**Butterchurn** reimplementa MilkDrop en WebGL 2, bajo licencia MIT, desde 2018 [7]. Demuestra que el modelo de MilkDrop cabe en un navegador.

**MilkDrop3** (2023) es una versión de aficionados derivada de BeatDrop, sobre Direct3D 9. Entre sus funciones están la captura de cualquier fuente de audio del sistema y el cambio automático de presets por detección de golpes ("hardcut") [1, 8].

Este artículo no evaluó ninguno de estos visualizadores. La Tabla 6.1 resume solo lo que se pudo confirmar.

**Tabla 6.1.** Visualizadores relacionados (datos de [1–8]; no medidos aquí).

| Proyecto | Licencia | Gráficos | Relación con projectK |
|---|---|---|---|
| MilkDrop 2 (Geiss) | BSD (2.25c, 2013) | Direct3D 9 | Formato `.milk` y semántica de las variables |
| AVS (Nullsoft) | estilo BSD (2005) | software (CPU) | Contemporáneo, otro modelo de composición |
| projectM 4.1.8 | LGPL 2.1 | OpenGL 3.3 core | Biblioteca usada, con parche |
| Butterchurn | MIT | WebGL 2 | Reimplementación web |
| MilkDrop3 | BSD de 3 cláusulas según [1]; el repositorio no declara licencia en GitHub | DirectX (derivado de BeatDrop) | Cambio de presets por golpe |
| foo_vis_projectM / foo_vis_milk2 | LGPL 2.1 / no indicada | OpenGL / D3D11 | Anfitriones en otro reproductor |

Ninguna de las fuentes consultadas documenta un aislamiento de fallas como el que se describe en 6.3.7. Esto no prueba que no exista: solo dice que no se encontró.

### 6.3.4 Visualización musical en la literatura

La revisión de Lima, dos Santos y Meiguins [9] clasifica las propuestas de visualización musical según cinco ejes: las características de entrada, el aspecto musical visualizado, la técnica de visualización de información, la interacción y la evaluación con usuarios. Desde ese esquema, MilkDrop y sus herederos son visualizadores **de ambiente en tiempo real**: transforman rasgos de bajo nivel (energía por banda, forma de onda) en movimiento y color, y no representan estructura musical. Foote [10], en cambio, visualiza la estructura de una pieza completa con matrices de autosimilitud. Esa técnica no es causal y no sirve en tiempo real.

Para projectK importa que la revisión trate la evaluación con usuarios como un eje propio de clasificación: este proyecto no la tiene (sección 6.8).

### 6.3.5 Detección de *onsets* y seguimiento de ritmo

Scheirer [11] propuso la arquitectura clásica para tempo y beat: un banco de filtros, envolventes por banda y resonadores de peine. Bello et al. [12] revisan las funciones de detección de *onsets*, como el flujo espectral. Böck y Widmer [13] añaden un filtro de máximo (SuperFlux) que suprime el vibrato. Ellis [14] formula el seguimiento de beats como programación dinámica sobre la envolvente de *onsets*, con un tempo global. Dixon [15] describe BeatRoot, que mantiene múltiples hipótesis. Böck, Krebs y Widmer [16] siguen beats y primeros tiempos con redes recurrentes y un modelo bayesiano de compás. madmom [17] y librosa [18] implementan muchos de estos métodos.

Para evaluar se usan las métricas que compilan Davies, Degara y Plumbley [19]: medida F con tolerancia, CMLt/AMLt y ganancia de información. Su implementación de referencia es `mir_eval` [20]. Entre los conjuntos con anotaciones públicas de beats están:

- Ballroom, del estudio comparativo de Gouyon et al. [21];
- SMC, de fragmentos difíciles [22];
- el Harmonix Set: 912 pistas de pop occidental con beats, primeros tiempos y segmentos [23];
- GTZAN [24], con anotaciones de beat de Marchand y Peeters [25].

**projectK frente a esta literatura.** projectM no sigue el beat. Expone niveles relativos por banda, y los presets inventan su "golpe" con reglas como `above(bass, bass_att*1.25)` (`GUIA_PRESETS.md`). El plan de sincronía (fase 3) proponía un detector propio: flujo espectral, autocorrelación, PLL y primer tiempo del compás. La revisión adversarial lo redujo a una versión mínima por dos límites medidos o deducidos del código:

- La FFT de 512 puntos a 44,1 kHz tiene bins de unos 86 Hz, así que el bombo cae en uno o dos bins.
- **La cobertura temporal es incompleta.** AIMP entrega 512 muestras por Draw (11,6 ms); a 60 Draw/s el periodo es de 735 muestras, así que el máximo teórico es 512/735 ≈ 70 %. El plugin informa 71–74 % porque usa la mediana del intervalo (15,8–16,3 ms). Descontando el solape entre capturas consecutivas, la cobertura estimada en el simulador es de 64–65 % sin congelamiento (Tabla 6.4).

Los métodos de [11–16] suponen audio continuo; con huecos de ese tamaño, la detección de *onsets* cortos se degrada. El código actual no tiene ese detector: `src/ritmo.cpp` no existe (Tabla 6.3).

### 6.3.6 Percepción de la asincronía audiovisual

Dixon y Spitz [26] mostraron que la asincronía se detecta antes cuando el audio va adelantado que cuando va atrasado. La recomendación ITU-R BT.1359-1 [27] fija para televisión un umbral de detección de unos +45 ms (sonido adelantado) a −125 ms (sonido atrasado), y uno de aceptabilidad de unos +90 a −185 ms. Vroomen y Keetels [28] revisan cómo esta ventana depende del tipo de estímulo y de la adaptación.

Para un visualizador, la consecuencia práctica es una **asimetría**. La imagen sale de la captura que AIMP está reproduciendo; si la salida de audio añade latencia (Bluetooth, búferes grandes), la imagen **se adelanta** al sonido. Ese es el lado de la ventana que antes se detecta. Por eso projectK ofrece `audio_delay_ms` (0–400 ms), que retrasa la captura que ve projectM: el render elige la captura más nueva con `qpc <= ahora − retraso` (`motor.cpp`, `Render::correr`). El README sugiere 150–250 ms para Bluetooth. **Ese valor no se midió**: no hay medición de latencia de extremo a extremo (6.8).

Los umbrales de [27] se definieron para material de televisión, no para imágenes abstractas generadas a partir de música. Usarlos aquí es una extrapolación.

### 6.3.7 Robustez y aislamiento de fallas

projectK usa el manejo estructurado de excepciones de Windows (SEH) [29]. `protegido()` envuelve en `__try/__except` 9 sitios de `motor.cpp`: `projectm_create`, `projectm_opengl_render_frame`, tres `projectm_playlist_play_next`, `projectm_playlist_play_previous`, `projectm_playlist_destroy`, `projectm_destroy` y la falla de prueba. **No** envuelve todas las llamadas: la configuración inicial (`projectm_set_*`), `projectm_playlist_add_path` (que recorre la carpeta de presets), `projectm_pcm_add_float`, `projectm_set_window_size`, `projectm_projectk_get_levels` y otras, más de 20 en total, corren sin protección, y `Render::correr` no tiene un manejador de último recurso. Una excepción de hardware en esas rutas terminaría el proceso de AIMP. El filtro deja pasar a propósito `EXCEPTION_STACK_OVERFLOW`, que no se puede recuperar con seguridad.

El diseño se parece, en escala menor, a otras ideas de la literatura:

- **Nooks** [30] aísla controladores dentro del núcleo y los reinicia.
- **El software de solo-colapso** (*crash-only*) [31] trata el reinicio como la vía normal de recuperación.
- **"Dejar que falle"** de Erlang [32] separa el trabajo de la supervisión.
- **Los navegadores multiproceso** [33] aíslan cada sitio en su proceso.

En projectK, el "proceso" aislado es solo un **hilo**. Todo OpenGL y projectM viven en un hilo propio. El hilo de AIMP espera como mucho 25 ms por cuadro (`cv_cuadro.wait_for(…25ms…)`). La vigilancia no es un hilo aparte: el propio `Motor::dibujar` comprueba en cada Draw si el render lleva más de 10 s ocupado (`LIMITE_CONGELADO_MS`; 60 s mientras arranca y carga el primer preset). Si es así, lo declara congelado, lo **abandona** fijando antes el DLL en memoria (`GET_MODULE_HANDLE_EX_FLAG_PIN`) y arranca otro.

Este aislamiento no protege contra todo: fallas en las llamadas no envueltas citadas arriba, corrupción del montón, desbordamiento de pila, o un controlador de video que tumbe el proceso o la GPU. La alternativa de [33], un proceso aparte, cubriría esos casos (6.7).

### 6.3.8 Generación procedural

Los 96 presets propios (12 géneros × 8) no se escriben a mano. Los generan scripts de Python (`herramientas/presets/gen_*.py`, entre 326 y 470 líneas no vacías cada uno) sobre un emisor de `.milk` (`herramientas/milk.py`). Siguen la tradición de la síntesis procedural de texturas y movimiento [34, 35]: funciones periódicas, ruido y composición de campos, guiadas por parámetros por género.

## 6.4 Resultados de E6.1: procedencia y estado real

**Tabla 6.2.** Procedencia del binario (`auditoria.json`).

| Comprobación | Resultado |
|---|---|
| SHA-256 de `build\aimp_projectK.dll` | `628a2549ef53…59cf90` (1 604 096 bytes) |
| DLL instalado en `Plugins\aimp_projectK` | idéntico (mismo SHA-256) |
| Fuentes (`src/*` y archivos parcheados de projectM) más nuevas que el DLL | ninguna (la más nueva, `src/ajustes.cpp`, es 14 s anterior) |
| Cadenas de la fuente actual en el DLL (8 buscadas) | 8/8 (p. ej. `[audio AIMP]`, `Hilo de render abandonado`, `presets_projectK` en UTF-16) |
| Símbolos del parche en el PDB (4) | 4/4 (`projectm_projectk_get_levels`, `projectm_projectk_reloj`, `projectm_target_fbo`, `GetLastLevels`) |
| `patches/projectm_projectK.patch` frente a `git diff` de `deps/projectm` | idénticos; +58/−8 líneas; base `v4.1.8` |
| `build_log.txt` | unas 22,5 h más viejo que el DLL; cita `ajustes.cpp(129) _wfopen`, que **ya no existe** en esa línea de la fuente |

**Tabla 6.3.** Defectos del plan de sincronía (`docs/PLAN_SINCRONIA.md`, §0), comprobados en el código actual.

| Defecto | Resumen | Estado en el código |
|---|---|---|
| D1/D2 | Capturas pegadas y anillo de 576 | **Resuelto**: una captura por cuadro (`Render::correr`) y `AudioBufferSamples = 512` (parche) |
| D3 | Limitador de fps con `GetTickCount64` | **Resuelto**: turno fijo con QPC; `fps_max=0` por defecto |
| D4 | `beat_sensitivity` sin efecto | **Resuelto** en `ProjectM::RenderFrame` (parche), rango 0–4 |
| D5 | Los presets ven fps=60 fijos | **Resuelto**: `medir_fps` informa el valor medido, como mucho 1 vez/s |
| D6 | Se ignoran los eventos del reproductor | **Abierto**: `SystemNotification` vacío; sin `IAIMPServiceMessageDispatcher` |
| D7 | Bandas solo del canal izquierdo | **Resuelto**: `spectrumMono` (parche) |
| D8 | `detach()` sin fijar el DLL | **Resuelto**: `GET_MODULE_HANDLE_EX_FLAG_PIN` en `detener_hilo` |
| D9 | `preset_duration_modifier` ignorado | **Abierto**: `Ajustes::leer` no lo lee |
| D10 | "Anterior" es aleatorio en modo aleatorio | **Abierto**: sigue usando `projectm_playlist_play_previous` |
| Fase 3 | Detector de ritmo propio | **No implementado** (`src/ritmo.cpp` no existe) |

## 6.5 Resultados de E6.2: aislamiento de fallas

**Tabla 6.4.** Nueve corridas del simulador (`aislamiento.csv`, `aislamiento_bitacoras.csv`). Rango sobre 3 repeticiones por condición.

| Medida | Normal | Crash en el cuadro 120 | Congelamiento en el cuadro 120 |
|---|---|---|---|
| El anfitrión terminó sin caer | 3/3 | 3/3 | 3/3 |
| Crashes atrapados / congelamientos detectados | 0 / 0 | 3/3 / 0 | 0 / 3/3 (a los 10 031–10 047 ms) |
| Hilos de render abandonados | 0 | 0 | 1 por corrida |
| Espera dentro de Draw, p50 (ms) | 2,1–2,2 | 1,9–2,4 | 2,4–2,6 |
| Espera dentro de Draw, p95 (ms) | 3,0–3,4 | 2,7–3,6 | **31,6–31,7** |
| Intervalo entre Draw, p50 / p95 (ms) | 15,8 / 30,3–30,5 | 15,8 / 30,3–30,5 | 16,2–16,3 / 31,8–31,9 |
| Cobertura de audio informada por el plugin | 73–74 % | 73–74 % | 71 % |
| Draw con captura solapada a la anterior | 17,8–23,4 % | 22,6–25,6 % | 49,8–55,6 % |
| Cobertura descontando el solape (`cobertura_con_solape.csv`) | 64,0–65,2 % | 63,7–64,8 % | 45,9–46,8 % |
| Render, ms p50 / máx (primeros 15 s) | 1,7 / 3,2–4,4 | 1,5–1,8 / 4,2–9,3 | sin reporte (el hilo nuevo no alcanzó 15 s) |
| Draw/s según el plugin | 60,0 | 60,0 | 60,0–60,1 |
| Duración total en reloj de pared (s) | 22,2 | 22,2 | 22,2 |
| Veredicto del simulador | OK 3/3 | OK 2/3 (1 "revisar", código de salida 1 por ese veredicto, no por caída) | OK 3/3 |
| Líneas nuevas en la lista negra | 0 | 1 por corrida | 1 por corrida |
| Archivos omitidos por esa línea | — | 1, 2 y 3 | 2, 1 y 3 |

![Figura 6.1](figuras/06_espera_draw.png)

**Figura 6.1.** Espera del hilo del anfitrión dentro de Draw, p50 y p95 de cada repetición. La línea discontinua marca los 25 ms de espera que fija el código y la punteada el periodo de Draw a 60/s.

**Lectura de los datos.**

1. **El anfitrión sobrevivió en todos los casos.** El crash se atrapa en `motor.cpp:526` (código 0xC0000005): la bitácora da la función y la línea gracias al PDB. Hay que notar que la falla inyectada ocurre *dentro* de una llamada a `protegido()`, así que la prueba confirma el manejador y el reinicio, no que todas las rutas estén cubiertas (6.3.7). El render se reinicia en el siguiente pedido. El congelamiento se detecta a los 10 s, el hilo se abandona y se crea uno nuevo.
2. **La espera queda acotada, pero el tope real ronda los 32 ms, no 25.** Con el render congelado, cada Draw espera los 25 ms de `wait_for` y además se ve un sobrecosto de unos 6–7 ms en el p95. No se aisló su origen. La espera medida va desde la entrada a `Motor::dibujar` (antes de tomar `mtx_`) hasta después de `StretchDIBits` y `pintar_textos`, así que incluye más que el `wait_for`. Las candidatas son la granularidad del temporizador, el estiramiento de la imagen, el dibujo de textos y la carga de la máquina. El simulador llama a `timeBeginPeriod(1)`, pero los intervalos entre Draw (p50 de 15,8 ms y p95 de 30,3 ms en la condición normal) quedan cerca de 1 y 2 veces el tic por defecto de Windows (15,6 ms); eso es compatible con que la resolución de 1 ms no estuviera vigente, pero no se comprobó. Si cada Draw tarda unos 31 ms durante el congelamiento, el ritmo de Draw no puede pasar de unos 32/s.
3. **Las cifras agregadas esconden esa caída.** El simulador programa los Draw en tiempos absolutos (`siguiente = (f+1)/fps`) y, cuando va atrasado, los encadena sin dormir para alcanzar el horario. Por eso el plugin informa 60 Draw/s, la duración total es la misma en las tres condiciones (22,2 s) y el p50 de espera no cambia: los Draw lentos son menos de la mitad de los 900 de la ventana de 15 s. E6.2 no registra la duración de cada Draw, pero la ráfaga de recuperación deja una huella en la bitácora: los Draw encadenados llegan a menos de 11,6 ms del anterior y su captura se solapa con la previa. Con congelamiento, el 49,8–55,6 % de los Draw tuvo captura solapada (solape medio de 314–338 muestras), frente al 17,8–25,6 % (157–186 muestras) sin él, y el p5 del intervalo bajó a 1,0–1,6 ms. AIMP real no recupera cuadros, así que vería la caída. Esto se discute en la lección L3.
4. **El veredicto "revisar" (crash, repetición 1) es un falso positivo del simulador.** La heurística de `simulador.cpp` marca SOSPECHOSO si la captura final tiene menos del 5 % de píxeles no negros. Tras el reinicio, el preset siguiente estaba en negro en ese instante (0,0 %), pero la imagen cambiaba (diferencia 0,337) y la bitácora no registra ninguna falla adicional.
5. **La lista negra se equivoca de culpable en todas las fallas inyectadas.** En las 6 corridas con falla se anotó el preset que estaba activo, inocente por construcción:
   - crash: `Geiss - Color Pox (Acid Impression Mix)`, `Rovastar - Future Speakers` y `Rovastar & Idiot24-7 - Balk Acid`;
   - congelamiento: `Aderrasi - Candy Avian`, un preset propio (`projectK - Ambient - Respiracion Polar`) y `Rovastar - Halcyon Dreams 3`.

   Como la lista compara nombres de archivo en minúsculas (`nombre_preset`), una sola línea quitó hasta **3 archivos**: el corpus clásico tiene 1910 archivos pero solo 1283 nombres distintos (`auditoria.json`).

## 6.6 Lecciones de ingeniería

**L1. Que un build "pasó" no prueba que el binario sea el correcto.** El `build_log.txt` del repositorio termina en `LISTO: build\Release\aimp_projectK.dll`, pero es de una compilación anterior: unas 22,5 h más viejo que el DLL, y cita una advertencia de una línea de código que ya cambió (Tabla 6.2). En un proyecto donde el parche de una dependencia vive fuera del árbol (`patches/`), hay tres formas de que lo que se prueba no sea lo que se escribió:

- se aplicó un parche y se compiló otro;
- se instaló un DLL viejo;
- se confió en una bitácora vieja.

La verificación barata que se usó aquí tiene cuatro pasos: comparar el hash del binario compilado con el instalado, comprobar que ninguna fuente es más nueva que el binario, buscar cadenas de la fuente actual en el binario y comparar el parche con `git diff` de la dependencia. Es la misma preocupación de Thompson [36] y de las compilaciones reproducibles [37], en pequeño.

**L2. Los documentos de plan tienen errores; hay que contrastarlos con el código.** El propio plan corrigió citas de línea de informes previos que "no coincidían con el código". La revisión adversarial encontró cinco errores técnicos más:

- la FFT lee las 480 muestras **más viejas** del anillo, no las más nuevas;
- D2 estaba mal planteado;
- la función `projectm_pcm_get_…` no existe;
- el doble PBO **añade** un cuadro de latencia en vez de quitarlo;
- la "propiedad 11" del crossfade era ambigua.

Al menos uno, el de los PBO, habría empeorado la sincronía, que es el objetivo del proyecto. La práctica que funcionó fue un segundo análisis independiente que solo acepta afirmaciones con archivo y línea.

**L3. Cada banco de pruebas tiene un sesgo; hay que nombrarlo.** Este proyecto tiene tres instrumentos, y cada uno mide algo distinto de AIMP real:

- *El simulador con audio continuo ocultó D1.* El plan lo dice explícitamente: generaba capturas contiguas y "no muestra D1". Hoy el modo por defecto toma la captura "del tiempo real", con huecos como AIMP, y `--continuo` es opcional.
- *El simulador recupera los Draw atrasados* (6.5, punto 3). Las tasas medias y la duración total no sirven para detectar bloqueos. Hace falta la distribución por Draw. El mismo sesgo infla la "cobertura estimada" del plugin, que no descuenta el solape entre capturas.
- *El probador alimenta 735 muestras contiguas por cuadro con un reloj fijo de 60 fps* (`probador.cpp`). Eso no reproduce la cobertura del 71–74 % ni el ritmo irregular de Draw. Su métrica de "reacción" es la mejor de dos correlaciones entre la imagen y el `bass` **de projectM**. Mide si la imagen sigue al detector de projectM, no si sigue a los beats reales. Es circular respecto de la verdad musical.
- *Un solo tempo de prueba (124 BPM) como criterio de aceptación* (`validar.py`: reacción ≥ 0,35) invita a optimizar para el criterio [Goodhart]. Los 96 presets propios lo pasan (96/96 en la validación final), pero no hay evidencia de su comportamiento con otros tempos o con música real.
- *Mediciones concurrentes.* E6.2 corrió con al menos cuatro experimentos ajenos en paralelo. El intervalo entre Draw tuvo p95 de unos 30 ms incluso en la condición normal, el doble del periodo nominal.

**L4. Hay que aislar las fallas del anfitrión en capas, y saber qué capa cubre qué.** Las capas de projectK son cinco:

1. SEH alrededor de las llamadas principales a projectM (9 sitios, no todas: 6.3.7);
2. un hilo propio con espera acotada;
3. un vigilante que detecta congelamientos;
4. abandono del hilo con el DLL fijado;
5. un tope de reintentos (`max_crashes=5`) antes de rendirse y mostrar un mensaje.

E6.2 confirma las capas 1–4 con fallas inyectadas en un sitio protegido. Lo que no cubren: las más de 20 llamadas a projectM fuera de `protegido()`, el desbordamiento de pila (excluido a propósito del filtro), la corrupción de memoria que no salta en el momento, y un controlador que tumbe el proceso. Abandonar un hilo además filtra su contexto GL y su memoria: es una decisión consciente de "preferir fugas a cuelgues".

**L5. Atribuir la culpa es más difícil que atrapar la falla.** La lista negra culpa al preset activo, y en E6.2 se equivocó 6 de 6 veces, porque las fallas eran inyectadas. Con fallas reales del controlador, como un tropiezo de la GPU o un reinicio TDR, ocurriría lo mismo. Al ir por nombre, cada error se multiplica por el número de copias del preset. Mitigaciones baratas:

- anotar la causa con un contador y exigir dos fallas antes de vetar;
- vetar por ruta y no por nombre;
- no escribir en la lista negra cuando la falla es inyectada.

Por ahora, la lista es un archivo de texto que el usuario puede editar (README).

> **Actualización.** Tras este artículo se corrigieron L4 y L5. Ahora una red SEH exterior cubre todo el hilo de render, la recuperación está protegida y es idempotente, y la culpa recae en el preset que se cargaba o se dibujaba (con aviso antes de cargar, fase publicada y soft cut). La lista negra usa claves relativas y exige dos fallas, salvo un congelamiento al cargar, y no anota las fallas inyectadas. Detalles y verificación (23/23) en la adenda §1.9 del artículo 1. Una lección adicional de ese trabajo: las dos revisiones independientes encontraron 18 defectos en las correcciones mismas, entre ellos dos que podían cerrar AIMP. **Un arreglo de robustez también se revisa.**

**L6. Un ajuste que no hace nada es un defecto de interfaz.** `beat_sensitivity` aparecía en la configuración y projectM lo guardaba sin usarlo nunca (D4). El parche lo hace efectivo con `x = 1 + (x−1)·s` y un tope de 4, pero con un efecto secundario que la revisión detectó: también cambia `vol` y, con él, el disparo del corte duro.

**L7. Pasar las métricas no es lo mismo que ser aceptado.** La primera versión de los presets propios, figurativa, con escenas y objetos, fue rechazada por el usuario porque "se veía demasiado IA", y se rehízo en clave abstracta. Ninguna métrica automática (brillo, movimiento, reacción) codifica ese juicio. Es un argumento directo a favor del estudio con usuarios (6.7).

**L8. Lo que el plan promete y lo que el código hace se separan con el tiempo.** Tres de los defectos D1–D10 siguen abiertos (D6, D9, D10) y la fase 3 no existe (Tabla 6.3). La única forma fiable de saber el estado fue comprobarlo en el código. Por eso E6.1 lo hace con un script que se puede repetir.

## 6.7 Trabajo futuro

**F1. Probar con música real anotada.** Hay que alimentar al simulador (o a un anfitrión instrumentado) con el audio de conjuntos con anotaciones públicas: Ballroom [21], SMC [22], GTZAN con las anotaciones de [25], y el Harmonix Set [23], del que se distribuyen las anotaciones. Se registra `bass` por cuadro (`debug_audio=2` ya escribe `niveles.csv`) y se mide:

- (a) la medida F de los "golpes" que dispara un preset tipo `above(bass, bass_att·1,25)` contra los beats anotados, con `mir_eval` [20] y su tolerancia de ±70 ms;
- (b) el desfase medio y su dispersión, por correlación cruzada entre la envolvente de `bass` y un tren de impulsos en los beats;
- (c) el efecto de la cobertura incompleta, comparando las capturas "en tiempo real" con `--continuo`.

Así la métrica de reacción dejaría de ser circular (L3).

**F2. Una métrica perceptual de sincronía.** Hay que medir la latencia de extremo a extremo en hardware: un fotodiodo sobre la pantalla y un micrófono o una toma de la salida de audio, con una pista de clics y un preset que destelle con `bass`. Después se expresa el desfase dentro de la ventana asimétrica de [27, 28], no en milisegundos absolutos: "dentro de la zona no detectable" frente a "detectable, pero aceptable". El valor por defecto de `audio_delay_ms` debería salir de esa medición, no de una recomendación genérica para Bluetooth.

**F3. Un estudio con usuarios.** Tendría tres partes:

- (a) comparación por pares, a ciegas, del plugin `aimp_projectM` original contra projectK con las mismas pistas;
- (b) la misma pista con desfases controlados (por ejemplo, de −200 a +200 ms en pasos de 40 ms), para estimar el punto de simultaneidad subjetiva con este tipo de contenido abstracto;
- (c) una valoración estética de los presets propios frente a los clásicos y frente a la versión figurativa rechazada (L7).

La evaluación con usuarios es uno de los ejes con que [9] clasifica los trabajos del área.

**F4. Detección explícita de tempo para los presets.** Esta es la versión mínima que recomendó la revisión: *onset* de graves con un filtro pasa-bajos en el dominio del tiempo, tempo por autocorrelación, una PLL y la fase del beat. Se expondría a los presets como variables nuevas, por ejemplo `beat_phase` y `bpm`, mediante un parche. Antes hay dos requisitos:

- medir la cobertura en AIMP real, descontando el solape. Si se parece al 64–65 % del simulador, conviene evaluar la captura *loopback* de WASAPI;
- aplicar el mismo `audio_delay_ms` al detector y a projectM.

Los presets que usen las variables nuevas dejarían de ser compatibles con MilkDrop; habría que marcarlos.

**F5. Aislamiento por proceso.** El render iría en un proceso hijo que comparte la imagen por memoria compartida, como en [33]. Cubriría el desbordamiento de pila, la corrupción de memoria y los controladores que tumban el proceso (L4). El costo sería una copia más por cuadro y la gestión del proceso.

**F6. Procedencia automática y fallas reales.** Hay que regenerar `build_log.txt` en cada compilación y guardar junto al DLL el hash del parche y del binario (L1). También hay que cerrar D6, D9 y D10 (la atribución de culpas de L5 ya se corrigió: §1.9).

## 6.8 Limitaciones y amenazas a la validez

- **No se usó AIMP real.** E6.2 usa el simulador. Su núcleo devuelve `E_NOINTERFACE` a casi todo y su ritmo de Draw recupera los atrasos (6.5). No se midieron ni la cobertura real, ni el ritmo de Draw de AIMP, ni la latencia de la salida de audio.
- **Hubo carga concurrente.** Otros experimentos de la serie corrían en paralelo (6.2). Los tiempos de la Tabla 6.4 son cotas bajo carga y no deben compararse con los de otros artículos sin tenerlo en cuenta.
- **Las fallas son sintéticas.** Las fallas inyectadas ocurren en código propio (`motor.cpp:524-526`), no dentro del controlador de video ni de projectM. Una falla real dentro del controlador puede dejar el contexto GL en un estado que la prueba no reproduce.
- **No se midió latencia ni percepción.** No hay mediciones de latencia ni datos perceptuales. Las afirmaciones de 6.3.6 vienen de la literatura, con la extrapolación ya señalada.
- **La auditoría por patrones es frágil.** E6.1 decide el estado de D1–D10 con expresiones regulares. Una refactorización podría dar falsos positivos o negativos; la regla de D1/D2, por ejemplo, busca en parte un comentario ("Elegir UNA captura"). Las reglas están en el script, para revisarlas. El revisor sí confirmó a mano D6 (`plugin.cpp:130`), D9 (`ajustes.cpp` no lee `preset_duration_modifier`) y D10 (`motor.cpp:386`).
- **El conteo de solape es una heurística.** `medicion.cpp` declara solapada una captura si su correlación con un tramo de la anterior supera 0,995. Con la señal sintética y periódica del simulador puede haber coincidencias espurias; por eso la cobertura corregida es una estimación, y lo robusto es la diferencia entre condiciones.
- **Repetición parcial.** El revisor repitió E6.2 una sola vez por condición. Supervivencia, crash atrapado, congelamiento detectado (10 015 ms) y p95 de espera con congelamiento (31,7 ms) se reprodujeron; el p95 de espera en la condición normal salió en 5,7 ms, fuera del rango 3,0–3,4 ms de la Tabla 6.4, lo que confirma que los tiempos absolutos dependen de la carga. La lista negra volvió a culpar a presets inocentes (`Unchained - Beat Demo 1-0`, 3 archivos omitidos; `Rovastar & Geiss - Octotrip`, 2 archivos).
- **La revisión bibliográfica es limitada.** Se basa en fuentes confirmadas por búsqueda y en conocimiento previo. La Tabla 6.1 no compara la robustez de los otros visualizadores porque no se midió.

## 6.9 Conclusiones

projectK hereda de MilkDrop y projectM un modelo visual maduro, y su aporte está en otro lado: en el **aislamiento de las fallas del anfitrión**, que E6.2 confirma (9/9 corridas sin caída, más 3/3 en la repetición; crashes atrapados, congelamientos detectados en 10 s y una espera por Draw acotada en unos 32 ms), con una salvedad: el SEH cubre 9 sitios y no todas las llamadas a projectM, y en arreglos concretos al envío de audio (6 de 10 defectos resueltos). Las lecciones principales son metodológicas. Hay que verificar el binario y no la bitácora. Hay que contrastar los planes con el código. Hay que nombrar el sesgo de cada banco de pruebas: el simulador que recupera Draw, el probador circular, el criterio de un solo tempo. Y no hay que confundir "pasa las métricas" con "le gusta a quien lo usa". El paso siguiente con más valor es medir contra música real anotada y contra la percepción humana (F1–F3), antes de construir un detector de ritmo (F4).

## Referencias

[1] "MilkDrop". Wikipedia (consultado en diciembre de 2026). https://en.wikipedia.org/wiki/MilkDrop
[2] R. Geiss. *Geisswerks: MilkDrop*. https://geisswerks.com/milkdrop ; código 2.25c: https://sourceforge.net/projects/milkdrop2/files
[3] "Advanced Visualization Studio". Wikipedia; repositorio comunitario `vis_avs` (BSD-3): https://github.com/grandchild/vis_avs
[4] projectM Team. *projectM: cross-platform Milkdrop-compatible music visualizer*, v4.1.8, LGPL 2.1. https://github.com/projectM-visualizer/projectm
[5] *foo_vis_projectM*, componente de foobar2000 (LGPL 2.1). https://www.foobar2000.org/components/view/foo_vis_projectM ; código: https://github.com/djdron/foo_vis_projectM
[6] *foo_vis_milk2: MilkDrop 2 Visualisation*, componente de foobar2000. https://www.foobar2000.org/components/view/foo_vis_milk2
[7] J. Berg. *Butterchurn: a WebGL implementation of the Milkdrop Visualizer*, MIT. https://github.com/jberg/butterchurn
[8] MilkDrop2077. *MilkDrop3*. https://github.com/milkdrop2077/MilkDrop3
[9] H. B. Lima, C. G. R. dos Santos, B. S. Meiguins. "A Survey of Music Visualization Techniques". *ACM Computing Surveys* 54(7), art. 143, 2022 (en línea desde 2021). doi:10.1145/3461835
[10] J. Foote. "Visualizing music and audio using self-similarity". *Proc. ACM Multimedia*, 1999.
[11] E. D. Scheirer. "Tempo and beat analysis of acoustic musical signals". *J. Acoust. Soc. Am.* 103(1):588–601, 1998.
[12] J. P. Bello, L. Daudet, S. Abdallah, C. Duxbury, M. Davies, M. B. Sandler. "A tutorial on onset detection in music signals". *IEEE Trans. Speech and Audio Processing* 13(5):1035–1047, 2005.
[13] S. Böck, G. Widmer. "Maximum filter vibrato suppression for onset detection". *Proc. DAFx*, 2013.
[14] D. P. W. Ellis. "Beat tracking by dynamic programming". *J. New Music Research* 36(1):51–60, 2007.
[15] S. Dixon. "Evaluation of the audio beat tracking system BeatRoot". *J. New Music Research* 36(1):39–50, 2007.
[16] S. Böck, F. Krebs, G. Widmer. "Joint beat and downbeat tracking with recurrent neural networks". *Proc. ISMIR*, 2016.
[17] S. Böck, F. Korzeniowski, J. Schlüter, F. Krebs, G. Widmer. "madmom: a new Python audio and music signal processing library". *Proc. ACM Multimedia*, 2016.
[18] B. McFee et al. "librosa: Audio and music signal analysis in Python". *Proc. SciPy*, 2015.
[19] M. E. P. Davies, N. Degara, M. D. Plumbley. "Evaluation methods for musical audio beat tracking algorithms". Informe técnico C4DM-TR-09-06, Queen Mary University of London, 2009.
[20] C. Raffel et al. "mir_eval: a transparent implementation of common MIR metrics". *Proc. ISMIR*, 2014.
[21] F. Gouyon, A. Klapuri, S. Dixon, M. Alonso, G. Tzanetakis, C. Uhle, P. Cano. "An experimental comparison of audio tempo induction algorithms". *IEEE Trans. Audio, Speech, and Language Processing* 14(5):1832–1844, 2006.
[22] A. Holzapfel, M. E. P. Davies, J. R. Zapata, J. L. Oliveira, F. Gouyon. "Selective sampling for beat tracking evaluation". *IEEE Trans. Audio, Speech, and Language Processing* 20(9):2539–2548, 2012.
[23] O. Nieto, M. McCallum, M. E. P. Davies, A. Robertson, A. Stark, E. Egozy. "The Harmonix Set: Beats, downbeats, and functional segment annotations of Western popular music". *Proc. ISMIR*, 565–572, 2019.
[24] G. Tzanetakis, P. Cook. "Musical genre classification of audio signals". *IEEE Trans. Speech and Audio Processing* 10(5):293–302, 2002.
[25] U. Marchand, G. Peeters. "Swing ratio estimation". *Proc. DAFx*, 2015.
[26] N. F. Dixon, L. Spitz. "The detection of auditory visual desynchrony". *Perception* 9(6):719–721, 1980.
[27] ITU-R. *Recommendation BT.1359-1: Relative timing of sound and vision for broadcasting*, 1998.
[28] J. Vroomen, M. Keetels. "Perception of intersensory synchrony: a tutorial review". *Attention, Perception, & Psychophysics* 72(4):871–884, 2010.
[29] M. Pietrek. "A crash course on the depths of Win32 structured exception handling". *Microsoft Systems Journal*, enero de 1997.
[30] M. M. Swift, B. N. Bershad, H. M. Levy. "Improving the reliability of commodity operating systems". *Proc. SOSP*, 2003.
[31] G. Candea, A. Fox. "Crash-only software". *Proc. HotOS IX*, 2003.
[32] J. Armstrong. *Making reliable distributed systems in the presence of software errors*. Tesis doctoral, KTH, 2003.
[33] C. Reis, S. D. Gribble. "Isolating web programs in modern browser architectures". *Proc. EuroSys*, 2009.
[34] K. Perlin. "An image synthesizer". *Proc. SIGGRAPH*, 1985.
[35] D. S. Ebert, F. K. Musgrave, D. Peachey, K. Perlin, S. Worley. *Texturing and Modeling: A Procedural Approach*, 3.ª ed. Morgan Kaufmann, 2003.
[36] K. Thompson. "Reflections on trusting trust". *Communications of the ACM* 27(8):761–763, 1984.
[37] C. Lamb, S. Zacchiroli. "Reproducible builds: Increasing the integrity of software supply chains". *IEEE Software* 39(2):62–70, 2022.

[Goodhart] Se usa en el sentido coloquial de la "ley de Goodhart": cuando una medida se vuelve objetivo, deja de ser una buena medida. No se cita una fuente primaria concreta.

---

*Archivos de este artículo:* `investigacion/e6_relacionado/` (`auditoria_binario.py`, `auditoria.json`, `aislamiento_fallas.py`, `aislamiento.csv`, `resumir_bitacoras.py`, `aislamiento_bitacoras.csv`, `cobertura_con_solape.py`, `cobertura_con_solape.csv`, `figura_aislamiento.py`; repetición del revisor: `aislamiento_revision.csv`, `aislamiento_bitacoras_revision.csv`) y `docs/articulos/figuras/06_espera_draw.png`.
