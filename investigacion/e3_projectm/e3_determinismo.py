"""E3c - Determinismo del reloj inyectable (projectm_projectk_reloj).

Corre build/probador.exe tres veces sobre el mismo conjunto de presets:
  A y B: mismo orden (alfabetico); C: orden inverso.
y compara las metricas por preset (todas salvo 'ms', que es tiempo de pared).

Uso (desde la raiz del repo):
  python investigacion/e3_projectm/e3_determinismo.py <carpeta_salida_temporal> [--paso 10] [--prefijo 140]
         [--exe ruta/probador.exe]

  --paso N     toma 1 de cada N presets clasicos (orden alfabetico); los 96 propios van todos.
  --prefijo K  B y C usan solo los primeros K presets de la lista de A (B en el mismo orden, C al reves).
               Como el estado global del proceso solo depende de lo ya dibujado, B es comparable con A.
  --exe        copia del probador (por defecto build/probador.exe); util si otros procesos matan
               "probador.exe" por nombre.
Variables: PROJECTK_TEXTURAS y PROJECTK_PRESETS_CLASICOS (por defecto, las rutas del plugin
projectM de AIMP en Program Files).
Escribe en investigacion/e3_projectm/: determinismo_resumen.json y determinismo_por_preset.csv
"""
import json, os, subprocess, sys, time, csv, glob

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.environ.get("PROJECTK_TEXTURAS", r"C:\Program Files\AIMP\Plugins\aimp_projectM\textures")
CLAS = os.environ.get("PROJECTK_PRESETS_CLASICOS", r"C:\Program Files\AIMP\Plugins\aimp_projectM\presets")
EXE = os.path.join(RAIZ, "build", "probador.exe")
METRICAS = ["brillo", "con_imagen", "quemado", "colorido", "movimiento", "reaccion"]


def lista_presets(paso):
    propios = sorted(glob.glob(os.path.join(RAIZ, "presets_projectK", "**", "*.milk"), recursive=True))
    clasicos = sorted(glob.glob(os.path.join(CLAS, "**", "*.milk"), recursive=True))
    return propios + clasicos[::paso], len(propios), len(clasicos[::paso])


def copiar(tmp, presets):
    """Copia los presets a tmp/set/ (rutas cortas: la linea de comandos de Windows admite 32 767 caracteres)."""
    import shutil
    d = os.path.join(tmp, "set")
    os.makedirs(d, exist_ok=True)
    rel = []
    for p in presets:
        n = os.path.basename(p)
        shutil.copyfile(p, os.path.join(d, n))
        rel.append("set\\" + n)
    return rel


def correr(tmp, salida, presets):
    ruta = os.path.join(tmp, salida)
    if os.path.exists(ruta) and sum(1 for _ in open(ruta, encoding="utf-8")) == len(presets):
        return float("nan")   # corrida completa de una ejecucion anterior: se reutiliza
    t = time.time()
    # Se pasan los archivos uno por uno: el probador los procesa en el orden de la linea de comandos.
    subprocess.run([EXE, salida, TEX] + presets,
                   check=True, stdout=subprocess.DEVNULL, cwd=tmp)
    return time.time() - t


def leer(ruta):
    d = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            r = json.loads(linea)
            d[r["preset"]] = r
    return d


def comparar(a, b):
    """Devuelve (identico_en_todo, max_dif_abs) entre dos registros del probador."""
    if a["estado"] != b["estado"]:
        return False, float("inf")
    m = 0.0
    for fase in ("ritmo", "calma"):
        for k in METRICAS:
            m = max(m, abs(a[fase][k] - b[fase][k]))
    return m == 0.0, m


def main():
    tmp = sys.argv[1]
    paso = int(sys.argv[sys.argv.index("--paso") + 1]) if "--paso" in sys.argv else 10
    global EXE
    if "--exe" in sys.argv:
        EXE = sys.argv[sys.argv.index("--exe") + 1]
    os.makedirs(tmp, exist_ok=True)
    presets, n_prop, n_clas = lista_presets(paso)
    rel = copiar(tmp, presets)
    k = int(sys.argv[sys.argv.index("--prefijo") + 1]) if "--prefijo" in sys.argv else len(rel)
    tiempos = {}
    tiempos["A"] = correr(tmp, "A.jsonl", rel)
    tiempos["B"] = correr(tmp, "B.jsonl", rel[:k])
    tiempos["C"] = correr(tmp, "C.jsonl", rel[:k][::-1])
    A, B, C = (leer(os.path.join(tmp, x + ".jsonl")) for x in "ABC")
    propios = {os.path.basename(p) for p in presets[:n_prop]}
    filas, res = [], {}
    for par, (X, Y) in {"A_vs_B": (A, B), "A_vs_C": (A, C)}.items():
        por_grupo = {}
        for nombre in A:
            if nombre not in Y:
                continue
            ok_x = X[nombre]["estado"] == "ok"
            ident, dif = comparar(X[nombre], Y[nombre])
            g = "propios" if nombre in propios else "clasicos"
            s = por_grupo.setdefault(g, {"n": 0, "ok": 0, "identicos": 0, "difieren": 0, "max_dif": 0.0,
                                         "difs": []})
            s["n"] += 1
            if ok_x:
                s["ok"] += 1
                if ident:
                    s["identicos"] += 1
                else:
                    s["difieren"] += 1
                    s["difs"].append(dif)
                    s["max_dif"] = max(s["max_dif"], dif)
            filas.append([par, g, nombre, X[nombre]["estado"], int(ident), f"{dif:.4f}"])
        for g, s in por_grupo.items():
            difs = sorted(s.pop("difs"))
            s["mediana_dif_si_difiere"] = difs[len(difs) // 2] if difs else 0.0
        res[par] = por_grupo
    res["tiempos_s"] = {k: round(v, 1) for k, v in tiempos.items()}
    res["presets"] = {"propios": n_prop, "clasicos": n_clas, "paso_clasicos": paso, "prefijo_B_C": k}
    with open(os.path.join(AQUI, "determinismo_resumen.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    with open(os.path.join(AQUI, "determinismo_por_preset.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["comparacion", "grupo", "preset", "estado", "identico", "max_dif_abs"])
        w.writerows(filas)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
