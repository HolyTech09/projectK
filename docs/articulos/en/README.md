# projectK technical documentation

*Translated from the Spanish original: [README.md](../README.md).*

A series of scientific-style articles. Each one includes its experiments: the scripts and results
are in `investigacion/eN_*`, and the figures in `figuras/`. All numbers come from
real runs of the plugin (with the AIMP simulator) or from the preset test bench.

| # | Article | Question |
|---|---|---|
| 1 | [Fault-tolerant architecture](01_fault_tolerant_architecture.md) | How does a plugin loaded inside AIMP guarantee that it never crashes or hangs it? |
| 2 | [Audio-visual sync](02_audio_visual_sync.md) | How long does the image take to react to a beat? Includes the fps limiter and the Jensen bias when measuring fps. |
| 3 | [Changes to projectM](03_changes_to_projectm.md) | What was wrong in libprojectM 4.1.8, what does the patch change, and how noticeable is it? |
| 4 | [Preset test bench](04_preset_test_bench.md) | How can a preset be rated automatically? Includes the characterization of the 1910 classic presets. |
| 5 | [Genre presets](05_genre_presets.md) | Can an abstract visualization "sound" like a genre? Compares the figurative v1 with the abstract v2. |
| 6 | [Related work and lessons](06_related_work_and_lessons.md) | How projectK compares with MilkDrop, projectM, AVS and Butterchurn, what was learned, and what comes next. |

Background: [sync plan](../../PLAN_SINCRONIA.md) and [its review](../../PLAN_SINCRONIA_REVISION.md).
