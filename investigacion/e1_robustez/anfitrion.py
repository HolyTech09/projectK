"""Anfitrion instrumentado: imita a AIMP cargando aimp_projectK.dll con ctypes y mide cada Draw.

A diferencia de build/simulador.exe (que solo reporta OK/SOSPECHOSO), este anfitrion registra la
duracion de CADA llamada a Draw (perf_counter_ns) y un CRC32 del lienzo despues de cada una, para
saber si AIMP recibio un cuadro nuevo o el mismo de antes. No modifica ni recompila el plugin.

Uso (desde la raiz del repo):
  python investigacion/e1_robustez/anfitrion.py --plugin <carpeta_con_dll> --perfil <carpeta> \
      --csv <salida.csv> [--segundos 40] [--fps 60] [--finalizar-en-atasco S]

Las fallas se inyectan con las variables de entorno del propio plugin (las lee el DLL):
  PROJECTK_PRUEBA_CRASH=N     acceso invalido (EXCEPTION_ACCESS_VIOLATION) en el cuadro de render N
  PROJECTK_PRUEBA_CONGELAR=N  Sleep(INFINITE) en el hilo de render en el cuadro N
"""
import argparse
import ctypes as C
import ctypes.wintypes as W
import json
import math
import os
import sys
import time
import zlib

ANCHO, ALTO = 640, 360
E_NOTIMPL = 0x80004001 - (1 << 32)

FN = C.WINFUNCTYPE  # en x64 es la unica convencion; se deja explicito


def vcall(obj, indice, restype, argtypes, *args):
    vtbl = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p)))[0]
    f = FN(restype, C.c_void_p, *argtypes)(vtbl[indice])
    return f(obj, *args)


# ---------------------------------------------------------------- objetos COM minimos
class ObjetoCOM:
    """Objeto con vtable hecha de callbacks de ctypes; el primer campo apunta a la vtable."""
    vivos = {}

    def __init__(self, funciones):
        self._cbs = funciones  # mantener vivos los callbacks
        self._vtbl = (C.c_void_p * len(funciones))(*[C.cast(f, C.c_void_p) for f in funciones])
        self._obj = (C.c_void_p * 1)(C.addressof(self._vtbl))
        self.ptr = C.addressof(self._obj)
        ObjetoCOM.vivos[self.ptr] = self


def _stub():
    return FN(C.c_long, C.c_void_p)(lambda this: E_NOTIMPL)


class Cadena(ObjetoCOM):
    def __init__(self, texto=""):
        self.buf = C.create_unicode_buffer(texto)
        self.n = len(texto)
        fs = [
            FN(C.c_long, C.c_void_p, C.c_void_p, C.c_void_p)(lambda t, i, o: E_NOTIMPL),  # QI
            FN(C.c_ulong, C.c_void_p)(lambda t: 1),  # AddRef
            FN(C.c_ulong, C.c_void_p)(lambda t: 1),  # Release (Python libera)
            _stub(),  # GetChar
            FN(C.c_void_p, C.c_void_p)(lambda t: C.addressof(self.buf)),  # GetData
            FN(C.c_int, C.c_void_p)(lambda t: self.n),  # GetLength
            _stub(),  # GetHashCode
            _stub(),  # SetChar
            FN(C.c_long, C.c_void_p, C.c_void_p, C.c_int)(self._set),  # SetData
        ] + [_stub() for _ in range(14)]  # Add..SubString
        super().__init__(fs)

    def _set(self, this, chars, n):
        self.buf = C.create_unicode_buffer(C.wstring_at(chars, n))
        self.n = n
        return 0


class Nucleo(ObjetoCOM):
    def __init__(self, perfil):
        self.perfil = perfil
        self.extension = None
        fs = [
            FN(C.c_long, C.c_void_p, C.c_void_p, C.c_void_p)(lambda t, i, o: E_NOTIMPL),
            FN(C.c_ulong, C.c_void_p)(lambda t: 1),
            FN(C.c_ulong, C.c_void_p)(lambda t: 1),
            FN(C.c_long, C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p))(self._crear),  # CreateObject
            FN(C.c_long, C.c_void_p, C.c_int, C.POINTER(C.c_void_p))(self._ruta),  # GetPath
            FN(C.c_long, C.c_void_p, C.c_void_p, C.c_void_p)(self._registrar),  # RegisterExtension
            _stub(), _stub(),
        ]
        super().__init__(fs)

    def _crear(self, this, iid, out):
        out[0] = Cadena().ptr  # solo se pide IAIMPString (GetName)
        return 0

    def _ruta(self, this, pid, out):
        out[0] = Cadena(self.perfil).ptr
        return 0

    def _registrar(self, this, iid, ext):
        self.extension = ext
        vcall(ext, 1, C.c_ulong, [])  # AddRef
        return 0


class DatosVisuales(C.Structure):
    _fields_ = [("Peaks", C.c_float * 2), ("Spectrum", (C.c_float * 256) * 3), ("WaveForm", (C.c_float * 512) * 2)]


class BITMAPINFOHEADER(C.Structure):
    _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG), ("biClrUsed", W.DWORD),
                ("biClrImportant", W.DWORD)]


def lienzo():
    gdi = C.windll.gdi32
    gdi.CreateCompatibleDC.restype = C.c_void_p
    gdi.CreateDIBSection.restype = C.c_void_p
    gdi.CreateDIBSection.argtypes = [C.c_void_p, C.c_void_p, C.c_uint, C.POINTER(C.c_void_p), C.c_void_p, C.c_uint]
    gdi.SelectObject.argtypes = [C.c_void_p, C.c_void_p]
    dc = gdi.CreateCompatibleDC(None)
    bi = BITMAPINFOHEADER(C.sizeof(BITMAPINFOHEADER), ANCHO, -ALTO, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = C.c_void_p()
    bmp = gdi.CreateDIBSection(dc, C.byref(bi), 0, C.byref(bits), None, 0)
    gdi.SelectObject(dc, bmp)
    return dc, bits.value


def senal(t, n=512, sr=44100.0, bpm=120.0):
    # bombo + hi-hat como test/simulador.cpp (sin el ruido determinista exacto)
    out = []
    beat = 60.0 / bpm
    for i in range(n):
        tt = t + i / sr
        tb = math.fmod(tt, beat)
        te = math.fmod(tt, beat / 2)
        v = 0.9 * math.sin(2 * math.pi * (50 + 80 * math.exp(-tb / 0.02)) * tb) * math.exp(-tb / 0.12)
        v += 0.15 * (((i * 2654435761) & 0xFFFF) / 32767.5 - 1.0) * math.exp(-te / 0.03)
        out.append(v)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plugin", required=True, help="carpeta que contiene aimp_projectK.dll")
    ap.add_argument("--perfil", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--segundos", type=float, default=40)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--finalizar-en-atasco", type=float, default=0,
                    help="si la imagen no cambia durante S s (tras el arranque), llamar Finalize ya")
    a = ap.parse_args()

    os.makedirs(os.path.join(a.perfil, "aimp_projectK"), exist_ok=True)
    dll = C.WinDLL(os.path.join(a.plugin, "aimp_projectK.dll"))
    plugin = C.c_void_p()
    dll.AIMPPluginGetHeader(C.byref(plugin))
    nucleo = Nucleo(a.perfil.rstrip("\\") + "\\")
    hr = vcall(plugin, 5, C.c_long, [C.c_void_p], nucleo.ptr)  # Initialize(core)
    vis = nucleo.extension
    assert hr == 0 and vis, "no se registro la visualizacion"
    vcall(vis, 6, C.c_long, [C.c_int, C.c_int], ANCHO, ALTO)  # Initialize(w,h)

    dc, bits = lienzo()
    flush = C.windll.gdi32.GdiFlush
    datos = DatosVisuales()
    tam = ANCHO * ALTO * 4
    filas = []
    previo = None
    t0 = time.perf_counter_ns()
    total = int(a.segundos * a.fps)
    ultimo_cambio = 0.0
    hubo_imagen = False
    finalizado_en = None
    for f in range(total):
        objetivo = t0 + int(f * 1e9 / a.fps)
        ahora = time.perf_counter_ns()
        if objetivo > ahora:
            time.sleep((objetivo - ahora) / 1e9)
        ti = time.perf_counter_ns()
        onda = senal((ti - t0) / 1e9)
        for i, v in enumerate(onda):
            datos.WaveForm[0][i] = v
            datos.WaveForm[1][i] = v * 0.9
        a1 = time.perf_counter_ns()
        vcall(vis, 9, None, [C.c_void_p, C.c_void_p], dc, C.addressof(datos))  # Draw
        a2 = time.perf_counter_ns()
        flush()
        crudo = C.string_at(bits, tam)
        crc = zlib.crc32(crudo)
        negro = crudo.count(b"\x00") > tam * 0.97  # casi todo negro
        t_ms = (a1 - t0) / 1e6
        cambio = previo is not None and crc != previo
        if cambio and not negro:
            hubo_imagen = True
            ultimo_cambio = t_ms
        filas.append((f, round(t_ms, 3), round((a2 - a1) / 1e6, 4), crc, int(negro)))
        previo = crc
        if a.finalizar_en_atasco and hubo_imagen and t_ms - ultimo_cambio > a.finalizar_en_atasco * 1000:
            finalizado_en = t_ms
            break

    tf0 = time.perf_counter_ns()
    vcall(vis, 7, None, [])  # Finalize de la visualizacion
    tf1 = time.perf_counter_ns()
    vcall(plugin, 6, C.c_long, [])  # Finalize del plugin
    with open(a.csv, "w", encoding="utf-8") as fh:
        fh.write("draw,t_ms,draw_ms,crc,negro\n")
        for r in filas:
            fh.write(",".join(str(x) for x in r) + "\n")
    print(json.dumps({"draws": len(filas), "finalize_ms": round((tf1 - tf0) / 1e6, 2),
                      "finalizado_por_atasco_en_ms": finalizado_en}))
    sys.stdout.flush()
    os._exit(0)  # no esperar a hilos abandonados del plugin


if __name__ == "__main__":
    main()
