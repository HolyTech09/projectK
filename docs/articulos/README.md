# Documentación técnica de projectK

**Español** | [English](en/README.md)

Serie de artículos de estilo científico. Cada uno incluye sus experimentos: los scripts y resultados
están en `investigacion/eN_*`, y las figuras en `figuras/`. Todos los números vienen de
corridas reales del plugin (con el simulador de AIMP) o del banco de pruebas de presets.

| # | Artículo | Pregunta |
|---|---|---|
| 1 | [Arquitectura tolerante a fallas](01_arquitectura_tolerante_a_fallas.md) | ¿Cómo garantiza un plugin que se carga dentro de AIMP que nunca lo tumba ni lo cuelga? |
| 2 | [Sincronía audio-imagen](02_sincronia_audio_imagen.md) | ¿Cuánto tarda la imagen en reaccionar a un golpe? Incluye el limitador de fps y el sesgo de Jensen al medir fps. |
| 3 | [Cambios a projectM](03_cambios_a_projectm.md) | ¿Qué estaba mal en libprojectM 4.1.8, qué cambia el parche y cuánto se nota? |
| 4 | [Banco de pruebas de presets](04_banco_de_pruebas_de_presets.md) | ¿Cómo calificar automáticamente un preset? Incluye la caracterización de los 1910 presets clásicos. |
| 5 | [Presets por género](05_presets_por_genero.md) | ¿Puede una visualización abstracta "sonar" a un género? Compara la v1 figurativa con la v2 abstracta. |
| 6 | [Trabajo relacionado y lecciones](06_trabajo_relacionado_y_lecciones.md) | Cómo se ubica projectK frente a MilkDrop, projectM, AVS y Butterchurn, qué se aprendió y qué sigue. |

Antecedentes: [plan de sincronía](../PLAN_SINCRONIA.md) y [su revisión](../PLAN_SINCRONIA_REVISION.md).
