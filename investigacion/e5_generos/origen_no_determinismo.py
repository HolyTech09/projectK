"""Revisión del artículo 05: ¿qué tienen en común los presets de v2 que varían entre corridas?
Cruza determinismo.json (presets_que_varian) con el uso, en el .milk, de rand() en ecuaciones y de
texturas de ruido de projectM (sampler_noise_*) en shaders.

Uso (desde la raíz): python investigacion/e5_generos/origen_no_determinismo.py
Escribe origen_no_determinismo.json.
"""
import glob
import json
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
varian = set(json.load(open(os.path.join(AQUI, "determinismo.json"), encoding="utf-8"))["presets_que_varian"])
milks = {os.path.basename(p): open(p, encoding="latin-1").read()
         for p in glob.glob(os.path.join(RAIZ, "presets_projectK", "**", "*.milk"), recursive=True)}
out = {"presets": len(milks), "varian": len(varian)}
for nombre, patron in (("rand_en_ecuaciones", r"rand\("), ("texturas_de_ruido", r"sampler_noise|noise_(lq|mq|hq)")):
    usan = {n for n, t in milks.items() if re.search(patron, t)}
    out[nombre] = {"usan": len(usan), "usan_y_varian": len(usan & varian),
                   "varian_sin_usar": sorted(varian - usan)}
json.dump(out, open(os.path.join(AQUI, "origen_no_determinismo.json"), "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
