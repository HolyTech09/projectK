"""Arma una hoja de contactos PNG con las miniaturas BMP del probador.
Uso: python hoja_contactos.py <carpeta_miniaturas> <salida.png> [resultados.jsonl] [columnas]"""
import json, os, sys
from PIL import Image, ImageDraw

carpeta, salida = sys.argv[1], sys.argv[2]
datos = {}
if len(sys.argv) > 3 and os.path.exists(sys.argv[3]):
    for linea in open(sys.argv[3], encoding="utf-8"):
        d = json.loads(linea)
        datos[d["preset"][:-5]] = d
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 5
archivos = sorted(f for f in os.listdir(carpeta) if f.lower().endswith(".bmp"))
if not archivos:
    sys.exit("sin miniaturas")
w, h = Image.open(os.path.join(carpeta, archivos[0])).size
rotulo = 30
filas = (len(archivos) + cols - 1) // cols
hoja = Image.new("RGB", (cols * w, filas * (h + rotulo)), (20, 20, 20))
dib = ImageDraw.Draw(hoja)
for i, f in enumerate(archivos):
    x, y = (i % cols) * w, (i // cols) * (h + rotulo)
    hoja.paste(Image.open(os.path.join(carpeta, f)).convert("RGB"), (x, y))
    nombre = f[:-4]
    d = datos.get(nombre)
    extra = f" r{d['ritmo']['reaccion']:.2f} m{d['ritmo']['movimiento']:.3f}" if d else ""
    dib.text((x + 3, y + h + 2), nombre[:48], fill=(230, 230, 230))
    dib.text((x + 3, y + h + 15), extra, fill=(150, 200, 255))
hoja.save(salida)
print(salida)
