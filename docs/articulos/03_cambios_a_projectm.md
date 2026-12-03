# 3. Seis cambios a libprojectM 4.1.8: qué estaba mal en el original, qué hace el parche y cuánto se nota

**Resumen.** projectK usa libprojectM 4.1.8 con un parche propio (`patches/projectm_projectK.patch`) que
toca 6 archivos y suma 58 líneas y quita 8. El parche cambia seis cosas: (i) el framebuffer de
destino lo elige el host, con una variable `thread_local`; (ii) `beat_sensitivity`, que el original
guarda pero nunca lee, ahora escala los niveles alrededor de 1 y los recorta a [0, 4]; (iii) las
bandas `bass/mid/treb` usan ambos canales y no solo el izquierdo; (iv) el anillo de audio baja de 576
a 512 muestras; (v) se agrega una función para leer los niveles por cuadro; y (vi) se agrega un
reloj que las pruebas pueden fijar. Revisé cada cambio contra el código original (`git show HEAD:`
en `deps/projectm`) y medí su efecto con tres herramientas: la DLL real en `build/simulador.exe`, el
probador de presets `build/probador.exe` y una réplica numérica de la cadena de audio de projectM,
validada contra la DLL. Hallazgos principales:
(1) Con capturas de AIMP que no son contiguas, el anillo de 576 mete una unión de 64 muestras viejas
dentro de la ventana de la FFT. Con un tono puro, eso sube el nivel falso en `mid` de −72,5 dB a
−15,8 dB respecto a `bass` (réplica, 60 Draw/s). Con un acorde sostenido, la variación de `treb` entre cuadros sube de
0,02 % a 7,2 % (a 60 Draw/s). El anillo de 512 elimina esa unión y adelanta en promedio 1,25 ms la
detección de un ataque (la teoría predice 1,45 ms). La resolución espectral no cambia: 43,07 Hz
entre bins y 133 Hz de lóbulo a −3 dB.
(2) Con la DLL real en el simulador (3 repeticiones por valor), `beat_sensitivity` ahora actúa:
s = 0 deja `bass` fijo en 1,000 (σ = 0) y s = 0,5 baja σ de 1,087 a 0,615. Por encima de 1, la
escala afín con recorte a [0, 4] se satura. Con s = 2, σ solo sube 1,32× y el 52,6 % de los cuadros
quedan en 0 (el 66,7 % con s = 4): la reacción se vuelve una compuerta encendido/apagado. El recorte
también actúa con s = 1 (4,9 % de los cuadros en 4), así que el parche no es neutro con el valor
por omisión.
(3) La mezcla de canales hace que un contenido panoramizado a la derecha pase de no mover nada
(desviación de `bass` = 0) a moverse igual que si estuviera centrado. A cambio, cuando el bombo y el
hi-hat están en canales distintos, la correlación de `bass` con el bombo baja de 0,76 a 0,44.
(4) El reloj inyectable no basta para el determinismo. Al repetir el probador en el mismo orden,
85 de 96 presets propios y 0 de 44 clásicos dan métricas idénticas. Las diferencias coinciden
por completo con las fuentes de azar del código (asociación por clasificación del texto, §3.6.1): los 79 presets sin ninguna fuente nunca difieren,
los que dependen de `std::random_device`, `system_clock` o `srand(time)` siempre difieren, y los que
usan `rand()` en sus ecuaciones (el Mersenne Twister de projectm-eval, con semilla fija pero estado
global) son idénticos en el mismo orden y difieren 6 de 6 en orden inverso.
(5) La réplica numérica reproduce los niveles de la DLL con r ≥ 0,990 en las tres bandas.

---

## 3.1 Contexto y método

projectM 4.1.8 se descarga en `deps/projectm` (etiqueta `v4.1.8`) y `obtener_dependencias.ps1`
le aplica el parche con `git apply`. Para citar el original uso `git -C deps/projectm show HEAD:<ruta>`.
Para comprobar que el árbol de trabajo es exactamente el parche, corrí
`git -C deps/projectm apply --reverse --check patches/projectm_projectK.patch` (sale con 0), y
`git -C deps/projectm diff --numstat` da +58/−8 en 6 archivos.

La DLL compilada (`build/aimp_projectK.dll`), el simulador y el probador se usaron tal cual; no se
recompiló nada. Por eso no hay una DLL "sin parche" para medir A/B en el binario. Para separar el
efecto de cada cambio escribí `investigacion/e3_projectm/modelo_pcm.py`, una réplica en numpy de
`PCM::AddToBuffer`, `CopyNewWaveformData`, `UpdateSpectrum`, `MilkdropFFT` (480 muestras con
ventana de Hann, relleno a 1024 y ecualizador logarítmico) y `Loudness`, en la que el tamaño del
anillo, la mezcla de canales y la sensibilidad son parámetros. La réplica se validó contra la DLL
(§3.7).

| Experimento | Script (desde la raíz) | Qué ejecuta |
|---|---|---|
| E3a búfer | `python investigacion/e3_projectm/e3_bufer.py` | réplica, 576 frente a 512 |
| E3b sensibilidad | `python investigacion/e3_projectm/e3_sensibilidad.py <tmp> --reps 3` | DLL real en el simulador y réplica |
| E3c determinismo | `python investigacion/e3_projectm/e3_determinismo.py <tmp> --paso 10 --prefijo 140 [--exe <copia del probador>]` | probador, 3 corridas (A completa; B y C, primeras 140) |
| E3d mono | `python investigacion/e3_projectm/e3_mono.py` | réplica, 5 paneos |
| E3e validación | `python investigacion/e3_projectm/e3_validar_modelo.py <tmp> --reps 3` | DLL frente a réplica |
| E3f congelamiento | `python investigacion/e3_projectm/e3_congelar.py <tmp> --reps 3` | DLL real, render colgado a propósito |
| E3c causas | `python investigacion/e3_projectm/e3_determinismo_causas.py <tmp>` | clasifica los `.milk` por fuente de azar |
| Figuras | `python investigacion/e3_projectm/e3_figuras.py` | `docs/articulos/figuras/03_*.png` |

Los resultados pequeños (JSON/CSV) quedan junto a cada script.

## 3.2 Cambio 1: framebuffer de destino por hilo

**Original** (`ProjectM.cpp:169-170`):

```cpp
// ToDo: Allow external apps to provide a custom target framebuffer.
glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
```

projectM 4.1.8 siempre compone el cuadro final en el framebuffer 0, es decir, en la ventana del
contexto. projectK dibuja en un hilo propio, con una ventana oculta, y tiene que leer el cuadro con
`glReadPixels` para pasárselo a AIMP. Por eso necesita que el destino sea un FBO suyo, de tamaño
controlado.

**Parche.** `extern "C" thread_local unsigned int projectm_target_fbo = 0;` y
`glBindFramebuffer(GL_DRAW_FRAMEBUFFER, projectm_target_fbo)`. Por qué `thread_local` y no una
variable global: cuando el render se congela (driver colgado), `motor.cpp` abandona ese hilo y crea
otro con un contexto GL nuevo (README, "Si un preset congela la imagen"). Los nombres de FBO son
locales a cada contexto. Con una variable global, el hilo nuevo escribiría su FBO y el hilo viejo,
si despertara, lo usaría en un contexto donde ese nombre no existe o es otro objeto. Con una
variable por hilo, cada contexto ve solo su valor. Con el valor por omisión (0), el comportamiento
es idéntico al original, así que cualquier otro programa que use la librería no nota el cambio.
La TLS implícita (`thread_local`/`__declspec(thread)`) en una DLL cargada con `LoadLibrary`
funciona desde Windows Vista, que es lo que hace AIMP.

**Efecto medible.** Este cambio es funcional, no de calidad: o el host puede leer el cuadro o no
puede. El probador dibuja cada preset en su propio FBO (`probador.cpp:92-100`) y lo lee con
`glReadPixels`. En la corrida A de §3.6, 284 de 287 entradas dieron imagen leída del FBO; las 3
restantes (2 presets distintos, uno de ellos dibujado dos veces por nombre repetido) dieron negro,
por una causa que no investigué (§3.6.2).

Prueba funcional (`e3_congelar.py`, 3 repeticiones): el simulador corre con
`PROJECTK_PRUEBA_CONGELAR=120` y 4 presets propios. El render se cuelga en el cuadro 120, y a los
10 s el motor lo declara congelado (la bitácora registra `CONGELADO: el render no respondió en`
10 015–10 032 ms, según la corrida), lo abandona
y arranca otro hilo con un contexto y un FBO nuevos. En las 3 repeticiones el hilo nuevo dibujó: la
ronda 2, toda posterior a la recuperación, tuvo 53,6–56,5 % / 70,3–74,4 % de píxeles con imagen y
un cambio de 0,226–0,243 entre capturas. El simulador terminó con `RESULTADO: OK`. Esto demuestra
que el destino por hilo funciona en el escenario para el que se diseñó. No demuestra que una
variable global habría fallado, porque aquí el hilo abandonado queda dormido para siempre
(`Sleep(INFINITE)`) y nunca vuelve a tocar GL. El caso adversarial (un hilo viejo que despierta) no
lo construí.

## 3.3 Cambio 2: anillo de 512 muestras

**Original** (`AudioConstants.hpp:8`): `AudioBufferSamples = 576`. La FFT se construye con
`m_fft{WaveformSamples, SpectrumSamples, true}` (`PCM.hpp:105`), es decir, 480 muestras de
entrada y 1024 puntos. `MilkdropFFT::TimeToFrequencyDomain` solo usa los índices `< 480` del anillo
ordenado de la muestra más vieja a la más nueva. Dos consecuencias que no son evidentes:

1. Las `N − 480` muestras **más nuevas** nunca entran al análisis: 96 con N = 576 y 32 con N = 512.
2. AIMP entrega capturas de 512 muestras (`AIMP_VISUAL_WAVEFORM_MAX`) tomadas "de lo que suena
   ahora", con huecos entre una y otra (a 60 Draw/s pasan 735 muestras entre Draws). Con N = 576,
   el anillo contiene 64 muestras del final de la captura anterior seguidas de 512 de la nueva, y la
   unión cae **dentro** de la ventana de la FFT, en la posición 64.

**Parche.** N = 512. Una captura llena el anillo completo, así que la ventana es audio continuo.
`motor.cpp` envía una sola captura por cuadro, la más nueva que ya "debió sonar" según
`audio_delay_ms`.

### 3.3.1 Teoría

Salida de `e3_bufer.py` (sección `teoria`, a 44,1 kHz):

| | N = 576 | N = 512 |
|---|---|---|
| Muestras más nuevas fuera de la FFT | 96 | 32 |
| Edad de la muestra más nueva analizada | 2,18 ms | 0,73 ms |
| Edad del centro de la ventana | 336 muestras = 7,62 ms | 272 muestras = 6,17 ms |
| Muestras de otra captura dentro de la ventana (capturas de 512) | 64 | 0 |
| Octavas del alineador de onda, ⌊log2(N − 480)⌋ | 6 | 5 |

La resolución espectral **no depende de N**, porque la ventana siempre es de 480 muestras:
43,07 Hz entre bins (relleno a 1024), 133,2 Hz de ancho del lóbulo principal a −3 dB y 367,4 Hz de
nulo a nulo (Hann; cf. Harris, 1978). Las bandas de MilkDrop son `bass` = bins 0–84 (0–3,66 kHz),
`mid` = 85–169 (3,66–7,32 kHz) y `treb` = 170–255 (7,32–11,0 kHz). Lo que está por encima de
11 kHz no entra en ninguna. El suavizado de 2 tomas de `UpdateSpectrum` atenúa −3,0 dB a 11 kHz.
Ojo: el "bass" de MilkDrop no es el bajo musical. Abarca hasta 3,66 kHz, de modo que un hi-hat o una
voz también lo mueven.

### 3.3.2 Unión de capturas: energía falsa y variación entre cuadros

Método: réplica con capturas de 512 que terminan en el instante de cada Draw (tiempo real, como
AIMP) o contiguas (control), a 30, 60 y 75 Draw/s, 10 s, descartando 2 s. "Fuga" es la suma media de
magnitudes de la banda dividida entre la de `bass`, en dB (20·log10). CV es el coeficiente de variación de la suma de la
banda entre cuadros. Señales: el tono del simulador (440 + 880 Hz) y un acorde sostenido con
contenido en las tres bandas (bass 0 dB, mid −12 dB, treb −20 dB).

| Señal | Draw/s | Capturas | N | Fuga mid (dB) | CV bass | CV mid | CV treb |
|---|---|---|---|---|---|---|---|
| tono | 60 | tiempo real | 576 | −15,8 | 6,83 % | 38,4 % | 37,9 % |
| tono | 60 | tiempo real | 512 | −72,5 | 0,24 % | 41,8 %* | 41,8 %* |
| tono | 60 | contiguas | 576 | −71,6 | 0,26 % | 35,3 %* | 35,0 %* |
| tono | 30 | tiempo real | 576 | −13,5 | 8,91 % | 59,3 % | 64,1 % |
| tono | 75 | tiempo real | 576 | −13,9 | 8,71 % | 55,4 % | 56,3 % |
| acorde | 60 | tiempo real | 576 | −0,96 | 1,66 % | 1,95 % | 7,18 % |
| acorde | 60 | tiempo real | 512 | −1,60 | 0,65 % | 0,01 % | 0,02 % |
| acorde | 60 | contiguas | 576 | −1,60 | 0,65 % | 0,01 % | 0,02 % |
| acorde | 75 | tiempo real | 576 | −0,87 | 3,61 % | 4,23 % | 10,86 % |
| acorde | 75 | tiempo real | 512 | −1,60 | 0,65 % | 0,01 % | 0,02 % |

\* Con el tono puro, `mid` y `treb` solo contienen lóbulos laterales a −72 dB o menos. Su CV es
grande, pero sobre una energía despreciable (fuga −72 dB), así que no significa nada.

Lectura: el artefacto **solo aparece** cuando se juntan las dos condiciones, capturas no contiguas
y N = 576. Con capturas contiguas, 576 y 512 dan lo mismo hasta la segunda cifra. La unión mete
energía de banda ancha, a unos −16 dB de la de `bass`, en las bandas que no deberían tenerla, y esa
energía cambia de un cuadro a otro según el desfase de la onda en la unión. Por eso `treb` sube de
0,02 % a 7–11 % de CV con un acorde que en realidad no cambia. Para un preset, eso es una reacción
falsa: "golpes" que no están en la música. La figura 3.1 muestra la onda que entra a la FFT, con el
escalón en la muestra 64, y el piso espectral que levanta.

![Unión de capturas](figuras/03_union_capturas.png)

*Figura 3.1. Arriba: las 480 muestras que analiza la FFT tras 30 cuadros, con N = 576 (escalón en
64) y N = 512. Abajo: espectro ecualizado de cada caso. Script: `e3_figuras.py`.*

### 3.3.3 Latencia de detección

Método (`latencia_inicio` en `e3_bufer.py`): un escalón de ruido blanco de −46 a −6 dBFS con fase
aleatoria respecto a los Draw (400 ensayos, semilla 1, 60 Draw/s). La latencia es el tiempo entre el
inicio del ruido y el primer Draw en que la suma de `bass` pasa el punto medio, en dB, entre el
nivel de antes y el de después.

| N | media | p5 | p50 | p95 | máx |
|---|---|---|---|---|---|
| 576 | 12,40 ms | 5,33 | 12,26 | 20,01 | 21,2 |
| 512 | 11,15 ms | 3,91 | 11,03 | 18,44 | 19,4 |

La diferencia media es de 1,25 ms (la teoría de §3.3.1 da 64 muestras = 1,45 ms). En el 7,5 % de los
ensayos el anillo de 512 detecta el ataque un cuadro antes. La mayor parte de la latencia viene de
la cuantización a cuadros (la media de un periodo de 16,7 ms es 8,3 ms) y de la edad del centro de la
ventana, no de N. El cambio de N es una mejora pequeña frente a umbrales de percepción de asincronía
del orden de decenas de milisegundos (§3.8).

**Costo.** El alineador de onda (`WaveformAligner`) pasa de 6 a 5 octavas y su margen de búsqueda de
96 a 32 muestras. No medí si la onda dibujada queda visiblemente menos estable; queda pendiente
(§3.9).

## 3.4 Cambio 3: `beat_sensitivity` que sí actúa

**Original.** `ProjectM::SetBeatSensitivity` guarda el valor recortado a [0, 2]
(`ProjectM.cpp:296`) y `GetBeatSensitivity` lo devuelve. `git grep m_beatSensitivity HEAD -- src`
encuentra solo la declaración, el setter y el getter: **ningún cálculo lo lee** (fuera de la librería,
`git grep BeatSensitivity` solo encuentra el envoltorio C y la interfaz de prueba SDL, que llaman al
setter/getter). Con libprojectM 4.1.8 sin parche, por tanto, un ajuste `beat_sensitivity` no tiene
efecto en los niveles; no verifiqué con qué versión de la librería está compilado el plugin
`aimp_projectM` instalado.

**Parche** (en `RenderFrame`, justo después de `GetFrameAudioData`): para `bass, mid, treb` y sus
`_att`, y = clamp(1 + (x − 1)·s, 0, 4). Después se recalculan `vol` y `vol_att` y se guarda
`m_lastLevels`. El rango del setter se amplía a [0, 4]. La escala es alrededor de 1 porque
`Loudness` produce valores relativos, `m_current / m_longAverage`, que según el comentario de
`Loudness.hpp` "revolve around 1.0". Así, s = 0 deja todo en 1, sin reacción, y s = 2 duplicaría la
desviación si no hubiera recorte.

**Efectos secundarios que encontré al leer el código:**
- El recorte a [0, 4] actúa también con s = 1. En el original nada limita los picos: en la réplica,
  con bombo + hi-hat, `bass` llega a 6,05 sin parche y a 4,0 con parche, y su desviación pasa de
  1,28 a 1,09 (`mono_resultados.json`, fila "solo izquierda", original frente a parche).
- El bloque se ejecuta **antes** de la comprobación de corte por golpe
  (`audioData.vol - m_previousFrameVolume > m_hardCutSensitivity`). Por eso `beat_sensitivity`
  también cambia, de hecho, la sensibilidad de los cortes duros. En projectK los cortes duros vienen
  apagados (`hardcut=0`), pero quien los active debe saberlo.

### 3.4.1 Medición con la DLL real

Método (`e3_sensibilidad.py`): `build/simulador.exe` carga la DLL real con un perfil temporal
(`beat_sensitivity` = 0; 0,5; 1; 2; 4, `debug_audio=2`, `preset_duration=0`, un solo preset fijo).
Usa bombo + hi-hat a 120 BPM y capturas en tiempo real a 60 Draw/s durante 12 s. Hice 3
repeticiones con los valores intercalados y descarté los primeros 3 s de cada `niveles.csv`. En
las 15 corridas el ritmo medido fue de 60,0 a 60,2 cuadros/s, 100 % de los cuadros con audio fresco
y 539 a 540 cuadros analizados.

| s | media bass | σ bass (mín–máx de 3) | p95 bass | % cuadros bass = 4 | % cuadros bass = 0 | σ vol |
|---|---|---|---|---|---|---|
| 0 | 1,000 | 0,000 | 1,00 | 0 | 0 | 0,000 |
| 0,5 | 0,985 | 0,615 (0,610–0,623) | 2,47 | 0 | 0 | 0,748 |
| 1 | 0,980 | 1,087 (1,081–1,090) | 3,94 | 4,9 (4,3–5,4) | 0 | 1,224 |
| 2 | 0,936 | 1,438 (1,429–1,451) | 4,00 | 12,2 (12,0–12,4) | 52,6 (51,7–53,4) | 1,484 |
| 4 | 0,918 | 1,549 (1,520–1,585) | 4,00 | 16,1 (15,6–17,0) | 66,7 (64,4–68,2) | 1,561 |

Las columnas son medias de las 3 repeticiones (entre paréntesis, mínimo–máximo), calculadas de
`sensibilidad_resultados.csv`. Con s = 0, `vol` queda en 0,999 y no en 1,000, porque el parche lo
recalcula como (bass + mid + treb)·0,333.

Réplica con la misma señal (`sensibilidad_modelo.json`): σ bass = 0,652; 1,095; 1,415 y 1,556 para
s = 0,5; 1; 2 y 4. % en 4 = 0; 5,9; 12,2 y 16,5. % en 0 = 0; 0; 58,1 y 68,7. Sin el parche, la réplica
da σ = 1,304 y p95 = 4,34, es decir, el 5,9 % de los cuadros pasan de 4.

![beat_sensitivity](figuras/03_beat_sensitivity.png)

*Figura 3.2. Desviación de `bass` y fracción de cuadros recortados frente a `beat_sensitivity`.
Puntos: DLL real (3 repeticiones). Líneas: réplica. Script: `e3_figuras.py`.*

Lectura:
1. El ajuste **ya funciona**. s = 0 deja `bass`, `mid` y `treb` constantes en 1,000 y `vol` en
   0,999 (σ = 0 exacto), y s = 0,5 reduce σ a 0,57 veces la de s = 1 (DLL: 0,615/1,087). Es más de
   0,5 porque σ(1) ya viene reducida por el recorte en 4. Dentro de la réplica, σ(0,5) frente a la σ
   sin parche es 0,652/1,304 = 0,50, justo lo esperado para una escala lineal (con s = 0,5 no hay
   recorte posible: y ∈ [0,5; 4] mientras x < 7).
2. Por encima de 1 la escala **se satura**. Con esta señal, el `bass` entre golpes está muy por
   debajo de 1 (p5 = 0,18 en la réplica), así que 1 + (x − 1)·2 ya es negativo y se recorta a 0. Con
   s = 2, la mitad de los cuadros quedan en 0 y uno de cada ocho en 4: `bass` se vuelve casi una
   compuerta encendido/apagado. σ solo crece 1,32× (s = 2) y 1,42× (s = 4), no 2× ni 4×. Para
   el usuario, s > 2 apenas añade "reactividad". Lo que hace es volver más binaria la reacción.
   Es una propiedad del diseño elegido (escala afín alrededor de 1 con recorte), no un error. Una
   alternativa sin compuerta sería escalar en dominio logarítmico, x^s, que nunca llega a 0. No la
   probé.
3. Con s = 1 el parche no es neutro: el 4,9 % de los cuadros quedan recortados en 4, cuando sin
   parche habrían pasado de 4.

## 3.5 Cambio 4: bandas con ambos canales

**Original** (`PCM.cpp:64-66`): `m_bass.Update(m_spectrumL, …)`, y lo mismo para `m_middles` y
`m_treble`. Se calcula el espectro derecho (`m_spectrumR`) y se entrega a los presets, pero los
niveles que mueven casi todo (`bass`, `mid`, `treb`, `vol`) solo ven el canal izquierdo.

**Parche:** `spectrumMono[i] = 0.5·(m_spectrumL[i] + m_spectrumR[i])`. Es el promedio de las
**magnitudes**, no el espectro de (L + R)/2. Por eso el contenido en contrafase (R = −L) no se
cancela, como sí pasaría al sumar las señales en el tiempo. Como `Loudness` usa cocientes, la escala
de 0,5 no importa, salvo en el umbral fijo `|m_longAverage| < 0.001`, por debajo del cual el valor
relativo se fuerza a 1.

**Medición** (`e3_mono.py`, réplica con N = 512, bombo + hi-hat del simulador a 120 BPM, 12 s,
descartando 3 s; "original" sin escala ni recorte):

| Paneo | Bandas | σ bass | σ treb | máx bass | r(bass, bombo) |
|---|---|---|---|---|---|
| centro (R = 0,9 L) | solo L | 1,279 | 1,726 | 6,05 | 0,446 |
| centro (R = 0,9 L) | L + R | 1,088 | 1,269 | 4,00 | 0,435 |
| solo derecha | solo L | **0,000** | **0,000** | 1,00 | 0,000 |
| solo derecha | L + R | 1,088 | 1,269 | 4,00 | 0,435 |
| antifase | L + R | 1,088 | 1,269 | 4,00 | 0,435 |
| bombo izq. / hi-hat der. | solo L | 0,646 | 0,000 | 3,40 | **0,764** |
| bombo izq. / hi-hat der. | L + R | 0,987 | 1,269 | 4,00 | 0,437 |

Lectura: el original es ciego a todo lo que está solo en el canal derecho. Los niveles quedan
clavados en 1,0, porque `m_longAverage` < 0,001. Con el parche, el paneo deja de importar: centro,
solo izquierda, solo derecha y contrafase dan valores idénticos. La diferencia entre las filas de
"centro" se debe al recorte en 4, no a la mezcla. El caso del bombo y el hi-hat en canales opuestos
muestra el costo: como el "bass" de MilkDrop llega a 3,66 kHz, el hi-hat del canal derecho entra en
`bass` y la correlación con la envolvente del bombo baja de 0,76 a 0,44. La mezcla no mejora el
seguimiento del bombo. Lo que garantiza es que nada del estéreo quede fuera.

## 3.6 Cambios 5 y 6: lectura de niveles y reloj inyectable

**Niveles.** `projectm_projectk_get_levels(handle, float[4])` devuelve `bass, mid, treb, vol` del
último cuadro, ya con la sensibilidad aplicada. Antes no había manera de leerlos desde la API C
(los niveles viven en `FrameAudioData`, interno a `RenderFrame`). Los usan `debug_audio` (bitácora
y `niveles.csv`) y la métrica de "reacción" del probador. Todo E3b depende de esta función.

**Reloj.** Original (`TimeKeeper.cpp:19-21`): el tiempo del cuadro siempre sale de
`std::chrono::high_resolution_clock::now()`. Así, el `time`, el `fps` efectivo y las transiciones
que ve un preset dependen de lo rápido que dibuje la máquina, y dos corridas del probador no son
comparables. Parche: `thread_local double projectm_projectk_reloj = -1.0`. Si vale ≥ 0, sustituye
al reloj real. El probador lo fija en `t_inicio + f/60` en cada cuadro (`probador.cpp:184`).

### 3.6.1 ¿Dos corridas del probador dan métricas idénticas?

Método (`e3_determinismo.py … --paso 10 --prefijo 140`): conjunto con los 96 presets propios y 1 de
cada 10 clásicos en orden alfabético (191). Son 287 entradas y 281 nombres distintos, porque hay
nombres repetidos en subcarpetas; la comparación es por nombre. La corrida **A** dibuja las 287
entradas. **B** dibuja las primeras 140 (los 96 propios y 44 clásicos) en el mismo orden. **C**
dibuja esas mismas 140 en orden inverso. Como cada corrida es un proceso nuevo, B reproduce
exactamente la historia de A para esos presets; C la invierte. Se comparan las 12 métricas del
probador (brillo, con_imagen, quemado, colorido, movimiento y reacción, en fases "ritmo" y "calma"),
salvo `ms`, que es tiempo de pared. El probador imprime 3 o 4 decimales, así que "idéntico" quiere
decir igual con esa resolución. Una primera B y C quedaron interrumpidas a los 48 y 42 presets por
un proceso externo que cerró los procesos `probador.exe` (salida −1). Se repitieron con una copia del
ejecutable con otro nombre. Los datos parciales coinciden con los finales: 41 de 48 idénticos en B.

| Grupo | n | A vs B (mismo orden): idénticos | A vs C (orden inverso): idénticos | Dif. máx. A vs B (mediana si difiere) | Dif. máx. A vs C (mediana si difiere) |
|---|---|---|---|---|---|
| propios | 96 | 85 (88,5 %) | 79 (82,3 %) | 0,141 (0,012) | 0,135 (0,015) |
| clásicos | 44 | 0 (0 %) | 0 (0 %) | 0,394 (0,031) | 0,370 (0,033) |

Fuente: `determinismo_resumen.json`; diferencias absolutas en las unidades de cada métrica del probador.

Así que el reloj inyectable **es necesario pero no suficiente**. Para encontrar las causas
(`e3_determinismo_causas.py`), clasifiqué cada preset según el texto del `.milk` y lo crucé con las
fuentes de azar que hay en el código de projectM 4.1.8:

| Rasgo del preset (fuente de azar en projectM) | n | difieren A vs B | difieren A vs C |
|---|---|---|---|
| ninguna fuente identificada | 79 | **0** | **0** |
| sin shaders, camino de MilkDrop 1 (`VideoEcho.cpp:53-55`: `hueRandomOffsets`, sembrados con `std::random_device` en `PresetState.cpp:25-32`) | 40 | 40 | 40 |
| idem + `rand()` en ecuaciones | 5 | 5 | 5 |
| `sampler_noise_*` (`MilkdropNoise.cpp:111`: semilla `system_clock::now()`) | 7 | 7 | 7 |
| `rand_frame`/`rand_preset` en shaders (`MilkdropShader.cpp:24`: `rand()` de C; `ProjectM.cpp:215`: `srand(time(nullptr))`)* | 3 | 3 | 3 |
| `rand()` en ecuaciones (projectm-eval: Mersenne Twister con semilla fija `0x4141f00d` y estado `static`, global al proceso) | 6 | **0** | **6** |

\* 2 de estos 3 también usan `sampler_noise_*`. Las filas suman 140 presets, sin repetir ninguno.

La separación es completa. Ningún preset sin fuente de azar difiere, y todos los que tienen una
semilla que depende del reloj o del hardware difieren siempre. Ojo: la clasificación es por texto
del `.milk` y la relación es una asociación, no una prueba causal; no fijé cada semilla por separado
para confirmar que su eliminación vuelve idéntico al preset (eso exigiría recompilar). El caso de `rand()` en las ecuaciones
es el más instructivo. El generador de MilkDrop, que projectm-eval conserva (`TreeFunctions.c`,
"This is Milkdrop's original rand() implementation"), es un Mersenne Twister (Matsumoto y
Nishimura, 1998) con semilla fija. Por eso es **reproducible dentro de un orden dado**: 0 de 6
difieren en B. Pero su estado es global al proceso y avanza con cada preset anterior, así que
cambiar el orden cambia los números: 6 de 6 difieren en C.

Para que el probador sea determinista de verdad haría falta, además del reloj: fijar
`hueRandomOffsets` y la semilla de `MilkdropNoise`, llamar a `srand` con una constante después de
`projectm_create`, y reiniciar el estado del generador de projectm-eval (o correr un proceso por
preset). Nada de eso está en el parche actual. Mientras tanto, cualquier comparación entre corridas
del probador, por ejemplo entre versiones de un preset, debe tratar diferencias de hasta ~0,03
(mediana) o ~0,4 (máximo) en los clásicos como ruido de medición. En los propios sin fuentes de
azar, la comparación es exacta.

### 3.6.2 Framebuffer y lectura

En la corrida A, los 287 presets cargaron y se dibujaron sin fallas (`estado = ok`) en el FBO del
probador. 284 entradas dieron imagen (brillo > 0) y 3 dieron un cuadro completamente negro: dos
son la misma `Vovan - Bass With Flover.milk` (nombre repetido, se dibujó dos veces la misma copia) y
la otra es `shifter - ralter oilslick b.milk`. No investigué si esos 2 presets son negros por diseño (por ejemplo, porque dependen de una textura o de una condición de
audio) o por otra causa. No es una prueba de `thread_local`, sino de que el destino configurable
funciona con todo tipo de presets.

## 3.7 Validez de la réplica numérica

Método (`e3_validar_modelo.py`): el simulador corre con `--continuo`. En ese modo, la captura del
Draw k contiene exactamente las muestras k·512 … k·512 + 511 de la señal, así que el audio de cada
cuadro es conocido. Con `debug_audio=2` y 8 s de bombo + hi-hat, la réplica reproduce `bass/mid/treb`
con los mismos intervalos entre cuadros (`t_ms`) y se busca el desfase inicial k0 (qué captura tomó
el primer cuadro, que depende del arranque del render). Se compara desde el cuadro 120.

| Repetición | cuadros | k0 | r bass | r mid | r treb | MAE bass | MAE mid | MAE treb |
|---|---|---|---|---|---|---|---|---|
| 1 | 463 | 17 | 0,9904 | 0,9926 | 0,9905 | 0,131 | 0,086 | 0,102 |
| 2 | 463 | 17 | 0,9903 | 0,9927 | 0,9903 | 0,133 | 0,085 | 0,105 |
| 3 | 472 | 8 | 0,9975 | 0,9980 | 0,9973 | 0,040 | 0,033 | 0,041 |

La forma de la señal coincide (r ≥ 0,990 en las tres bandas y las tres repeticiones). El error
absoluto que queda (0,04–0,13) se debe sobre todo al nivel: la media real de `bass` fue 0,84 en las
repeticiones 1 y 2 y 0,99 en la 3. Eso apunta a que el promedio largo de `Loudness` (τ ≈ 4 s) todavía
arrastra el arranque, que la réplica no reproduce: cuadros previos al primer cuadro con audio, `dt`
del primer cuadro y `frame < 50`. Por eso las conclusiones de §3.3 y §3.5 se basan en **diferencias
dentro de la réplica** (576 frente a 512, L frente a L + R) y no en sus valores absolutos.

## 3.8 Discusión

**Sobre la sincronía.** El parche ataca dos de las fuentes de error entre música e imagen que
están dentro de la librería: ruido espectral por uniones y canales ignorados. Casi no toca la
latencia. El ahorro de 1,25 ms del anillo de 512 es pequeño frente a la cuantización a cuadros
(hasta 16,7 ms a 60 Draw/s) y a la ventana de detectabilidad de la asincronía audiovisual de la
UIT, de +45 ms (sonido adelantado) a −125 ms (sonido atrasado) (ITU-R BT.1359-1, 1998). Los
umbrales psicofísicos también son asimétricos y del orden de decenas de milisegundos (Dixon y
Spitz, 1980; Vroomen y Keetels, 2010). La latencia que sí se percibe, la de salidas con mucho búfer
como Bluetooth, la resuelve `audio_delay_ms` en el plugin y no el parche.

**Sobre la detección de golpes.** `Loudness` es un detector de energía relativa por bandas: el
cociente entre la suma espectral del cuadro y un promedio largo (τ ≈ 4 s a 30 fps, por el factor
0,992). Es la misma familia que los primeros métodos por bandas (Scheirer, 1998), sin función de
onset (flujo espectral) ni seguimiento de tempo (Ellis, 2007; Bello et al., 2005). Los detectores en
línea modernos, como el flujo espectral con selección de picos causal de Böck, Krebs y Schedl (2012),
logran mejores detecciones con latencias de pocas decenas de ms. El parche no cambia la familia del
detector: solo le quita ruido y le da control de ganancia. Un detector de golpes propio queda fuera
de este artículo (ver `docs/PLAN_SINCRONIA.md`).

**Sobre la robustez.** Ninguno de los seis cambios añade asignaciones de memoria por cuadro. El
`SpectrumBuffer` mono va en la pila, 2 KiB. Tampoco añaden caminos que puedan lanzar excepciones.
Los valores por omisión (`projectm_target_fbo = 0`, `projectm_projectk_reloj = −1`, s = 1)
reproducen el comportamiento original, salvo el recorte de §3.4 y los cambios intencionales de N y
de la mezcla mono.

**Licencia y distribución.** projectM se distribuye bajo la GNU LGPL 2.1 (`deps/projectm/COPYING`).
projectK enlaza projectM de forma **estática** dentro de `aimp_projectK.dll`. La LGPL 2.1 (§6)
permite combinar la librería con código de otra licencia si el receptor puede modificar la librería
y volver a enlazar. Para eso se le entrega el código de la librería y lo necesario para reconstruir
el ejecutable. El repositorio cumple ese espíritu así:
1. El parche se publica en texto (`patches/projectm_projectK.patch`) y, como indica `LICENSE`, bajo
   LGPL 2.1, la licencia de projectM. El código propio de projectK es MIT.
2. `obtener_dependencias.ps1` descarga exactamente la etiqueta `v4.1.8` y aplica el parche. Con
   `compilar.bat` y `CMakeLists.txt`, cualquiera puede reconstruir la DLL con una projectM
   modificada por él mismo.
3. `deps/` y `build/` están en `.gitignore`, de modo que el repositorio no redistribuye código de
   projectM, solo el diff.

Hay un matiz. Si se publican binarios (la DLL) fuera del repositorio, la LGPL pide acompañarlos del
código fuente completo de la librería modificada, o de una oferta escrita de entregarlo. Apuntar a
la etiqueta original más el parche es la práctica común, pero lo más seguro es adjuntar también el
árbol de projectM ya parcheado (o un archivo con él) junto a cada binario publicado. Esto no es
asesoría legal.

## 3.9 Limitaciones y amenazas a la validez

- **Sin A/B en el binario.** No recompilé projectM sin parche (fue una regla de la tarea). Los efectos
  de N = 576 y de "solo L" se midieron en la réplica. La réplica se validó contra la DLL parcheada
  (§3.7), no contra la original. Que el modelo de la variante original sea correcto se apoya en que
  la diferencia es un parámetro (N, mezcla) dentro del mismo código.
- **Señales sintéticas.** Tono, acorde, ruido y el bombo + hi-hat del simulador. No medí música real
  ni capturas reales de AIMP. El patrón de huecos (512 de cada 735 muestras a 60 Draw/s) es el que
  documenta `docs/PLAN_SINCRONIA_REVISION.md` §18 y el que imita el simulador. El de AIMP real puede
  variar.
- **Carga concurrente.** Mientras corrían el simulador y el probador había otros procesos pesados
  ajenos a este experimento en la misma máquina (otros probadores y simuladores, y AIMP abierto). No
  afectan las métricas del probador (reloj simulado), pero sí el ritmo real de cuadros del simulador
  y, por lo tanto, el `dt` que usa `Loudness`. Por eso reporto los fps medidos y tres repeticiones.
- **Reproducción independiente.** Un revisor volvió a correr `e3_bufer.py` y `e3_mono.py` (la réplica
  es determinista: los JSON salieron con contenido idéntico) y repitió con la DLL real
  s = 0, 1 y 2 (una corrida cada uno, con otros procesos del simulador y del probador activos): σ
  bass = 0,000; 1,085 y 1,469; % en 4 = 0; 5,0 y 13,0; % en 0 con s = 2 = 53,0. Los valores de s = 0 y
  s = 1 caen dentro del rango de la tabla de §3.4.1; los de s = 2 quedan ligeramente por encima
  (σ máx. 1,451; % en 4 máx. 12,4), lo que indica que el rango de 3 repeticiones subestima la
  variabilidad bajo carga.
- **Detección por umbral.** La latencia de §3.3.3 depende del criterio (punto medio en dB). Otro
  criterio desplaza las dos curvas, pero la diferencia entre N = 576 y N = 512 se debe sobre todo a
  la geometría de la ventana.
- **Conjunto del probador.** Las 287 entradas tienen 281 nombres distintos. Como el script copia los
  presets a una carpeta plana, 6 clásicos con el mismo nombre se sobrescribieron y se dibujó una sola
  versión de cada uno. B y C cubren 140 de las 287 (los 96 propios y los primeros 44 clásicos), y
  esos 44 clásicos son en su mayoría presets sin shaders (MilkDrop 1). La cifra de "0 % idénticos"
  en clásicos no debe extrapolarse a los presets con shaders.
- **No medido:** un hilo abandonado que despierte y vuelva a usar GL (el caso que justifica
  `thread_local`); la estabilidad visual de la onda con el alineador de 5 octavas; el costo en CPU de
  la mezcla mono (512 sumas por cuadro, que debería ser despreciable pero no lo cronometré); un caso
  adversarial de dos hilos para `thread_local`; ni la frecuencia de muestreo real que entrega AIMP
  (todo supone 44,1 kHz; a 48 kHz los límites de banda suben un 8,8 %).

## 3.10 Referencias

- projectM Team. *projectM — the open-source MilkDrop-compatible music visualizer*, v4.1.8.
  https://github.com/projectM-visualizer/projectm (LGPL 2.1).
- Geiss, R. *MilkDrop* (Nullsoft). Código liberado por Nullsoft bajo licencia BSD; `MilkdropFFT.cpp`
  de projectM conserva ese aviso de copyright (2005-2013 Nullsoft, Inc.).
- Scheirer, E. D. (1998). Tempo and beat analysis of acoustic musical signals. *Journal of the
  Acoustical Society of America*, 103(1), 588–601.
- Bello, J. P., Daudet, L., Abdallah, S., Duxbury, C., Davies, M., & Sandler, M. B. (2005). A tutorial
  on onset detection in music signals. *IEEE Transactions on Speech and Audio Processing*, 13(5),
  1035–1047.
- Ellis, D. P. W. (2007). Beat tracking by dynamic programming. *Journal of New Music Research*,
  36(1), 51–60.
- Böck, S., Krebs, F., & Schedl, M. (2012). Evaluating the online capabilities of onset detection
  methods. *Proc. 13th ISMIR*, 49–54.
- Harris, F. J. (1978). On the use of windows for harmonic analysis with the discrete Fourier
  transform. *Proceedings of the IEEE*, 66(1), 51–83.
- ITU-R (1998). *Recommendation BT.1359-1: Relative timing of sound and vision for broadcasting*.
- Dixon, N. F., & Spitz, L. (1980). The detection of auditory visual desynchrony. *Perception*, 9(6),
  719–721.
- Vroomen, J., & Keetels, M. (2010). Perception of intersensory synchrony: A tutorial review.
  *Attention, Perception, & Psychophysics*, 72(4), 871–884.
- Matsumoto, M., & Nishimura, T. (1998). Mersenne Twister: a 623-dimensionally equidistributed
  uniform pseudo-random number generator. *ACM Transactions on Modeling and Computer Simulation*,
  8(1), 3–30.
- Free Software Foundation (1999). *GNU Lesser General Public License, version 2.1*.
