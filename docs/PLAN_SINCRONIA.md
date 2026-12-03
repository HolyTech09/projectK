# Plan de implementación de projectK: mejor sincronía con la música y mejores visuales

Este plan es solo de investigación: no modifiqué ningún archivo. Revisé directamente los números de línea de `PCM.cpp`, `AudioConstants.hpp`, `ProjectM.cpp`, `motor.cpp` y `test/simulador.cpp`. Varias citas de los informes previos para `PCM.cpp` no coincidían con el código (por ejemplo "154-167", "198-200" y "221"). Las correctas son: `AddToBuffer` en 10-33, `UpdateFrameAudioData` en 49-68, las bandas solo del canal izquierdo en 64-66 y `vol` en 87.

## 0. Defectos actuales del envío de audio (corregir ya)

| # | Defecto | Dónde | Consecuencia |
|---|---|---|---|
| D1 | Se pegan capturas de 512 muestras que no son continuas. projectM guarda un anillo de 576 muestras (`AudioConstants.hpp:8`), así que cada cuadro mezcla 64 muestras viejas con 512 nuevas y hay un salto en la posición 64, dentro de la ventana de la FFT (480 muestras) y de la onda que se dibuja | `src/motor.cpp:571-577`, `PCM.cpp:10-33` | Ruido en todo el espectro: mid y treb inflados, bass ruidoso, falsos "golpes" y una onda con quiebres |
| D2 | Se envían todas las capturas acumuladas, hasta 4096 cuadros (`motor.cpp:573`, `429-434`), pero solo sobreviven las últimas 576 | `src/motor.cpp:429-434` | Trabajo inútil. Si el render va atrasado, se analiza audio viejo |
| D3 | El limitador de FPS usa `GetTickCount64`, que avanza en saltos de unos 15,6 ms, y lo compara con 16 ms. Un cuadro saltado no incrementa `cuadro_id`, así que `dibujar` espera los 40 ms completos | `src/motor.cpp:437-439`, `594-596` | Tirones, un retraso variable entre audio e imagen y el hilo de la interfaz de AIMP bloqueado |
| D4 | `beat_sensitivity` no hace nada: projectM lo guarda y nunca lo lee | `ajustes.cpp:55`, `motor.cpp:235`, `ProjectM.cpp:299` | El ajuste engaña al usuario |
| D5 | `projectm_set_fps(fps_max)` hace que los presets vean "fps=60" aunque el ritmo real sea otro | `motor.cpp:244`, `ProjectM.cpp:449` | Los presets que compensan con `fps` van a la velocidad equivocada |
| D6 | Se ignora el reproductor: `SystemNotification` está vacío y no hay hook de mensajes | `src/plugin.cpp:127` | Los cambios de preset no siguen las canciones, y tras una pausa el temporizador ya expiró y bass y vol se disparan |
| D7 | Las bandas bass, mid y treb solo usan el canal izquierdo | `PCM.cpp:64-66` | El contenido panoramizado a la derecha no mueve nada |
| D8 | El hilo de render abandonado se suelta con `detach()` sin fijar la DLL | `motor.cpp:519-522` | Puede cerrar AIMP de golpe si se descarga el plugin. Hay que corregirlo antes de añadir cualquier otro hilo |
| D9 | Se ignora la clave `preset_duration_modifier` y nunca se llama a `projectm_set_easter_egg` | `ajustes.cpp:52-66`, `motor.cpp:235-244` | Los cortes caen exactamente cada 30 s y se sienten mecánicos |
| D10 | "Anterior" con Shift+clic llama a `play_previous`, que en modo aleatorio elige al azar | `motor.cpp:335-337`, `Playlist.cpp:249-253` | No vuelve al preset anterior |

**Limitación del simulador:** `test/simulador.cpp:116` genera audio **continuo** (`t = (cuadro*512+i)/44100`). Por eso el simulador no reproduce los huecos reales de AIMP y no muestra D1. Además, `Nucleo::QueryInterface` devuelve `E_NOINTERFACE` (línea 50). Esto sirve para comprobar que el hook de mensajes falla sin romper nada.

---

## Conflictos entre los informes y cómo los resuelvo

1. **Cómo eliminar el salto (D1).** Las opciones eran: (a) parchear `AudioBufferSamples = 512`, (b) hacer un fundido en la unión de capturas o (c) enviar solo la última captura.
   **Decisión:** (c) más (a). Con un anillo de 512 y una sola captura por cuadro, la ventana es audio continuo y el fundido sobra. El fundido sigue sin dar continuidad real: solo esconde el escalón. El precio es que el alineador de onda queda con 32 muestras de margen en vez de 96 (`WaveformAligner.cpp:15-26`), así que hay que comparar A/B con presets de onda. Si se ve peor, la salida es parchear `CopyNewWaveformData`/`UpdateSpectrum` para que la FFT lea las 480 muestras más nuevas.

2. **Dónde corre el detector de ritmo: hilo de AIMP o hilo de render.**
   **Decisión:** en el hilo de AIMP, dentro de `Motor::dibujar`, **antes** de tomar `mtx_`, con marca de tiempo QPC y protegido con SEH. Así sobrevive a los reinicios del render (`motor.cpp:547-552`) y cuesta menos de 50 µs. Sus decisiones pasan al render por `Compartido`.

3. **Espectro de AIMP o FFT propia.**
   **Decisión:** FFT propia de 512 puntos sobre `WaveForm`, porque su escala es conocida. `Spectrum[3][256]` queda como experimento para cuando se haya medido.

4. **Captura loopback de WASAPI.** Un informe la consideraba de alto impacto. Otro señalaba que no corrige el problema principal y que capta todo el audio del sistema.
   **Decisión:** fase 4, opcional, y solo si las mediciones de la fase 0 muestran una latencia o un desfase que el ajuste de desfase (`audio_delay_ms`) no resuelve. Por defecto, apagada.

5. **Detectar cambios de pista.**
   **Decisión:** usar el hook de mensajes `IAIMPServiceMessageDispatcher::Hook` (eventos fiables). Como respaldo, consultar `GetPosition` aproximadamente una vez por segundo si el hook no está disponible.

6. **Quién decide los cambios: tomar el callback `switch_requested` o bloquear projectM.** Un informe proponía tomar el callback para el sorteo ponderado. Otro proponía bloquear projectM y llamar a `play_next` desde el analizador.
   **Decisión:** un único **"director"** en el hilo de render. Se llama a `projectm_set_preset_locked(pm_, true)`, que apaga el temporizador y el corte duro de projectM (`ProjectM.cpp:240`, `289`) pero no impide las cargas manuales. El director elige **cuándo** (Ritmo, eventos de pista o un temporizador de respaldo) y **cuál** (sorteo ponderado y llamada a `projectm_playlist_set_position`). No hace falta tomar el callback. Con `sync_mode=0` se conserva el comportamiento actual.

7. **`beat_sensitivity`: parchear projectM o aplicarlo al umbral propio.**
   **Decisión:** las dos cosas, separadas. Se parchea `PCM::GetFrameAudioData` (`PCM.cpp:79-87`) con `x = 1 + (x-1)*s`, porque eso es lo que ven los presets. El detector propio tiene su clave `onset_sensitivity`.

8. **Rehacer las bandas para que "bass" siga al bombo.** Cambia el carácter clásico de MilkDrop.
   **Decisión:** fase 3, detrás de `bandas=clasico|musical` y con `clasico` por defecto. La mezcla L+R (D7) entra antes, en la fase 2, porque no cambia ese carácter.

9. **Control automático de ganancia (AGC).** Las bandas ya son relativas, porque se dividen por su media de unos 4 s.
   **Decisión:** un AGC suave solo para la amplitud de la onda y del espectro, detrás de una clave de configuración y **después** de medir si `WaveForm` se toma antes o después del volumen de AIMP.

10. **Los fps que ven los presets.**
    **Decisión:** informar los fps reales medidos, suavizados y actualizados una vez por segundo, separados del limitador `fps_max`.

---

## Fase 0: Medir antes de tocar (1 día, sin riesgo)

Todo esto va detrás de `debug_audio=1`, escribiendo en la bitácora de `ajustes.cpp`.

- **Ritmo de Draw:** registrar las diferencias de QPC entre llamadas a `dibujar`, con media y percentiles 5 y 95.
- **Continuidad:** calcular la correlación cruzada entre capturas consecutivas para saber si hay hueco, solape o continuidad. Probarlo con un archivo de clics a 120 BPM o un barrido de seno.
- **Volumen:** calcular el RMS de `WaveForm` con el volumen de AIMP al 100 % y al 20 %. Así se sabe si la captura es anterior o posterior al volumen.
- **Pausa:** comprobar si Draw sigue llegando en pausa o detenido, sin `NOT_SUSPEND`.
- **Latencia:** medir a oído con una pista de clics y un preset que destelle con `bass`.
- **Simulador:** añadir el modo `--gaps`, que avanza `t` en `fps_aimp`→735 muestras por Draw en vez de 512, para reproducir el patrón real. Añadir también la medida "bass vs. golpe": registrar `bass` por cuadro con `projectm_pcm_get_...`, o a través de un hook de depuración, y correlacionarlo con `golpe`.

**Comprobación:** queda un informe en la bitácora con números. Estos números fijan los valores por defecto de `audio_delay_ms` y `beat_offset_ms`.

---

## Fase 1: Gran mejora de sincronía con poco riesgo (2-3 días)

| Elemento | Cambio | Archivos | Efecto visible | Esfuerzo / riesgo | Verificación |
|---|---|---|---|---|---|
| 1.1 Una captura limpia por cuadro (D1, D2) | En `dibujar`, sobrescribir un búfer fijo de 512×2 "última captura" con su QPC y una bandera "fresca", en vez de añadir al final. En `producir`, enviar solo esa captura y solo si es fresca. Parche `AudioBufferSamples = 512`, anotado en las notas de parches | `src/motor.cpp:571-577`, `429-434`, `motor.h` (Compartido), `deps/projectm/.../AudioConstants.hpp:8` | Onda sin quiebres, bass, mid y treb menos nerviosos, menos "falsos golpes" | Pequeño. Riesgo: el alineador tiene menos margen, así que hay que comparar A/B la onda | Simulador `--gaps`: varianza de `treb` con un tono estable antes y después (debe bajar). Capturas BMP de presets de onda. `projectm_pcm_get_max_samples()` debe devolver 512 |
| 1.2 Ritmo de cuadros estable (D3) | Pasar a QPC o `steady_clock` con objetivo acumulado (`next += 1/fps`). Si el render va a saltar el cuadro, publicar algo que despierte a Draw al momento (por ejemplo un `trabajo_id`), o que Draw no espere. Bajar la espera de 40 ms a unos 20 ms | `src/motor.cpp:437-439`, `159-167`, `594-596` | Movimiento fluido, retraso audio-imagen constante y una interfaz de AIMP más ágil | Pequeño, bajo | Registrar el tiempo dentro de `dibujar` (p95 por debajo de 20 ms). En el simulador, los fps efectivos deben acercarse a `fps_max` sin tirones |
| 1.3 `beat_sensitivity` funcional (D4) | Parche en `PCM::GetFrameAudioData` o justo después de `GetFrameAudioData` en `ProjectM::RenderFrame`: `x = 1+(x-1)*s` para bass, mid y treb y sus `_att`, antes de calcular `vol`. Ampliar el límite a 0..4 | `PCM.cpp:79-87`, `ProjectM.cpp:109`, `299` | Un control real de "reactividad" | Pequeño, muy bajo (con s=1 todo queda igual) | En el simulador, la amplitud de `bass` con s=0,5, 1 y 2 debe escalar como se espera |
| 1.4 Mezcla mono para las bandas (D7) | `PCM.cpp:64-66`: crear `m_spectrumMono = 0.5*(L+R)` y pasarlo a `m_bass`, `m_middles` y `m_treble` | `PCM.cpp` | Reacción equilibrada en estéreo | Pequeño, despreciable | Simulador con L=0 y R=señal: `bass` debe reaccionar |
| 1.5 fps reales para los presets (D5) | Media móvil del intervalo entre `render_frame`. Llamar a `projectm_set_fps` una vez por segundo con el valor redondeado | `src/motor.cpp:244`, `producir` | Los presets van a la velocidad correcta | Pequeño, bajo | En el simulador, cambiar `Sleep(16)` a `Sleep(33)` y comprobar en la bitácora que el valor informado es unos 30 |
| 1.6 Fijar la DLL antes de `detach` (D8) | `GetModuleHandleExW(PIN \| FROM_ADDRESS, ...)` | `src/motor.cpp:519-522` | Ninguno, salvo menos cierres de AIMP | Mínimo, nulo | Prueba de congelamiento existente (`PROJECTK_PRUEBA_*`, `motor.cpp:444-445`) más `Finalize` |
| 1.7 Desfase audio-imagen | Anillo de unas 32 capturas con QPC. Se envía la más nueva con `qpc <= ahora - audio_delay_ms`. Clave `audio_delay_ms`, 0..400 ms, por defecto 0 (o el valor medido en la fase 0) | `motor.cpp`, `ajustes.cpp/.h` | Corrige Bluetooth y salidas con mucho búfer | Pequeño, muy bajo | Pista de clics: ajustar a oído hasta que el destello coincida |

---

## Fase 2: Que el visualizador siga las canciones (3-5 días)

**2.1 Hook de eventos del reproductor (D6).**
- **Cambio:** en `Plugin::Initialize`, `QueryInterface` a `IID_IAIMPServiceMessageDispatcher` y `Hook()` con un objeto COM `IAIMPMessageHook`. `CoreMessage` solo toca atómicos:
  - `track_seq++` con `STREAM_START` y `STREAM_START_SUBTRACK`.
  - `player_state = AParam1` con `PLAYER_STATE`.
  - `seek_seq++` con `PROPERTY_VALUE` cuando `AParam1 == PLAYER_POSITION`.

  Se llama a `Unhook` en `Finalize` antes de liberar `g_core`. Si `QueryInterface` falla, se registra en la bitácora y se sigue.
- **Archivos:** `src/plugin.cpp:115-127`; `apiMessages.h:478-549`, `596-617`.
- **Riesgo:** bajo si no se bloquea nunca ni se toma `mtx_`.
- **Verificación:** el simulador debe seguir dando "RESULTADO: OK", porque su núcleo devuelve `E_NOINTERFACE`. En AIMP real, la bitácora debe registrar cada evento al cambiar de pista, pausar o saltar.

**2.2 Cambio de preset al empezar una pista y título en pantalla.**
- **Cambio:** cuando el render ve `track_seq`, se fija `soft_cut` con el crossfade de AIMP (propiedad 11, limitado a 2-6 s) y se llama a `projectm_playlist_play_next(pl_, false)` dentro de `protegido()`. Se respeta un mínimo de 5 s entre cambios. El texto "Artista - Título" se lee con `IAIMPServicePlayer::GetInfo` en `dibujar`, no en el hook, y se muestra con `pintar_textos` (`motor.cpp:635`). Clave `switch_on_track_change=1`.
- **Verificación:** saltar pistas rápido no debe disparar cambios en ráfaga. Hay que comprobar si `STREAM_START` llega al principio o al final del crossfade.

**2.3 Pausa, stop y salto de posición.**
- **Cambio:** si no está en reproducción, `set_preset_locked(true)`. Al reanudar se restaura y se descartan unos 0,5 s de audio. Parche pequeño que añade `Loudness::Reset()` y la API C `projectm_pcm_reset_levels` para evitar el pico current/longAvg. Al saltar de posición, se vacía el anillo de capturas.
- **Verificación:** pausar 60 s y reanudar no debe provocar un cambio de preset inmediato ni un estallido de `vol` (comprobar en la bitácora).

**2.4 Arreglos baratos de selección (D9, D10).**
- Usar `projectm_set_easter_egg` con sigma de unos 0,3 × `preset_duration`, leyendo `preset_duration_modifier`.
- Hacer que ANTERIOR llame a `projectm_playlist_play_last`, con historial propio para que el descarte no lo borre (`Playlist.cpp:144`).
- **Deduplicar por nombre en minúsculas:** recorrer la carpeta a mano, agrupar con `nombre_preset()` (`ajustes.cpp:26`) y añadir con `projectm_playlist_add_presets`. Preferencia de carpetas: milkdrop_200 > milkdrop > projectM > milkdrop_104 > yin. La biblioteca pasa de 1910 entradas a unas 1283, y el modo aleatorio queda parejo.
- **Archivos:** `motor.cpp:254-262`, `335-337`, `ajustes.cpp`.
- **Riesgo:** muy bajo.

---

## Fase 3: Ritmo musical y cortes en el tiempo justo (1-2 semanas)

**3.1 Módulo `src/ritmo.cpp/.h`.**
- Escrito en C++17 puro, sin reservas de memoria tras el arranque y protegido con SEH. Se llama desde `Motor::dibujar` antes del lock, como `alimentar(L, R, 512, qpc)`.
- **Proceso:**
  - Mezcla mono, ventana de Hann y FFT radix-2 de 512 puntos.
  - Unas 24 bandas logarítmicas de 40 Hz a 16 kHz, comprimidas con `log1p(100E)`.
  - Flujo espectral tipo SuperFlux, más un flujo propio de graves (<150 Hz) y otro de agudos (>5 kHz).
  - Remuestreo a una rejilla de 100 Hz usando el QPC.
  - Picos sobre el umbral adaptativo `1,4·mediana(1 s) + 0,05·media`, con un mínimo de 80 ms entre picos.
  - Tempo cada 250 ms: autocorrelación de 6 s más un filtro peine, con un sesgo log-gaussiano centrado en 120 BPM y corrección de octava. Se usa la etiqueta BPM (`apiFileManager.h:56`) como sesgo e histéresis de 3 estimaciones.
  - Fase con una PLL que predice los beats.
  - Primer tiempo del compás por votación mod 4 entre el flujo de graves y el cambio armónico.
  - Contadores de compás y de frase.
- **Secciones:** BREAKDOWN, cuando la energía grave cae 6 dB o más durante al menos 1 compás. BUILD. DROP, cuando sube 8 dB o más tras un BREAKDOWN de al menos 2 compases, con 8 compases de pausa obligatoria entre eventos. Novedad de sección cada 4+4 compases.
- **Salida:** `Estado{bpm, confianza, fase, beat_en_compas, frase_idx, eventos}`, que llega al render por `Compartido`.

**3.2 Director de presets.** Con `sync_mode=1`:
- `preset_locked=true` y corte duro de projectM apagado.
- **Frase:** si el preset lleva al menos `min_preset_bars` (16) y hay una frontera de sección o se superan `max_preset_bars` (32/64), se fija `soft_cut = 1 compás` (240/bpm, limitado a 1-6 s) **un compás antes** de la frontera y se llama a `play_next(false)`. Así el preset nuevo entra justo en el primer tiempo.
- **DROP:** con `drop_hardcut=1`, `play_next(true)` en ese mismo cuadro.
- **Confianza baja** (<0,3) o silencio: vuelve al temporizador actual.
- `soft_cut_duration` se cambia **solo** justo antes de `play_next`, nunca a mitad de una mezcla (`TimeKeeper.cpp:57-60`).
- Los clics siguen funcionando igual.

**3.3 Bandas "musicales" (opcional).**
- **Cambio:** con `bandas=musical`, `Loudness::SumBand` usa rangos en Hz: bass 20-250 Hz, mid 250-2000 Hz y treb 2-11 kHz, con al menos 3 bins por banda y suma sin ecualizar. La tabla actual da casi peso cero a 40-120 Hz (`MilkdropFFT.cpp:84-92`).
- **Alternativa menos invasiva:** el parche `projectm_set_audio_override(bass, mid, treb, peso)`, para que Ritmo inyecte pulsos con ataque seco en los beats predichos, mezclados con los valores de projectM.

**Verificación de la fase 3:** nuevas señales de prueba en el simulador, con `audio()` parametrizada por `--bpm N --compas 4 --drop T`. Bombo de 60 Hz con caída exponencial y hi-hat de ruido en las corcheas. Un BREAKDOWN de 8 compases sin bombo y luego un DROP. Además el modo `--gaps`.
- Con 90, 120, 128 y 174 BPM, el BPM detectado debe quedar a menos del 2 % en menos de 4 s, y 174 no debe salir como 87 cuando hay etiqueta BPM.
- El error de fase de los beats predichos debe ser menor de 30 ms (la bitácora registra `t_beat` contra el beat real).
- El DROP se detecta a menos de un Draw del bombo, y no hay falsos DROP en una pista "rock" sin breakdown.
- Los cambios de preset caen en múltiplos de 32 beats, comprobado con la bitácora de cambios.
- Coste: menos de 50 µs por Draw, medido con QPC.

---

## Fase 4: Mejores visuales y elección más inteligente (en paralelo con la fase 3)

| Elemento | Cambio | Archivos | Efecto | Esfuerzo / riesgo | Verificación |
|---|---|---|---|---|---|
| 4.1 Malla | Por defecto 64×48, perfil "alto" de 96×72 | `ajustes.h:12` | Deformación, zoom y rotación más suaves (solo cuesta CPU) | Mínimo, bajo | Capturas BMP A/B y tiempo por cuadro |
| 4.2 Supersampling adaptativo | `render_scale` 1,0-2,0 con `projectm_set_window_size(w*s, h*s)`. `glBlitFramebuffer(GL_LINEAR)` a un FBO del tamaño de pantalla y luego `glReadPixels`. Baja un paso si el render supera 0,8×presupuesto durante 2 s. Reemplaza el estirado `HALFTONE` de la CPU (`motor.cpp:607-609`). MSAA no sirve porque projectM dibuja en sus propias texturas (`ProjectM.cpp:173-191`) | `motor.cpp:311-323`, `461-465` | Menos dientes de sierra y más nitidez | Medio, bajo-medio | Simulador con presets HLSL pesados: los fps se mantienen y la escala baja sola |
| 4.3 Lectura asíncrona con PBO | Doble PBO para `glReadPixels` | `motor.cpp:461-465` | Unos 16 ms menos de retraso visual | Medio, bajo-medio | Prueba de congelamiento y menor tiempo de lectura |
| 4.4 Estadísticas de calidad en vivo | Cada 2 cuadros, submuestreo de `px_` a 64×36: luminancia, colorido, movimiento, destellos por segundo y correlación movimiento/onsets (sync_score). Marca automática de presets oscuros, estáticos, estroboscópicos (más de 3 destellos/s) o rotos. Se guardan en `presets.tsv`, con escritura atómica | `motor.cpp`, archivo nuevo `calidad.cpp` | Desaparecen los presets negros o congelados y se favorecen los que "bailan" | Medio, bajo | Comparar con 30-50 presets etiquetados a mano |
| 4.5 Sorteo ponderado sin repeticiones | El director elige con `discrete_distribution`: peso = fRating × voto del usuario × calidad × coincidencia de energía × novedad (excluye los últimos 40) | `motor.cpp` | Más presets buenos y adecuados al momento de la canción | Medio, bajo | Bitácora de 1000 sorteos: sin repeticiones en 40 y frecuencias proporcionales al peso |
| 4.6 Gestos | Ctrl+Shift+clic: me gusta, favorito, neutro. Shift+clic central: fijar el preset. Ctrl+clic central: modo (todos / favoritos / según energía) | `motor.cpp:672-677` | Control del usuario | Pequeño, bajo | Probar en AIMP 5.40 que los modificadores llegan a `Click` |
| 4.7 AGC suave | Solo si la fase 0 muestra que la captura es posterior al volumen. Objetivo de RMS 0,25, ganancia máxima ×8, puerta por debajo de −55 dBFS y limitador `tanh` | `motor.cpp` (o Ritmo) | Onda visible aunque el volumen esté bajo | Pequeño, bajo | Simulador con amplitud ×0,1: el tamaño de la onda se mantiene |
| 4.8 Loopback de WASAPI (opcional) | Hilo propio que se puede abandonar (con la DLL fijada), anillo SPSC sin bloqueos, `audio_source=aimp\|auto\|loopback` y vuelta automática a AIMP si capta silencio o no correlaciona. Enlazar ole32, uuid y avrt | archivo nuevo `captura.cpp`, `CMakeLists.txt:46-48` | Audio continuo y una detección de onsets completa | Grande, medio | Solo si la fase 0 lo justifica. No funciona con salidas en modo exclusivo o ASIO |

---

## Orden recomendado y resultado esperado

1. **Fase 0.** Mediciones y modo `--gaps` del simulador.
2. **Fase 1.** Elementos 1.1, 1.2 y 1.6 primero; luego 1.3, 1.4, 1.5 y 1.7. Resultado: reacción limpia y estable, y un control de reactividad que funciona.
3. **Fase 2.** Resultado: los presets cambian con cada canción, no hay saltos tras una pausa y la selección queda pareja.
4. **Fase 3.** Resultado: cortes en frases y drops, y mezclas de un compás de duración.
5. **Fase 4.** Más calidad de imagen y elección inteligente. El loopback solo si los datos lo justifican.

Cada cambio de comportamiento lleva su clave en el archivo de configuración, con un valor por defecto conservador. Cada parche de projectM (`AudioConstants`, `PCM`, `Loudness::Reset`, el límite de sensibilidad y opcionalmente la inyección de audio) se anota en las notas de parches del fork.

**Archivos citados:**
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\motor.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\plugin.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\ajustes.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\test\simulador.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\PCM.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\AudioConstants.hpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\ProjectM.cpp`