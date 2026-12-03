"""Artículo 04 - falso positivo de `reaccion`: un preset SORDO (no lee audio) que pulsa a 124 BPM.
Se barre la fase del pulso respecto al bombo (8 fases) y el tempo (120/124/128 BPM).
Uso (desde la raíz): python investigacion/e4_probador/pulso_sordo_fase.py <carpeta_temporal>
Escribe investigacion/e4_probador/pulso_sordo_fase.csv"""
import csv, json, math, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(os.path.dirname(AQUI))
BASE = os.path.join(RAIZ, "presets_projectK", "Ambient", "projectK - Ambient - Deriva de Plasma.milk")
AIMP = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM")
ORIG = "comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;"
tmp = os.path.abspath(sys.argv[1]); os.makedirs(tmp, exist_ok=True)
txt = open(BASE, encoding="latin-1").read(); assert ORIG in txt
for bpm in (120, 124, 128):
    w = 2 * math.pi * bpm / 60
    for k in range(8):
        fase = 2 * math.pi * k / 8
        s = txt.replace(ORIG, f"comp_3=`    ret = float3(uv.x, 0.3, 0.5)*(0.6 + 0.4*cos(time*{w:.5f} - {fase:.5f}));")
        open(os.path.join(tmp, f"sordo_{bpm}_{k}.milk"), "w", encoding="latin-1", newline="\n").write(s)
j = os.path.join(tmp, "r.jsonl")
subprocess.run([os.path.join(RAIZ, "build", "probador.exe"), j, os.path.join(AIMP, "textures"), tmp], stdout=subprocess.DEVNULL)
with open(os.path.join(AQUI, "pulso_sordo_fase.csv"), "w", newline="", encoding="utf-8") as f:
    wr = csv.writer(f); wr.writerow(["bpm_pulso", "fase_octavos", "fase_ms_tras_golpe", "reaccion", "calma_reaccion"])
    for l in open(j, encoding="utf-8"):
        d = json.loads(l); _, bpm, k = d["preset"][:-5].split("_"); bpm, k = int(bpm), int(k)
        wr.writerow([bpm, k, round(1000 * (60 / bpm) * k / 8, 1), d["ritmo"]["reaccion"], d["calma"]["reaccion"]])
print(open(os.path.join(AQUI, "pulso_sordo_fase.csv"), encoding="utf-8").read())
