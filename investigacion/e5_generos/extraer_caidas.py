"""Experimento E5.2: extrae de herramientas/presets/gen_*.py las constantes de caída por cuadro de las
envolventes de graves/medios/agudos (valores por defecto de la función común de cada género) y las
convierte a vida media a 60 fps:  t_1/2 = ln(0.5) / ln(k) / 60  (segundos).

Uso (desde la raíz):  python investigacion/e5_generos/extraer_caidas.py
Escribe investigacion/e5_generos/caidas.csv.

Notas:
- Electrónica e Hip-Hop derivan la caída de medios/agudos de un único parámetro `caida`
  (medios = caida+0.06 / caida-0.04, agudos = caida-0.10 / caida); se reproducen esas fórmulas
  leyendo el código.
- Salsa, Cumbia, Rock y Metal normalizan la caída por fps (pow(k, 60/fps)); los demás la aplican
  por cuadro, así que su vida media en segundos solo vale a 60 fps.
- Los tempos típicos son los que declaran los propios docstrings o la investigación del plan; donde
  el script no declara tempo se deja vacío (no se inventa).
"""
import ast
import csv
import math
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
GEN = os.path.join(RAIZ, "herramientas", "presets")

FUNCIONES = ("ritmo", "envolventes", "sincronia")


def defaults(ruta):
    arbol = ast.parse(open(ruta, encoding="utf-8").read())
    for nodo in arbol.body:
        if isinstance(nodo, ast.FunctionDef) and nodo.name in FUNCIONES:
            nombres = [a.arg for a in nodo.args.args]
            vals = [ast.literal_eval(d) for d in nodo.args.defaults]
            return nodo.name, dict(zip(nombres[len(nombres) - len(vals):], vals))
    return None, {}


def llamadas(ruta, fn):
    """(Revisión) Valores efectivos de la caída de graves en cada llamada a la función común.
    Los presets de Ambient y Clásica pasan argumentos posicionales que sobrescriben los defaults,
    así que la tabla de defaults no basta. Devuelve (n_llamadas, n_que_cambian_alguna_caida,
    lista de k de graves efectivos)."""
    arbol = ast.parse(open(ruta, encoding="utf-8").read())
    defn = next(n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == fn)
    nombres = [a.arg for a in defn.args.args]
    vals = [ast.literal_eval(d) for d in defn.args.defaults]
    base = dict(zip(nombres[len(nombres) - len(vals):], vals))
    caidas = [n for n in nombres if n.startswith(("k", "c_", "caida"))]
    n, cambian, kbs = 0, 0, []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", None) == fn:
            ef = dict(base)
            for nom, a in zip(nombres, nodo.args):
                ef[nom] = ast.literal_eval(a)
            for kw in nodo.keywords:
                ef[kw.arg] = ast.literal_eval(kw.value)
            n += 1
            cambian += any(ef[c] != base[c] for c in caidas)
            kbs.append(ef[caidas[0]])
    return n, cambian, kbs


def normaliza_fps(texto):
    return bool(re.search(r"pow\(\{k[bmt]\}, dt\)|pow\(\{c_\w+\}, kf\)", texto))


def tempo_declarado(texto):
    m = re.search(r"(\d{2,3})\s*-\s*(\d{2,3})\s*BPM", texto)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def t_media(k):
    return math.log(0.5) / math.log(k) / 60.0


def main():
    filas = []
    for f in sorted(os.listdir(GEN)):
        if not (f.startswith("gen_") and f.endswith(".py")):
            continue
        ruta = os.path.join(GEN, f)
        texto = open(ruta, encoding="utf-8").read()
        fn, d = defaults(ruta)
        if "caida" in d and "caida_g" not in d:     # electronica / hiphop
            kb = d["caida"]
            if "electronica" in f:
                km, kt = round(kb + 0.06, 2), round(kb - 0.10, 2)
            else:
                km, kt = round(kb - 0.04, 2), None
                m = re.search(r"q3 = min\(1\.6, max\(q3\*\{caida ?([+-]) ?([\d.]+)", texto)
                if m:
                    kt = round(kb + (float(m.group(2)) if m.group(1) == "+" else -float(m.group(2))), 2)
                else:
                    m = re.search(r"q3 = min\(1\.6, max\(q3\*([\d.]+)", texto)
                    kt = float(m.group(1)) if m else None
        else:
            claves = list(d.keys())
            kb, km, kt = (d[c] for c in claves[:3])
            if "caida_g" in d:   # jazz / pop: (graves, agudos, medios)
                kb, kt, km = d["caida_g"], d["caida_a"], d["caida_m"]
        bpm_lo, bpm_hi = tempo_declarado(texto)
        n_ll, n_camb, kbs = llamadas(ruta, fn)
        filas.append(dict(genero=f[4:-3], funcion=fn, k_graves=kb, k_medios=km, k_agudos=kt,
                          t12_graves_s=round(t_media(kb), 3), t12_medios_s=round(t_media(km), 3),
                          t12_agudos_s=round(t_media(kt), 3) if kt else "",
                          normaliza_fps=int(normaliza_fps(texto)), bpm_declarado_min=bpm_lo or "",
                          bpm_declarado_max=bpm_hi or "", llamadas=n_ll, llamadas_que_cambian_caida=n_camb,
                          k_graves_efectivo_min=min(kbs) if kbs else "", k_graves_efectivo_max=max(kbs) if kbs else ""))
    with open(os.path.join(AQUI, "caidas.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    for r in filas:
        print(r)


if __name__ == "__main__":
    main()
