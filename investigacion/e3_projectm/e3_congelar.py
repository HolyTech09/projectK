"""E3f - Prueba funcional del FBO por hilo: congelar el render y comprobar que el hilo nuevo dibuja.

Simulador con la DLL real, 4 presets propios (Ambient), PROJECTK_PRUEBA_CONGELAR=120 (el render se
cuelga para siempre en el cuadro 120). El motor abandona ese hilo a los 10 s y arranca otro con un
contexto GL y un FBO nuevos. Se mira si las capturas posteriores tienen imagen y movimiento.

Uso: python investigacion/e3_projectm/e3_congelar.py <carpeta_temporal> [--reps 3]
Escribe investigacion/e3_projectm/congelar_resultados.json
"""
import glob, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulador_comun as sc  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    tmp = sys.argv[1]
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 3
    os.environ["PROJECTK_PRUEBA_CONGELAR"] = "120"
    dll = sc.preparar_plugin(tmp)
    for p in sorted(glob.glob(os.path.join(sc.RAIZ, "presets_projectK", "Ambient", "*.milk")))[1:4]:
        shutil.copy(p, os.path.join(tmp, "plugin", "presets"))
    res = []
    for i in range(reps):
        _, out = sc.correr(tmp, dll, f"congelar{i}", {}, ["--segundos", "20"])
        bit = open(os.path.join(tmp, f"congelar{i}", "perfil", "aimp_projectK", "bitacora.txt"),
                   encoding="utf-8", errors="replace").read()
        rondas = re.findall(r"Ronda (\d): pixeles con imagen ([\d.]+)% / ([\d.]+)% \| cambio entre capturas ([\d.]+)", out)
        res.append({"rep": i + 1, "congelados_detectados": bit.count("CONGELADO"),
                    "hilos_iniciados": bit.count("Hilo de render iniciado"),
                    "rondas": [{"ronda": int(r), "imagen_a_pct": float(a), "imagen_b_pct": float(b), "cambio": float(c)}
                               for r, a, b, c in rondas],
                    "resultado": "OK" if "RESULTADO: OK" in out else "revisar"})
        print(res[-1])
    with open(os.path.join(AQUI, "congelar_resultados.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
