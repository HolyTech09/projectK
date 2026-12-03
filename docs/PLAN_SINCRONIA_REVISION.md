# Revisión adversarial del plan projectK

Revisé el plan contra el código. No modifiqué ningún archivo.

## Correcciones

### A. Afirmaciones técnicas incorrectas o imprecisas

1. **La FFT no usa "las 480 más nuevas"; usa las 480 más viejas del anillo.**
   - `CopyNewWaveformData` copia en orden de más vieja a más nueva, empezando en `m_start` (`deps/projectm/src/libprojectM/Audio/PCM.cpp:111-119`).
   - La FFT se crea con `m_fft{WaveformSamples,...}` (`Audio/PCM.hpp:105`) y solo lee `idx < m_samplesIn` (`Audio/MilkdropFFT.cpp:163`).
   - Con 576 muestras en el anillo, las 96 más nuevas nunca entran a la FFT.
   - El salto en la posición 64 sí cae dentro de la ventana, así que D1 es correcto en lo esencial.
   - Pero la ventana es Hann: `envelopePower = 1.0` por defecto (`MilkdropFFT.hpp:55`, `MilkdropFFT.cpp:62-66`). En la muestra 64 de 480 pesa unos 0,165. El escalón se atenúa a una sexta parte. "Ruido en todo el espectro" exagera: es una fuga moderada. Hay que medirla en la fase 0 antes de venderla como la causa principal.

2. **D2 está mal planteado.** El anillo conserva siempre las 576 muestras más nuevas (`PCM.cpp:20-33`). Aunque el render vaya atrasado, projectM no analiza audio viejo: solo se pierde trabajo.
   - El límite también es otro. El búfer se recorta cuando pasa de 16384 floats (8192 cuadros estéreo) y queda en 4096 cuadros (`src/motor.cpp:573`). No es "hasta 4096".

3. **Parchear `AudioBufferSamples = 512`.** Lo que dice el plan es correcto: los octavos bajan de 6 a 5 y el margen del alineador queda en 32 (`Audio/WaveformAligner.cpp:15,26`). `projectm_pcm_get_max_samples` devuelve esa constante (`ProjectMCWrapper.cpp:348`).
   - Falta un detalle: la FFT seguirá leyendo 480 de 512 y dejará fuera las 32 más nuevas. Es aceptable, pero hay que anotarlo.
   - La opción alternativa del plan, un offset en `CopyNewWaveformData`, es igual de pequeña. Además evita el problema del alineador sin cambiar el tamaño del anillo. Conviene preferirla, o al menos probarla en A/B.

4. **"Registrar bass con `projectm_pcm_get_...`" (fase 0): esa función no existe.** `audio.h` solo expone `projectm_pcm_get_max_samples` y `add_*` (`api/include/projectM-4/audio.h:42-93`). Para medir bass hace falta un parche de depuración o calcularlo por fuera.

5. **"Propiedad 11" del crossfade es ambigua.**
   - `AIMP_MSG_PROPERTY_BASE + 11` es TEMPO (`apiMessages.h:319`).
   - El crossfade es `AIMP_PLAYER_PROPID_AUTOSWITCHING_CROSSFADE = 11`, en milisegundos, y se lee con `IAIMPPropertyList` de `IAIMPServicePlayer` (`apiPlayer.h:58`).
   - Solo vale si `AUTOSWITCHING` (10) está activo. En los cambios manuales cuenta la propiedad 21 (`apiPlayer.h:63`).

6. **Citas desfasadas.**
   - `Nucleo::QueryInterface` está en `test/simulador.cpp:48`, no en la 50.
   - `RemoveItem` borra el historial en `playlist/Playlist.cpp:142`, no en la 144.
   - El modo aleatorio de `PreviousPresetIndex` está en `Playlist.cpp:247-252`. D10 es correcto.

7. **4.3 (PBO): el efecto está al revés.** La lectura asíncrona con doble PBO **añade** un cuadro de retraso, porque se lee el cuadro N-1. Lo que reduce es el bloqueo del hilo de render, no la latencia. Esto contradice el objetivo de sincronía, así que si se hace, hay que compensarlo en `audio_delay_ms`.

8. **El pico de `vol` tras una pausa (D6 y 2.3) depende de si Draw sigue llegando.**
   - Si AIMP suspende Draw, la siguiente llamada trae un `secondsSinceLastFrame` enorme. Entonces `AdjustRateToFps` deja el factor en casi 0 (`Audio/Loudness.cpp:53-58`), `longAverage` toma el valor actual y el valor relativo queda en 1. No hay pico.
   - El pico real aparece cuando llega **silencio** (Draw sigue con ceros). `longAverage` decae hasta un poco más de 0,001 y al volver el sonido el cociente se dispara (`Loudness.cpp:49`).
   - La fase 0 ya mide esto. El plan debe condicionar la solución al resultado.
   - Hay una alternativa más barata que `Loudness::Reset` y una API C nueva. Como ya se parchea `GetFrameAudioData` por la sensibilidad, ahí mismo se puede limitar x a 3–4 como máximo.

### B. Defectos reales que el plan ignora o contradice

9. **Desbloquear tras una pausa provoca un cambio inmediato (2.3).**
   - El temporizador es de reloj real y no se detiene (`TimeKeeper.cpp:19-23,79`).
   - `SetPresetLocked(false)` pone `m_presetChangeNotified = false` (`ProjectM.cpp:289`). Si el temporizador ya expiró, el siguiente cuadro pide cambio (`ProjectM.cpp:115-118`). El propio código lo reconoce en un ToDo (`ProjectM.cpp:286-287`).
   - Esto choca con la verificación del plan ("no debe provocar un cambio inmediato").
   - **Solución:** con el director, dejar `locked = true` siempre (también con `sync_mode = 0` cuando hay pausa) y llevar un temporizador propio que se detenga en pausa. La otra salida es cargar un preset al reanudar, porque `StartPreset` reinicia el temporizador.

10. **Riesgo de deadlock en el director.** El callback `al_cambiar` toma `c_->mtx` (`src/motor.cpp:295`) y se ejecuta dentro de `projectm_playlist_play_next` o `set_position`. Si el director llama a esas funciones con `c_->mtx` tomado, el render se cuelga, porque `std::mutex` no es recursivo. El vigilante lo marcaría como congelado y metería un preset inocente en la lista negra. Hay que dejarlo escrito como regla.

11. **La carga de un preset es síncrona y su duración es impredecible.** `projectm_load_preset_file` compila los shaders en el hilo de render (`playlist/PlaylistCWrapper.cpp:149`).
    - Un corte "en el primer tiempo", sobre todo el DROP con `play_next(true)`, se retrasa decenas o cientos de ms y congela la imagen justo en el golpe.
    - Falta medir el tiempo de carga (p50 y p90 en la bitácora) y adelantar el corte suave esa cantidad. Con eso, el "corte duro en el drop" queda como opcional y apagado por defecto.
    - Además, un nuevo `StartPresetTransition` durante otra mezcla la termina de golpe (`ProjectM.cpp:250-254`). El mínimo entre cambios tiene que ser mayor que el `soft_cut` vigente.

12. **D3: el arreglo más simple es quitar el limitador.**
    - El render ya va al ritmo de Draw: un render por cada pedido (`motor.cpp:134,146`).
    - `fps_max` solo sirve si AIMP pide más de 60. Con la cuenta entera 1000/60 = 16 (`motor.cpp:439`) y la resolución de 15,6 ms de `GetTickCount64`, se salta más o menos la mitad de los cuadros, y cada salto bloquea Draw 40 ms (`motor.cpp:595`).
    - **Arreglo mínimo:** `fps_max = 0` por defecto, o que un salto también incremente un contador de "pedido atendido".
    - **Mejor a medio plazo:** un modelo en tubería, donde Draw muestra el último cuadro sin esperar y la latencia fija de un cuadro se compensa con `audio_delay_ms`. Así el hilo de la interfaz de AIMP no se bloquea nunca. Bajar la espera a 20 ms es solo un parche.

13. **La sensibilidad también mueve los cortes duros.** Escalar bass, mid y treb cambia `vol`, y con eso el disparo del corte duro (`ProjectM.cpp:122`). Hay que documentarlo o aplicar la escala después de guardar `m_previousFrameVolume`.

14. **Desfase y detector de ritmo deben ser coherentes.** `audio_delay_ms` (1.7) retrasa el audio que ve projectM. Ritmo (3.1) corre sobre el audio sin retrasar. Las predicciones de la PLL y del director tienen que desplazarse ese mismo `audio_delay_ms`, más `beat_offset_ms`, o los cortes quedarán desfasados respecto a los presets.

15. **Falta la frecuencia de muestreo.** Las bandas en Hz (3.1, 3.3) y el modo `--gaps` (735 = 44100/60) suponen 44,1 kHz, pero el SDK no la informa en `TAIMPVisualData` (`apiVisuals.h:42-47`). Hay que medirla o leerla del `FileInfo` de la pista. A 48 o 96 kHz las bandas se mueven.

16. **Desde qué hilo se llama a AIMP.** El hook llega en el hilo principal de AIMP. El simulador supone que Draw corre en otro hilo (`test/simulador.cpp:157`).
    - Llamar a `IAIMPServicePlayer::GetInfo` dentro de `dibujar` en cada Draw reserva objetos COM y quizá no sea seguro entre hilos.
    - Es mejor leer título y artista en el hook, con `AIMP_MSG_EVENT_PLAYING_FILE_INFO` (`apiMessages.h:544`), en el hilo principal y solo cuando cambian. Se copian bajo un mutex pequeño y propio, nunca `mtx_` ni `c_->mtx`.
    - El objeto hook debe vivir en el `Plugin`. Hay que llamar a `Unhook` en `Finalize` antes de `g_core->Release()` (`src/plugin.cpp:123-126`).

### C. Exceso de ingeniería o metas poco realistas

17. **La resolución de la FFT de Ritmo no alcanza para los graves.** Una FFT de 512 puntos a 44,1 kHz tiene bins de 86 Hz. Por debajo de 150 Hz, el "flujo de graves" es en la práctica un solo bin (el bin 1), y las "24 bandas desde 40 Hz" tienen 0 o 1 bin en lo bajo.
    - Para el bombo es mejor un biquad pasa-bajos de unos 150 Hz más energía RMS en el dominio del tiempo sobre las 512 muestras: más barato y más preciso.
    - Detectar el primer tiempo por "cambio armónico" (croma) con bins de 86 Hz no es viable.

18. **Cobertura de los onsets.** Cada Draw trae 11,6 ms de audio. A 25–60 Draw/s se cubre entre el 29 % y el 70 % del tiempo. Los hi-hats y los transitorios cortos que caen en los huecos se pierden.
    - Con eso, la meta de "<30 ms de error de fase" y "DROP a menos de un Draw" no está justificada.
    - Hay que fijarla después de medir la cobertura en la fase 0. Si la cobertura es baja, el loopback (4.8) deja de ser opcional para la fase 3.

19. **La fase 3 tal como está escrita es un proyecto de investigación.** Incluye primer tiempo del compás, BUILD/BREAKDOWN/DROP, frases 4+4 y corrección de octava con etiqueta BPM.
    - **Versión mínima propuesta:** onset de graves, tempo por autocorrelación, PLL y cortes alineados con el beat cada N beats. Lo demás, solo si la mínima funciona.
    - 4.4 y 4.5 (calidad en vivo y sorteo ponderado de cinco factores) también pueden esperar a que exista el director.

20. **4.2, supersampling adaptativo.** Cada cambio de `render_scale` llama a `projectm_set_window_size` y vuelve a crear las texturas del preset, lo que produce un salto visible. Hace falta histéresis fuerte, no "2 s".
    - Además, el blit a tamaño de pantalla más `glReadPixels` a resolución completa multiplica la lectura (unos 33 MB por cuadro a 4K). Hoy `max_resolution` y el estirado `HALFTONE` existen justamente para evitarlo (`motor.cpp:311-313,607`).
    - Riesgo medio, no "bajo-medio".

### D. Confirmado correcto (con evidencia)

- **D4:** `m_beatSensitivity` solo se guarda y se lee de vuelta (`ProjectM.cpp:297-305`; el wrapper en `ProjectMCWrapper.cpp:177,183`).
- **D5:** `ctx.fps = m_targetFps` (`ProjectM.cpp:449`).
- **D7:** las tres bandas usan solo `m_spectrumL` (`PCM.cpp:64-66`). Promediar magnitudes (1.4) es correcto: no se anulan señales en contrafase.
- **D8:** `detach()` sin fijar la DLL (`motor.cpp:521`).
- **D9:** la clave `preset_duration_modifier` está en `aimp_projectK.cfg:37`, pero `ajustes.cpp:52-66` no la lee. Detalle: según el propio cfg, su significado es "sigma" de la gaussiana (`TimeKeeper.cpp:114`). Pasarla tal cual con `projectm_set_easter_egg` respeta lo documentado. Usar 0,3×duración la reinterpreta.
- **Bloqueo de preset:** `preset_locked` apaga el temporizador y el corte duro (`ProjectM.cpp:112,240,289`) y no impide las cargas manuales.
- **Duración del corte suave:** cambiarla solo antes de `play_next` es correcto. `ChangeSoftCutDuration` afecta a una mezcla en curso (`ProjectM.cpp:312-316`, `TimeKeeper.cpp:57-60`).
- **Bandas actuales:** con bins de unos 43 Hz, bass cubre aproximadamente 0–3,7 kHz (`Loudness.cpp:31-32`). La ecualización da a 43–130 Hz un peso de unos 4e-5 a 1e-4 (`MilkdropFFT.cpp:89-91`). Lo que el plan dice en 3.3 es correcto.
- **Eventos AIMP:** `STREAM_START`, `PLAYER_STATE`, y `PROPERTY_VALUE` con `PLAYER_POSITION` solo en saltos manuales (`apiMessages.h:478-495,353-354,525-527`). `Hook`/`Unhook` están en `apiMessages.h:601-617`. La etiqueta BPM está en `apiFileManager.h:56`.
- **Deduplicar por nombre** es coherente con la lista negra, que ya trabaja con el nombre en minúsculas (`src/ajustes.h:36`).

## Veredicto

**Aprobado con cambios.** La fase 0 y la fase 1 (1.1, 1.3, 1.4, 1.5, 1.6 y 1.7) están bien orientadas y tienen poco riesgo. En la fase 1, 1.2 debe simplificarse según el punto 12. La fase 2 también está bien, si incorpora 9, 10, 11 y 16.

**Antes de implementar:**
- Corregir 2.3: desbloquear tras la pausa provoca un cambio inmediato.
- Escribir la regla "nunca `play_next` con `c_->mtx` tomado".
- Medir el tiempo de carga de los presets.
- Quitar o poner a 0 el limitador de fps en lugar de reescribirlo.
- Corregir las afirmaciones falsas: D2, la API `pcm_get`, los PBO y "propiedad 11".

**Fase 3:** reducirla a la versión mínima del punto 19 y condicionarla a la cobertura medida en la fase 0.

**Lo que podría empeorar la sincronía:** los PBO, las cargas síncronas en el golpe, y un desfase que no se aplique por igual a projectM y a Ritmo.

Archivos citados:
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\motor.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\plugin.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\ajustes.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\src\ajustes.h`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\aimp_projectK.cfg`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\test\simulador.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\PCM.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\PCM.hpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\MilkdropFFT.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\Loudness.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\Audio\WaveformAligner.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\ProjectM.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\libprojectM\TimeKeeper.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\projectm\src\playlist\Playlist.cpp`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\aimp_sdk\Sources\Cpp\apiMessages.h`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\aimp_sdk\Sources\Cpp\apiPlayer.h`
- `Z:\PROYECTOS-IA\ProgramasHechosPorMi\VisualizadorAIMP\deps\aimp_sdk\Sources\Cpp\apiVisuals.h`