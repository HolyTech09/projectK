"""E3c (2) - Relaciona 'identico / difiere' (determinismo_por_preset.csv) con las fuentes de azar que
el preset puede activar, leyendo el texto del .milk:
  - hue_shader en el shader de composicion  -> colores con hueRandomOffsets (std::random_device)
  - sin shader de composicion (comp_1=...)  -> camino VideoEcho/gamma de MilkDrop 1
  - sampler_noise_* en shaders               -> texturas de ruido sembradas con system_clock::now()
  - rand_frame / rand_preset en shaders      -> rand() de C, sembrado con srand(time(nullptr))
  - rand( en ecuaciones                      -> MT de projectm-eval con semilla fija y estado global

Uso: python investigacion/e3_projectm/e3_determinismo_causas.py <carpeta_temporal_de_e3_determinismo>
Escribe investigacion/e3_projectm/determinismo_causas.json
"""
import csv, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))


def rasgos(texto):
    t = texto.lower()
    eqs = "\n".join(l for l in t.splitlines() if not re.match(r"^(warp|comp)_\d+=", l))
    return {
        "hue_shader": "hue_shader" in t,
        "textura_ruido": "sampler_noise" in t,  # MilkdropNoise.cpp: semilla = system_clock::now()      # colores de FinalComposite con hueRandomOffsets (random_device)
        "sin_comp_shader": not re.search(r"^comp_\d+=", t, re.M),
        "rand_frame_o_preset": ("rand_frame" in t) or ("rand_preset" in t),
        "rand_en_ecuaciones": bool(re.search(r"\brand\s*\(", eqs)),
    }


def main():
    tmp = sys.argv[1]
    filas = list(csv.DictReader(open(os.path.join(AQUI, "determinismo_por_preset.csv"), encoding="utf-8")))
    out = {}
    for par in ("A_vs_B", "A_vs_C"):
        tabla = {}
        for f in filas:
            if f["comparacion"] != par or f["estado"] != "ok":
                continue
            ruta = os.path.join(tmp, "set", f["preset"])
            try:
                r = rasgos(open(ruta, encoding="utf-8", errors="replace").read())
            except OSError:
                continue
            clave = "+".join(k for k, v in r.items() if v) or "ninguna"
            c = tabla.setdefault(clave, {"n": 0, "difieren": 0})
            c["n"] += 1
            c["difieren"] += 1 - int(f["identico"])
        out[par] = dict(sorted(tabla.items(), key=lambda kv: -kv[1]["n"]))
    with open(os.path.join(AQUI, "determinismo_causas.json"), "w", encoding="utf-8") as fo:
        json.dump(out, fo, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
