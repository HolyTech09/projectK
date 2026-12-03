# 4. Banco de pruebas automático de presets: métricas, caracterización de 1910 presets clásicos y validez de la métrica de reacción

**Resumen.** projectK incluye un banco de pruebas sin AIMP (`test/probador.cpp` + `herramientas/validar.py`) que carga cada preset `.milk` en libprojectM 4.1.8 con un reloj simulado, lo alimenta con dos señales sintéticas (un patrón de batería a 124 BPM y unos acordes suaves) y mide siete números por señal: brillo, fracción con imagen, fracción quemada en blanco, colorido, movimiento, reacción a los graves y milisegundos por cuadro. Este artículo define cada métrica de manera formal, corre el banco sobre los 1910 presets clásicos que trae el plugin de projectM para AIMP y lo compara con los 96 presets propios. Además mide qué tan repetible es y pone a prueba la métrica de reacción con fallas inyectadas y con una revisión visual. Hallazgos: (i) 1902 de los 1910 presets (99,6 %) cargan y se dibujan. Los 8 restantes fallan al cargar con una excepción que el banco atrapa sin caerse, y ninguno produjo mensajes de error de shader. (ii) Solo **724/1910 (37,9 %)** cumplen todos los criterios, contra 96/96 de los propios. El criterio que más filtra es `reaccion ≥ 0.35`: falla el 45,4 % de los que cargan y es la **única** falla en 564 casos. Sin ese criterio pasarían 1288. (iii) `reaccion` es casi independiente de las demás métricas (|ρ de Spearman| ≤ 0,08). (iv) Las métricas **no son deterministas** en general, porque projectM siembra con el reloj las texturas de ruido, `rand()` y `rand_frame`. Entre dos corridas, `reaccion` cambia hasta 0,16 y el veredicto cambia en 3 de 58 presets. En los presets sin aleatoriedad los resultados son idénticos bit a bit. (v) Al subir la resolución a 640×360, 13 de los 96 presets propios pasan de aprobar a reprobar, casi todos por `con_imagen` en presets hechos de líneas finas. (vi) Un preset **sordo** que pulsa a 124 BPM sin leer el audio alcanza `reaccion = 0,435` y aprueba en 3 de 24 combinaciones de fase y tempo, así que la métrica admite falsos positivos. La correlación con la señal «calma» los distingue: ninguno de esos presets sordos supera 0,061, mientras que el mínimo de los propios es 0,40. (vii) En una ocasión, de unos 50 procesos lanzados, el probador **murió a mitad de un lote**, y `validar.py` informó «9/22 pasan» sin avisar que faltaban 517 presets.

---

## 4.1 Introducción

El objetivo número uno de projectK es no tumbar ni colgar AIMP. El segundo es que la imagen siga a la música. Ninguno de los dos se puede revisar a ojo sobre cientos de presets. Por eso el proyecto tiene un banco de pruebas que dibuja cada preset (formato `.milk` de MilkDrop [9]) con projectM real [8], fuera de pantalla, y lo califica con números. Ese banco se usó para iterar los 96 presets propios (`herramientas/GUIA_PRESETS.md`, paso 3). Este artículo responde cuatro preguntas:

1. ¿Qué mide exactamente cada métrica? (definición formal, §4.2)
2. ¿Cómo se distribuyen esas métricas en una población grande y ajena al proyecto, los 1910 presets clásicos? ¿Qué filtra cada criterio? (§4.4)
3. ¿Son repetibles las mediciones? (§4.5)
4. ¿La métrica `reaccion` mide de verdad la sincronía, es decir, que la imagen responde al audio? (§4.6)

## 4.2 El banco de pruebas

### 4.2.1 Arquitectura

`probador.exe` (compilado en `build/`, sin cambios para este estudio) crea una ventana oculta con un contexto OpenGL 3.3 Core y dibuja en un *framebuffer* de 320×180 RGBA8. El framebuffer destino lo elige el parche `projectm_target_fbo`. Por cada preset hace lo siguiente:

- crea una **instancia nueva** de projectM, para que ningún preset herede texturas ni variables q del anterior, con malla de 48×32, 60 fps, el preset bloqueado y sin cortes automáticos;
- carga el preset dentro de `__try/__except` (SEH [10]) y registra la llamada de «cambio de preset fallido»;
- corre la señal **ritmo** durante *S* = 6 s y, **sobre la misma instancia**, la señal **calma** durante otros 6 s (de *t* = 6 a 12 s). Cada `render_frame` va protegido con SEH;
- fija el reloj de projectM con el parche `projectm_projectk_reloj`, de modo que `time` avanza exactamente 1/60 s por cuadro, sin depender de la velocidad real;
- lee los niveles de graves que projectM calculó en ese cuadro con el parche `projectm_projectk_get_levels` (`bass`, relativo al promedio reciente, con la sensibilidad aplicada y limitado a [0, 4]).

`validar.py` ejecuta el probador sobre una carpeta, toma de su salida estándar los mensajes de error de projectM (que aparecen *antes* de la línea `[i/n] preset: estado`), aplica los criterios y escribe `resultados.jsonl` y una hoja de miniaturas.

### 4.2.2 Señales de prueba

Ambas se generan a 44,1 kHz, con 735 muestras por cuadro, en estéreo con R = 0,95·L.

- **ritmo** (`probador.cpp:38`): 124 BPM (un tiempo = 483,9 ms). Bombo en cada tiempo: un seno que baja de 138 a 48 Hz con caída de 110 ms y amplitud 0,8. Tarola de ruido en los tiempos 2 y 4 (caída de 70 ms, amplitud 0,35). Hi-hat de ruido en corcheas. Bajo senoidal cuya raíz cambia cada compás (55; 43,65; 49; 41,2 Hz). Acorde con los armónicos 4, 5 y 6 de la raíz.
- **calma** (`probador.cpp:52`): tríada sobre 220 Hz (×1; ×1,25; ×1,5; ×0,5) con vibrato de 5 Hz (±0,3 %) y una envolvente de amplitud 0,25 ± 0,2 con periodo de 6 s. No tiene batería.

### 4.2.3 Definición formal de las métricas

Sean *N* = *W*·*H* = 57 600 píxeles. Sea 𝒯 el conjunto de cuadros medidos, que se descartan durante el primer segundo de arranque: *f* = 60…359, |𝒯| = 300 con *S* = 6. Sean (*R*, *G*, *B*)ᵢ,ₜ ∈ [0, 255] los valores leídos con `glReadPixels`, y ℓᵢ,ₜ = (0,2126 *R* + 0,7152 *G* + 0,0722 *B*)/255 (coeficientes de BT.709 [12] aplicados a valores **con gamma**, no a luminancia lineal).

| Métrica | Definición (promedio sobre *t* ∈ 𝒯 salvo que se indique) | Lectura |
|---|---|---|
| `brillo` | *L*ₜ = (1/*N*) Σᵢ ℓᵢ,ₜ | luminancia media del cuadro |
| `con_imagen` | (1/*N*) · #{*i* : ℓᵢ,ₜ > 0,06} | fracción de pantalla que no es negro |
| `quemado` | (1/*N*) · #{*i* : *R*, *G*, *B* > 245} | fracción saturada en blanco |
| `colorido` | (1/*N*) Σᵢ (max(*R*,*G*,*B*) − min(*R*,*G*,*B*))/255 | croma aproximada sin normalizar; **no** es la métrica perceptual de Hasler y Süsstrunk [13] |
| `movimiento` | *m*ₜ = (1/*N*) Σᵢ (\|Δ*R*\| + \|Δ*G*\| + \|Δ*B*\|)/765, con Δ entre cuadros consecutivos | cambio medio por píxel y por cuadro |
| `reaccion` | max(ρ(*m*ₜ, *b*ₜ), ρ(*L*ₜ, *b*ₜ)), con ρ = correlación de Pearson con desfase 0 sobre los 299 pares *t* = 61…359 | qué tanto la imagen cambia o se ilumina cuando suben los graves |
| `ms` | promedio de lo que tardan `render_frame` + `glReadPixels` (QueryPerformanceCounter) | costo por cuadro, incluida la sincronización con la GPU |

Aquí *b*ₜ es el `bass` relativo de projectM después de procesar el audio del cuadro *t*. Tres consecuencias se siguen directamente del código. (a) `reaccion` toma la **mejor** de dos correlaciones, lo que la sesga hacia arriba cuando no hay relación real. (b) Solo considera desfase 0, así que una respuesta que llega uno o dos cuadros tarde (por ejemplo, si el preset usa `bass_att`, que viene suavizado) se penaliza. (c) `calma` hereda el *feedback* y la normalización de graves que dejó `ritmo`, porque corre en la misma instancia.

### 4.2.4 Criterios de aceptación (`validar.py:23`)

| # | Criterio | Para qué sirve |
|---|---|---|
| C0 | estado `ok` y ningún mensaje de error de shader o ecuación | el preset no se ve roto ni cae a un shader por omisión |
| C1 | ritmo.`con_imagen` ≥ 0,25 | descarta pantallas casi negras |
| C2–C3 | 0,06 ≤ ritmo.`brillo` ≤ 0,75 | ni oscuro ni lavado |
| C4 | ritmo.`quemado` ≤ 0,20 | sin destellos de pantalla completa en blanco (incómodos y potencialmente fotosensibles, ver ITU-R BT.1702 [14]) |
| C5 | ritmo.`movimiento` ≥ 0,004 | la imagen no está congelada |
| C6 | ritmo.`reaccion` ≥ 0,35 | la imagen sigue a los golpes de graves |
| C7 | calma.`con_imagen` ≥ 0,15 | en partes tranquilas sigue habiendo imagen |
| C8 | ritmo.`ms` ≤ 4 a 320×180 | holgura frente a los 16,7 ms de un cuadro a 60 fps a resoluciones reales |

Los umbrales son **heurísticos**: los fijó el autor mientras iteraba los presets propios, no salen de un estudio perceptual. Este artículo no los justifica *a priori*. Lo que hace es medir qué seleccionan (§4.4) y qué tan estables son (§4.5).

## 4.3 Método

Equipo: Windows 11, AMD Ryzen 7 3700X, NVIDIA GeForce GTX 1650. Se usaron los binarios ya compilados (`build/probador.exe`, `herramientas/validar.py`) sin modificarlos. Todos los scripts están en [`investigacion/e4_probador/`](../../investigacion/e4_probador/) y se ejecutan desde la raíz del repositorio. Los procesos del probador se lanzaron siempre **en serie**, nunca dos a la vez. Aun así, la máquina estaba compartida con otros procesos ajenos a este estudio (§4.5.3).

| Experimento | Comando | Salida (en `investigacion/e4_probador/`) |
|---|---|---|
| E1 Población clásica + propios ×2 + repetibilidad + resolución + duración | `python investigacion/e4_probador/correr_experimentos.py <tmp>` | `bitacora_corrida.txt`, `muestra_repe.txt` |
| E1b Completar el lote interrumpido | `python investigacion/e4_probador/completar.py <tmp>` | `caidas_proceso.json` |
| Análisis | `python investigacion/e4_probador/analizar.py <tmp> <val_final_abs/resultados.jsonl>` | `clasicos.csv`, `propios.csv`, `resumen.json` |
| Cifras derivadas (única falla, sensibilidad de C6, copias por md5, etc.) | `python investigacion/e4_probador/cifras_derivadas.py` | `cifras_derivadas.json` |
| E2 Inyección de fallas | `python investigacion/e4_probador/inyeccion_fallas.py <tmp>` | `inyeccion_fallas.csv` |
| E3 Preset sordo al tempo | `python investigacion/e4_probador/pulso_sordo_fase.py <tmp>` | `pulso_sordo_fase.csv` |
| E4 Selección por cuantiles + barrido de fase | `python investigacion/e4_probador/seleccionar.py` (desde su carpeta); `python investigacion/e4_probador/barrido_fase.py investigacion/e4_probador/seleccion_reaccion.txt <tmp>/barrido`; `python investigacion/e4_probador/analizar_barrido.py <tmp>/barrido` | `seleccion_reaccion.csv`, `barrido.csv`, `barrido_resumen.csv` |
| Figuras | `python investigacion/e4_probador/figuras.py <tmp>/barrido` | `docs/articulos/figuras/fig04_*.png` |

*Notas de reproducibilidad.* `correr_experimentos.py` escribe `bitacora.txt` y `muestra_repe.txt` en `<tmp>`; los archivos de `investigacion/e4_probador/` son copias de ellos. `completar.py` escribe `caidas_proceso.json` en `<tmp>` (copiado igual). Las dos repeticiones del lote `milkdrop_104` mencionadas en §4.4.1 se lanzaron a mano (`build/probador.exe <salida.jsonl> <texturas> <presets>/milkdrop_104 --miniaturas <dir>`, cortadas por tiempo) y **no tienen script**; sus salidas (`<tmp>/caida/`) no se versionan. Revisión independiente: `analizar.py` volvió a ejecutarse sobre las mismas salidas y produjo `resumen.json`, `clasicos.csv` y `propios.csv` idénticos byte a byte; `pulso_sordo_fase.py` se volvió a correr y dio un CSV idéntico; y `validar.py presets_projectK` se volvió a correr en otra sesión (§4.5.2).

La población clásica está en `%ProgramFiles%\AIMP\Plugins\aimp_projectM\presets`: 1910 archivos repartidos en 5 subcarpetas (`milkdrop` 638, `milkdrop_104` 539, `milkdrop_200` 401, `projectM` 294, `yin` 38). Hay copias entre subcarpetas: el contenido (md5) solo tiene **1660** archivos distintos y los nombres solo **1289**. Las tablas se dan por archivo. Contar una sola copia de cada contenido cambia las proporciones en ≤ 1,5 puntos (`resumen.json → clasicos_contenido_unico`). Por ejemplo, la tasa de aprobación pasa de 37,9 % a 36,7 %.

## 4.4 Resultados: caracterización de la población

### 4.4.1 Carga y robustez

| Resultado | Clásicos (1910) | Propios (96) |
|---|---|---|
| `ok` | 1902 | 96 |
| `no_carga` (excepción atrapada, «Unknown exception») | 8 (6 contenidos distintos) | 0 |
| `crash_carga` / `crash_render` (SEH) | 0 / 0 | 0 / 0 |
| Mensajes de error de shader o ecuación | 0 en 1586 archivos con salida capturada (ver nota) | 0 |
| Muerte del proceso a mitad de lote | 1 vez (ver texto) | 0 |

Los 8 que no cargan son *Invade My Mind* y *Starover (Semicolon Mix)* (dos copias cada uno), *blackhole bass*, *Zylot - String* y dos de *Studio Music and Redi Jedi*. En la inyección de fallas (§4.6.1), los errores de sintaxis en ecuaciones producen justo este síntoma (`no_carga: Unknown exception`), así que lo más probable es que estos presets tengan ecuaciones que el analizador de projectM rechaza. No se confirmó preset por preset.

**Muerte del proceso.** En el lote `milkdrop_104`, el probador terminó después del preset 22 («Aderrasi - Potion of Spirits»). `validar.py` salió con código 1, imprimió «9/22 pasan» y no dio **ningún aviso** de que faltaban 517 presets. El código de salida del probador no se registró, porque `validar.py` no lo guarda. La caída no se reprodujo en dos corridas más del mismo lote en el mismo orden (llegaron a 108 y 215 presets antes de cortarlas por tiempo) ni al completar los 517 restantes en 7 procesos (`completar.py`, `caidas_proceso.json` vacío). En total se lanzaron unos 50 procesos del probador y hubo **1 muerte, no reproducible**. Que SEH no la atrapara indica que la terminación vino de fuera del hilo protegido (por ejemplo, del controlador o del entorno) o de algo que SEH no intercepta. Con los datos disponibles no se puede saber cuál. *Nota:* las 1586 revisadas son las 1393 que pasaron por `validar.py` más los presets 23–215 de `milkdrop_104`, cuya salida estándar sí quedó en la segunda repetición manual y no contiene ninguna línea ajena al formato `[i/n] preset: estado`. `completar.py` no guarda la salida estándar, así que los 324 presets de `milkdrop_104` posteriores al nº 215 no se revisaron en busca de mensajes de shader.

### 4.4.2 Distribución de las métricas

**Tabla 4.1.** Percentiles p5 / p50 / p95 con la señal ritmo (y dos métricas de calma). Clásicos con estado `ok` (*n* = 1902) contra propios (*n* = 96). Fuente: `resumen.json → dist`.

| Métrica | Clásicos p5 | p50 | p95 | Propios p5 | p50 | p95 |
|---|---|---|---|---|---|---|
| brillo | 0,018 | 0,240 | 0,756 | 0,084 | 0,181 | 0,323 |
| con_imagen | 0,054 | 0,851 | 1,000 | 0,360 | 0,637 | 0,931 |
| quemado | 0,000 | 0,000 | 0,217 | 0,000 | 0,000 | 0,031 |
| colorido | 0,010 | 0,130 | 0,513 | 0,064 | 0,184 | 0,422 |
| movimiento | 0,0027 | 0,0253 | 0,0852 | 0,0121 | 0,0436 | 0,0835 |
| reaccion | −0,001 | 0,406 | 0,858 | 0,440 | 0,673 | 0,847 |
| ms | 0,74 | 1,20 | 3,19 | 0,62 | 1,13 | 1,80 |
| calma.con_imagen | 0,004 | 0,881 | 1,000 | 0,293 | 0,619 | 0,919 |
| calma.reaccion | −0,065 | 0,332 | 0,728 | 0,451 | 0,668 | 0,892 |

![Distribuciones de las métricas](figuras/fig04_1_distribuciones.png)

*Figura 4.1.* Histogramas (fracción de presets por barra) de los clásicos (azul) y los propios (naranja). Las líneas punteadas son los umbrales de aceptación. El eje de `movimiento` es logarítmico y la primera barra agrupa los valores < 10⁻⁴: son 11 presets, todos con movimiento exactamente 0. Aparte, 12 presets dan imagen totalmente negra (`con_imagen` = 0).

En los clásicos, `reaccion` es **bimodal**: hay un pico en torno a 0 (365 presets, el 19,2 %, tienen |r| < 0,1; 113 tienen r ≤ 0) y una meseta ancha entre 0,3 y 0,9. Los propios ocupan una franja estrecha: brillo moderado, nunca pantalla llena (`con_imagen` p95 = 0,93 frente a 1,00) y reacción alta. Esto se explica porque se diseñaron e iteraron justamente contra estos criterios (§4.7).

### 4.4.3 Qué filtra cada criterio

**Tabla 4.2.** Presets que fallan cada criterio, sobre los 1902 que cargan (`resumen.json → falla_criterio`; la columna «única falla», la cuenta sin C6 y la sensibilidad al umbral salen de `cifras_derivadas.json`).

| Criterio | Fallan | % | Única falla del preset |
|---|---|---|---|
| C1 con_imagen ≥ 0,25 | 282 | 14,8 | 3 |
| C2 brillo ≥ 0,06 | 250 | 13,1 | 8 |
| C3 brillo ≤ 0,75 | 96 | 5,0 | 10 |
| C4 quemado ≤ 0,20 | 106 | 5,6 | 21 |
| C5 movimiento ≥ 0,004 | 148 | 7,8 | 13 |
| **C6 reaccion ≥ 0,35** | **864** | **45,4** | **564** |
| C7 calma.con_imagen ≥ 0,15 | 330 | 17,4 | 67 |
| C8 ms ≤ 4 | 47 | 2,5 | 14 |
| **Aprueban todos (C0–C8)** | **724 / 1910** | **37,9** | — |

Número de criterios que falla cada preset (0 a 6): 724, 700, 198, 135, 107, 34, 4. C1, C2 y C7 están muy correlacionados (Spearman brillo~con_imagen = 0,84) y casi siempre fallan juntos en presets oscuros. C6 en cambio es **ortogonal** al resto: |ρ| ≤ 0,08 frente a brillo, imagen, quemado, colorido, movimiento y ms. Es el único criterio que aporta información que las demás métricas no tienen. Sin C6 aprobarían 1288 presets (67,7 %). La tasa varía por subcarpeta: `projectM` 45,6 %, `milkdrop` 41,2 %, `milkdrop_104` 37,3 %, `yin` 31,6 %, `milkdrop_200` 28,4 %.

**Sensibilidad al umbral C6** (clásicos que cargan y tienen `reaccion` ≥ *u*): *u* = 0,20 → 1303; 0,25 → 1204; 0,30 → 1123; **0,35 → 1038**; 0,40 → 959; 0,45 → 886; 0,50 → 765. La curva no tiene ningún codo: no existe un umbral «natural» que separe a los presets reactivos de los que no lo son. Los propios tienen un mínimo de 0,389, y 84/96 superarían incluso *u* = 0,5.

### 4.4.4 Tiempo de render

La mediana es de 1,20 ms por cuadro y el p95 de 3,19 ms. 47 presets superan 4 ms, solo 1 supera 8 ms («shifter - a thousand monkeys_phat_edit (subliminal mix)», 8,61 ms) y ninguno llega a 16,7 ms a 320×180. Los más lentos pertenecen a dos familias: *shifter* (robotopia, tumbling cubes, digi: 7,0–7,9 ms) y *Rovastar - Dark Ritual (Star Of Destiny …)* (5,8–7,9 ms). `ms` no se correlaciona con ninguna otra métrica (|ρ| ≤ 0,16). Velocidad del banco: 638 presets en 963 s, es decir, 1,51 s por preset para 12 s de audio simulado, unas **8 veces más rápido que el tiempo real**. Las cinco llamadas a `validar.py` sobre los clásicos sumaron 2154 s (≈ 36 min, `bitacora_corrida.txt`) para 1393 presets; el tiempo de `completar.py` (517 presets) no se registró, y extrapolando 1,5 s por preset serían ≈ 13 min más (estimación, no medida).

## 4.5 Repetibilidad y determinismo

### 4.5.1 Fuentes de aleatoriedad en projectM

El reloj simulado no basta para que el banco sea determinista. El código fuente de projectM 4.1.8 incluido en `deps/` (ya con el parche de projectK aplicado; los números de línea se refieren a esa copia) tiene al menos cuatro semillas que no se pueden controlar desde la API: `srand(time(nullptr))` al crear la instancia (`ProjectM.cpp:239`), de la que dependen `rand()` y por tanto `rand_preset` y `rand_frame` (`MilkdropPreset/MilkdropShader.cpp:24` y `:168`); las texturas de ruido `sampler_noise_*` [15], sembradas con `system_clock::now()` (`Renderer/MilkdropNoise.cpp:111`); los desfases de tono `hueRandomOffsets`, sembrados con `std::random_device` (`MilkdropPreset/PresetState.cpp:25`); y la elección de texturas `rand*` (`TextureManager.cpp:239`).

### 4.5.2 Resultados

**Tabla 4.3.** Diferencia absoluta entre corridas de `ritmo.reaccion` y cambios de veredicto (`resumen.json → repe_*`; fila de copias: `cifras_derivadas.json → copias`, 243 grupos con todas las copias cargadas de 245).

| Comparación | *n* | Idénticos | Media \|Δ\| | Máx \|Δ\| | Cambios de veredicto |
|---|---|---|---|---|---|
| Propios, corrida 1 contra 2 (misma sesión) | 96 | 88 | 0,0013 | 0,069 | 0 |
| Propios contra `val_final_abs` (sesión anterior) | 96 | 85 | 0,0012 | 0,070 | 0 |
| 60 clásicos al azar (semilla 4; 58 nombres distintos), corrida 1 contra 2 | 58 | 7 | 0,0073 | 0,046 | 1 (Geiss - Octopus) |
| Los mismos 58 contra la corrida principal | 58 | 4 | 0,0187 | 0,162 | 3 |
| Copias idénticas (mismo md5) en distintas subcarpetas | 243 grupos | 15 | mediana del rango 0,006; p90 ≈ 0,034 | 0,214 | 10 grupos (4,1 %) |
| Revisión independiente: propios en otra sesión (`validar.py presets_projectK`) contra corrida 1 | 96 | 86 | — | 0,068 | 0 (96/96 pasan) |

En los propios, 11 de 96 presets dan valores distintos entre corridas, y 10 de esos 11 usan `sampler_noise_*` o `rand_frame`/`rand_preset`. Los 10 propios que usan alguna de esas fuentes cambian todos. Los presets sin aleatoriedad dan resultados **idénticos bit a bit**, lo que confirma que el reloj simulado sí elimina la dependencia del tiempo real. Los clásicos usan aleatoriedad mucho más a menudo: solo 7 de 58 dan resultados idénticos. La variación entre corridas es pequeña frente a la dispersión de la población (entre las dos corridas de la muestra de 58, Spearman ≥ 0,99 en todas las métricas visuales salvo `quemado`, que da 0,96; contra la corrida principal, ≥ 0,93), pero cambia el veredicto de los presets que quedan cerca del umbral: 1/58 (1,7 %), 3/58 (5,2 %) o 10/243 grupos (4,1 %) según la comparación.

### 4.5.3 `ms` no se puede comparar entre sesiones

Dentro de una misma sesión, el ordenamiento de `ms` se mantiene razonablemente (Spearman 0,92 en los propios, 0,94 en la muestra de 58). Entre sesiones, la media de los propios pasó de 1,551 ms (`val_final_abs`) a 1,115 ms, un 28 % menos (Spearman 0,87); en la repetición del revisor fue 1,245 ms. En las dos repeticiones del lote `milkdrop_104`, con los mismos presets en el mismo orden y cortadas por el mismo límite de tiempo (≈ 300 s; el límite no quedó en bitácora, la diferencia de 301 s entre las marcas de tiempo de ambas salidas es coherente con él), el banco avanzó 108 y 215 presets, lo que muestra carga externa variable en la GPU o la CPU. Además, `ms` incluye `glReadPixels`, que es síncrono y obliga a esperar a la GPU. `ms` sirve para encontrar presets anómalamente lentos dentro de una corrida, no como cifra absoluta.

### 4.5.4 Sensibilidad a la resolución y a la duración

- **640×360 en lugar de 320×180** (propios): 13/96 pasan de aprobar a reprobar y ninguno al revés. Las causas son `con_imagen` (11), `brillo` (9), `calma.con_imagen` (5) y `reaccion` (2). `con_imagen` baja en promedio 0,125 (máximo 0,443, en «Vortice de Chispas»: de 0,533 a 0,090). Los afectados son presets hechos de **líneas y ondas de grosor fijo en píxeles**: al cuadruplicar los píxeles, la fracción de pantalla que cubren baja. `reaccion` mantiene el orden (Spearman 0,90). `ms` medio sube de 1,12 a 1,46 ms con 4 veces más píxeles, señal de que a esta escala domina el costo fijo por cuadro (ecuaciones, malla, sincronización) y no el relleno.
- **12 s en lugar de 6 s**: 0 cambios de veredicto. `ritmo.reaccion` cambia en promedio 0,030 (máximo 0,248, Spearman 0,94). `calma.reaccion` es mucho menos estable (Spearman 0,65), porque con 12 s la ventana de calma abarca otra fracción del ciclo de 6 s de la envolvente.

## 4.6 Validez de la métrica `reaccion`

### 4.6.1 Inyección de fallas

Siguiendo la idea de probar con entradas inválidas [11], se partió de un preset propio que aprueba («Ambient - Deriva de Plasma») y se crearon 13 variantes con defectos conocidos (`inyeccion_fallas.csv`).

**Tabla 4.4.** ¿El banco detecta el defecto?

| Variante | Estado | reacción | ¿Lo detecta? / por qué |
|---|---|---|---|
| control | ok | 0,736 | aprueba (correcto) |
| shader comp sin `;` | ok | 0,721 | **sí**, por el mensaje «Syntax error» en la salida estándar; las métricas casi no cambian porque projectM usa un shader por omisión |
| shader comp con variable inexistente | ok | 0,744 | **sí**, por «Undeclared identifier» |
| shader warp que asigna un `float3` a un `float` | ok | 0,732 | **no**: el traductor lo acepta y el preset aprueba, aunque `con_imagen` cae de 0,93 a 0,59 (cambio visual silencioso) |
| ecuación con sintaxis rota | no_carga | — | sí |
| ecuación con función inexistente | no_carga | — | sí |
| división por cero en una ecuación | ok | 0,734 | aprueba sin cambio medible (no rompe nada) |
| archivo vacío / basura binaria | no_carga | — | sí, sin que el proceso se caiga |
| comp = negro | ok | 0 | sí (C1, C2, C5, C6, C7) |
| comp = blanco | ok | 0 | sí (C3, C4, C5, C6) |
| imagen estática | ok | 0 | sí (C5, C6) |
| parpadeo sordo a 3,2 Hz | ok | −0,015 | sí (C6) |
| pulso sordo a 124 BPM, máximo en el golpe | ok | 0,336 | sí, pero **por 0,014** |

Detectar errores de shader depende enteramente de que projectM los escriba en la salida estándar. Las métricas visuales por sí solas no los ven, porque projectM los sustituye por un shader que funciona.

### 4.6.2 Falso positivo: un preset sordo que pulsa al tempo

La señal ritmo es estrictamente periódica, así que cualquier animación que dependa solo de `time` y tenga el mismo periodo puede correlacionarse con los graves sin escuchar nada. Para probarlo se construyó un preset que ignora el audio, `ret = color·(0,6 + 0,4·cos(ω·time − φ))`, y se barrieron 8 fases φ y 3 tempos (`pulso_sordo_fase.csv`).

| Tempo del pulso | `reaccion` mín … máx (8 fases) | Fases con ≥ 0,35 | `calma.reaccion` máx |
|---|---|---|---|
| 120 BPM | −0,125 … 0,371 | 1 | 0,014 |
| **124 BPM** | −0,337 … **0,435** (máximo con el pico 60 ms después del golpe) | 1 | 0,046 |
| 128 BPM | −0,160 … 0,369 | 1 | 0,061 |

Así, 3 de 24 presets sordos **aprueban C6**. Con solo 5 s de ventana (≈ 10 tiempos), un pulso a 120 o 128 BPM apenas se desfasa respecto a la señal y también puede aprobar. La señal calma sí los distingue: ninguno de estos presets sordos pasa de |0,061|, mientras que el **mínimo** de los 96 propios es 0,40 y la mediana de los clásicos 0,33. Un criterio adicional del tipo `calma.reaccion ≥ 0,15` habría rechazado los 24 presets sordos, ninguno de los propios y 71 de los 724 clásicos que hoy aprueban. Esto se propone como mejora, no se validó perceptualmente. Tiene su propio riesgo: una deriva lenta del brillo puede correlacionarse por casualidad con la envolvente de 6 s.

### 4.6.3 ¿Corresponde `reaccion` a lo que se ve?

Se eligieron 12 presets clásicos en cuantiles equiespaciados de `ritmo.reaccion` (*q* = 0,04 … 0,96; `seleccion_reaccion.csv`). El probador no exporta series temporales y aquí no se modificó, así que se usó un truco: la miniatura que guarda es el cuadro ⌊60·*S*⌋·2/3, de modo que correr el probador con 30 duraciones *S* distintas «fotografía» los cuadros 200, 204, …, 316. Eso son 1,95 s, unos 4 tiempos, de *t* = 3,33 a 5,27 s (`barrido_fase.py`). **Advertencia:** cada fotografía sale de un proceso distinto, así que en los presets que usan aleatoriedad (§4.5.1) los puntos vienen de trayectorias parecidas pero no idénticas.

![Barrido de fase](figuras/fig04_2_barrido_reaccion.png)

*Figura 4.2.* Luminancia media de la miniatura en función del tiempo para los 12 presets, ordenados por `reaccion`. Las líneas punteadas marcan los golpes de bombo (cada 483,9 ms).

![Miniaturas](figuras/fig04_3_miniaturas_reaccion.png)

*Figura 4.3.* Cada par muestra el mismo preset 62 ms después del golpe 8 (cuadro 236) y 262 ms después, a mitad del tiempo (cuadro 248).

Lectura cualitativa: en los cuatro presets de menor `reaccion` (−0,02 a 0,17) la luminancia sigue tendencias lentas (Mandelbrot 9c2 baja levemente de 0,22 a 0,20 y luego sube de forma sostenida hasta 0,34; Notions of Tonality baja de ≈ 0,80 a ≈ 0,44) o fluctuaciones sin relación con los golpes. «Geiss - Constant Velocity - glow» (*r* = 0,60) muestra destellos claros justo después de los golpes 7 y 9 (*t* ≈ 3,39 y 4,35 s; la luminancia salta de ≈ 0,066 a ≈ 0,21 en el primer cuadro muestreado tras el golpe) y uno menor después del 10. Cada destello cae a la mitad en unos 400 ms y vuelve a la base en ≈ 0,9 s; el golpe 8 no produce un destello visible, así que la respuesta es cada dos tiempos (`barrido.csv`). «Geiss - Bipolar 2» (*r* = 0,52) muestra picos después de los golpes, pero sobre una imagen casi negra (brillo 0,018), y reprueba C2 aunque aprueba C6. En cambio, «Aderrasi - Kevlar Tunnel» (*r* = 0,87, el más alto) no muestra pulsos de luminancia ligados a los golpes. Como el probador no informa cuál de las dos ramas dio el máximo, lo más probable es que su reacción esté en `movimiento` (la rama *m*ₜ), que una miniatura fija no puede mostrar, pero eso no se verificó. Cuantitativamente, la fracción de varianza de la luminancia (sin tendencia) explicada por la fase dentro del tiempo (η², 4 intervalos) se correlaciona débilmente con `reaccion` (Spearman 0,245, *n* = 12, `barrido_resumen.csv`). Con 12 presets y 30 puntos por preset este análisis tiene poca potencia. Muestra que la luminancia de una miniatura es un indicador parcial de la reacción, no que la métrica sea inválida.

### 4.6.4 Falsos positivos y negativos: resumen

- **Falsos positivos (aprueba sin reaccionar de verdad):** (1) pulsos que dependen de `time` y coinciden con el tempo (§4.6.2); (2) tomar el máximo de dos correlaciones sesga hacia arriba; (3) con unos 10 tiempos por ventana, las series *m*ₜ y *b*ₜ están muy autocorrelacionadas y el número efectivo de muestras independientes es mucho menor que 299 [16]. Por eso hay valores de 0,2–0,3 con apariencia de no reaccionar, y la variación entre corridas llega a 0,16.
- **Falsos negativos (reprueba aunque reacciona):** (1) respuestas con retraso (`bass_att`, *feedback*, ecos), porque solo se mide desfase 0; (2) reacción a medios o agudos (rotaciones con `mid`, destellos con `treb`), que no se correlaciona con `bass`; (3) reacción en un detalle pequeño de la pantalla, que se diluye en el promedio de *N* píxeles; (4) reacción por *cambio de forma* con luminancia y diferencia de píxeles constantes. El pico de clásicos en *r* ≈ 0 incluye presets de este tipo junto a presets que de verdad no reaccionan. La métrica no los separa.

## 4.7 Discusión

**C6 es el criterio que da sentido al banco.** Las otras seis métricas visuales describen sobre todo exposición y actividad, y están muy correlacionadas entre sí. `reaccion` es la única que mira la relación entre la imagen y el audio, y casi la mitad de los clásicos no la cumple. Que el 45 % de una colección que se usa mucho «falle» la sincronía no quiere decir que esos presets sean malos: MilkDrop nunca exigió reaccionar a los graves, y muchos presets clásicos son deliberadamente ambientales o responden a otras bandas. Lo que sí indica es que, para el objetivo de projectK (seguir el pulso), un filtro automático cambia mucho la experiencia: en una rotación aleatoria de clásicos, más de la mitad de los presets que aparezcan apenas seguirán el bombo.

**Ley de Goodhart.** Los 96 presets propios aprueban todos, con márgenes mínimos de 0,039 en C6, 0,071 en C1 y 0,041 en C7. No es evidencia independiente de que se sincronicen mejor *perceptualmente*: se iteraron contra esta misma métrica. Cuando una medida se convierte en objetivo deja de medir bien [17], y §4.6.2 muestra una forma concreta de «aprobar sin escuchar». El control con calma (§4.6.2) y la medición con música real del simulador (otros artículos de esta serie) son las salvaguardas.

**Relación con la literatura de sincronía.** La detección de pulsos en audio tiene medio siglo de técnica (bancos de filtros y resonadores [1], programación dinámica [2], redes recurrentes [3,4], funciones de detección de ataques [5]). El banco no evalúa *eso*, porque los golpes están puestos exactamente en la señal. Evalúa el último eslabón: si la animación aprovecha `bass`. Para televisión, ITU-R BT.1359 [6] da umbrales de detectabilidad de unos +45/−125 ms (audio adelantado / audio atrasado) y de aceptabilidad de unos +90/−185 ms, y la percepción de asincronía con música está documentada en [7]. A 60 fps un cuadro dura 16,7 ms, así que la correlación con desfase 0 de C6 es más estricta que la tolerancia humana. Una correlación cruzada con desfases de 0 a 3 cuadros (≈ 0–50 ms) estaría más cerca del criterio perceptual y reduciría los falsos negativos por suavizado.

**Robustez.** El diseño con una instancia por preset y SEH alrededor de la carga y del render cumplió su objetivo: ningún `crash_carga` ni `crash_render` en 1910 presets, y los archivos vacíos o con basura se rechazan limpiamente. La muerte aislada del proceso (§4.4.1) y el silencio de `validar.py` ante resultados parciales son el punto débil. La corrección obvia, que no se aplicó aquí para no tocar el código, es que `validar.py` compare el número de líneas de `resultados.jsonl` con el número de presets de entrada y registre el código de salida del probador. `completar.py` muestra la estrategia de reanudación.

## 4.8 Limitaciones y amenazas a la validez

1. **Señales sintéticas.** Un único patrón de 124 BPM con bombo limpio y una única balada sintética. No hay música real, ni variación de tempo, ni compresión de rango dinámico, ni silencios. Con música real, la normalización relativa de `bass` se comporta distinto.
2. **Ventanas cortas.** 5 s útiles por señal, unos 10 tiempos. `calma.reaccion` depende de la fase de una envolvente de 6 s (§4.5.4).
3. **Una resolución y una malla.** 320×180 con malla de 48×32, mientras que el plugin usa 32×24 por omisión (`src/ajustes.h:12`) y ventanas mucho mayores. A 640×360 cambia el 13,5 % de los veredictos propios (§4.5.4).
4. **No determinismo** de projectM (§4.5.1): sin un parche que fije las semillas, cada número tiene un error de repetición que en `reaccion` llega a 0,16.
5. **`ms` contaminado** por carga externa y por la lectura síncrona de píxeles. Solo es válido en términos relativos dentro de una sesión. Además, la máquina se compartió con otros procesos durante las corridas.
6. **Detección de errores de shader** basada en la salida estándar de projectM. Una variante con un error de tipo pasó sin aviso (§4.6.1), y hubo 324 presets sin salida capturada (§4.4.1).
7. **Validación visual limitada**: 12 presets, miniaturas de procesos distintos, solo luminancia. No hubo evaluación con personas, así que la validez perceptual de los umbrales queda **sin medir**.
8. **Métricas de color no perceptuales**: `colorido` no es la colorfulness de Hasler y Süsstrunk [13], y `brillo` usa valores con gamma. No se midió parpadeo con criterios fotosensibles (ITU-R BT.1702 [14]). `quemado` es solo un indicador indirecto.
9. **Causa de la muerte del proceso desconocida**: no se registró el código de salida y no se reprodujo.

## 4.9 Conclusiones

El banco de pruebas es rápido (≈ 8 veces más que el tiempo real), robusto ante presets defectuosos (0 caídas atrapables en 1910) y repetible para presets sin aleatoriedad. Su criterio central, `reaccion ≥ 0.35`, es independiente del resto de métricas y separa la colección clásica casi por la mitad. Tiene tres debilidades medidas: un preset sordo al tempo puede aprobar (3/24), el resultado depende de la resolución (13/96 veredictos) y la aleatoriedad de projectM mueve los veredictos cercanos al umbral (1,7–5,2 %). Mejoras propuestas, en orden de costo: (a) que `validar.py` verifique que llegaron todos los resultados y guarde el código de salida; (b) añadir `calma.reaccion ≥ 0,15` como control contra presets sordos; (c) medir la correlación cruzada con desfase de 0 a 3 cuadros; (d) validar a 640×360 o más; (e) añadir a projectM un parche que fije las semillas, para tener determinismo total.

## Referencias

[1] E. D. Scheirer, «Tempo and beat analysis of acoustic musical signals», *J. Acoust. Soc. Am.*, 103(1), 588–601, 1998.
[2] D. P. W. Ellis, «Beat tracking by dynamic programming», *J. New Music Research*, 36(1), 51–60, 2007.
[3] S. Böck, M. Schedl, «Enhanced beat tracking with context-aware neural networks», *Proc. DAFx*, 2011.
[4] S. Böck, F. Krebs, G. Widmer, «Joint beat and downbeat tracking with recurrent neural networks», *Proc. ISMIR*, 255–261, 2016.
[5] J. P. Bello, L. Daudet, S. Abdallah, C. Duxbury, M. Davies, M. Sandler, «A tutorial on onset detection in music signals», *IEEE Trans. Speech and Audio Processing*, 13(5), 1035–1047, 2005.
[6] ITU-R BT.1359-1, «Relative timing of sound and vision for broadcasting», 1998.
[7] A. Vatakis, C. Spence, «Audiovisual synchrony perception for music, speech, and object actions», *Brain Research*, 1111, 134–142, 2006.
[8] projectM — libprojectM 4.x, https://github.com/projectM-visualizer/projectm (versión 4.1.8 con `patches/projectm_projectK.patch`).
[9] R. Geiss, *MilkDrop* (plugin de visualización para Winamp), Nullsoft, 2001; formato de presets `.milk` y shaders de MilkDrop 2.
[10] Microsoft, «Structured Exception Handling (C/C++)», documentación de MSVC (`__try`/`__except`).
[11] B. P. Miller, L. Fredriksen, B. So, «An empirical study of the reliability of UNIX utilities», *Commun. ACM*, 33(12), 32–44, 1990 (pruebas con entradas inválidas, base de §4.6.1).
[12] ITU-R BT.709, «Parameter values for the HDTV standards for production and international programme exchange».
[13] D. Hasler, S. Süsstrunk, «Measuring colourfulness in natural images», *Proc. IS&T/SPIE Electronic Imaging 2003: Human Vision and Electronic Imaging VIII*, 2003.
[14] ITU-R BT.1702, «Guidance for the reduction of photosensitive epileptic seizures caused by television», 2005.
[15] D. S. Ebert, F. K. Musgrave, D. Peachey, K. Perlin, S. Worley, *Texturing and Modeling: A Procedural Approach*, 3.ª ed., Morgan Kaufmann, 2003 (texturas de ruido como las `sampler_noise_*`).
[16] C. S. Bretherton, M. Widmann, V. P. Dymnikov, J. M. Wallace, I. Bladé, «The effective number of spatial degrees of freedom of a time-varying field», *J. Climate*, 12, 1990–2009, 1999.
[17] M. Strathern, «“Improving ratings”: audit in the British University system», *European Review*, 5(3), 305–321, 1997 (formulación conocida de la ley de Goodhart).
