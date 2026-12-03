"""Biblioteca para escribir presets MilkDrop (.milk, formato 201) desde Python.

Uso:
    from milk import Preset, Ola, Figura
    p = Preset(nombre="projectK - Salsa - Clave de fuego")
    p.base.update(decay=0.96, zoom=1.01, wave_mode=6)
    p.init = "q1 = 0;"
    p.frame = '''
        golpe = above(bass, bass_att*1.15);
        zoom = 1 + 0.03*golpe;
    '''
    p.pixel = "rot = rot + 0.02*sin(rad*3 + time);"
    p.olas.append(Ola(samples=256, por_punto="x = sample; y = 0.5 + value1*0.4;"))
    p.figuras.append(Figura(lados=6, rad=0.12, por_cuadro="rad = 0.1 + bass*0.05;"))
    p.warp = '''shader_body { ret = tex2D(sampler_main, uv).xyz * 0.98; }'''   # HLSL opcional
    p.comp = None                                                            # HLSL opcional
    p.guardar("carpeta")

Las ecuaciones se escriben como texto normal (varias líneas, con ';'); se parten en
per_frame_1=..., per_frame_2=... al guardar. Los shaders (warp/comp) son HLSL de MilkDrop 2.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

# Valores base del preset (nombre corto -> clave .milk, valor por defecto).
_BASE = {
    "rating": ("fRating", 3.0),
    "gamma": ("fGammaAdj", 1.0),
    "decay": ("fDecay", 0.98),
    "echo_zoom": ("fVideoEchoZoom", 1.0),
    "echo_alpha": ("fVideoEchoAlpha", 0.0),
    "echo_orient": ("nVideoEchoOrientation", 0),
    "wave_mode": ("nWaveMode", 0),
    "additive_waves": ("bAdditiveWaves", 0),
    "wave_dots": ("bWaveDots", 0),
    "wave_thick": ("bWaveThick", 1),
    "mod_wave_alpha_by_volume": ("bModWaveAlphaByVolume", 0),
    "maximize_wave_color": ("bMaximizeWaveColor", 0),
    "tex_wrap": ("bTexWrap", 1),
    "darken_center": ("bDarkenCenter", 0),
    "red_blue_stereo": ("bRedBlueStereo", 0),
    "brighten": ("bBrighten", 0),
    "darken": ("bDarken", 0),
    "solarize": ("bSolarize", 0),
    "invert": ("bInvert", 0),
    "wave_alpha": ("fWaveAlpha", 0.8),
    "wave_scale": ("fWaveScale", 1.0),
    "wave_smoothing": ("fWaveSmoothing", 0.6),
    "wave_param": ("fWaveParam", 0.0),
    "mod_wave_alpha_start": ("fModWaveAlphaStart", 0.75),
    "mod_wave_alpha_end": ("fModWaveAlphaEnd", 0.95),
    "warp_anim_speed": ("fWarpAnimSpeed", 1.0),
    "warp_scale": ("fWarpScale", 1.0),
    "zoom_exponent": ("fZoomExponent", 1.0),
    "shader": ("fShader", 0.0),
    "zoom": ("zoom", 1.0),
    "rot": ("rot", 0.0),
    "cx": ("cx", 0.5),
    "cy": ("cy", 0.5),
    "dx": ("dx", 0.0),
    "dy": ("dy", 0.0),
    "warp": ("warp", 0.0),
    "sx": ("sx", 1.0),
    "sy": ("sy", 1.0),
    "wave_r": ("wave_r", 1.0),
    "wave_g": ("wave_g", 1.0),
    "wave_b": ("wave_b", 1.0),
    "wave_x": ("wave_x", 0.5),
    "wave_y": ("wave_y", 0.5),
    "ob_size": ("ob_size", 0.0),
    "ob_r": ("ob_r", 0.0),
    "ob_g": ("ob_g", 0.0),
    "ob_b": ("ob_b", 0.0),
    "ob_a": ("ob_a", 0.0),
    "ib_size": ("ib_size", 0.0),
    "ib_r": ("ib_r", 0.0),
    "ib_g": ("ib_g", 0.0),
    "ib_b": ("ib_b", 0.0),
    "ib_a": ("ib_a", 0.0),
    "mv_x": ("nMotionVectorsX", 12.0),
    "mv_y": ("nMotionVectorsY", 9.0),
    "mv_dx": ("mv_dx", 0.0),
    "mv_dy": ("mv_dy", 0.0),
    "mv_l": ("mv_l", 0.9),
    "mv_r": ("mv_r", 1.0),
    "mv_g": ("mv_g", 1.0),
    "mv_b": ("mv_b", 1.0),
    "mv_a": ("mv_a", 0.0),
    "b1n": ("b1n", 0.0),
    "b2n": ("b2n", 0.0),
    "b3n": ("b3n", 0.0),
    "b1x": ("b1x", 1.0),
    "b2x": ("b2x", 1.0),
    "b3x": ("b3x", 1.0),
    "b1ed": ("b1ed", 0.25),
}


def _num(v) -> str:
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    return f"{float(v):.6f}"


def _lineas(codigo: str | None) -> list[str]:
    """Parte código de ecuaciones en líneas no vacías (sin comentarios //)."""
    if not codigo:
        return []
    salida = []
    for linea in codigo.strip().splitlines():
        linea = re.sub(r"//.*$", "", linea).strip()
        if linea:
            salida.append(linea)
    return salida


@dataclass
class Ola:
    """Onda personalizada (wavecode_N). Variables por punto: sample, value1, value2, x, y, r, g, b, a."""
    samples: int = 512
    sep: int = 0
    espectro: bool = False
    puntos: bool = False
    grueso: bool = True
    aditiva: bool = True
    scaling: float = 1.0
    smoothing: float = 0.5
    r: float = 1.0
    g: float = 1.0
    b: float = 1.0
    a: float = 1.0
    init: str | None = None
    por_cuadro: str | None = None
    por_punto: str | None = None


@dataclass
class Figura:
    """Figura personalizada (shapecode_N). Variables por cuadro: x, y, rad, ang, r..a, r2..a2, border_*, sides, num_inst, instance."""
    lados: int = 4
    instancias: int = 1
    aditiva: bool = True
    borde_grueso: bool = False
    texturizada: bool = False
    x: float = 0.5
    y: float = 0.5
    rad: float = 0.1
    ang: float = 0.0
    tex_ang: float = 0.0
    tex_zoom: float = 1.0
    r: float = 1.0
    g: float = 1.0
    b: float = 1.0
    a: float = 1.0
    r2: float = 0.0
    g2: float = 0.0
    b2: float = 0.0
    a2: float = 0.0
    borde_r: float = 1.0
    borde_g: float = 1.0
    borde_b: float = 1.0
    borde_a: float = 0.0
    init: str | None = None
    por_cuadro: str | None = None


@dataclass
class Preset:
    nombre: str
    base: dict = field(default_factory=dict)
    init: str | None = None       # per_frame_init (una vez al cargar)
    frame: str | None = None      # per_frame (cada cuadro)
    pixel: str | None = None      # per_pixel / per_vertex (cada punto de la malla)
    olas: list = field(default_factory=list)      # hasta 4
    figuras: list = field(default_factory=list)   # hasta 4
    warp: str | None = None       # shader HLSL de warp (MilkDrop 2)
    comp: str | None = None       # shader HLSL de composición (MilkDrop 2)

    def texto(self) -> str:
        desconocidas = set(self.base) - set(_BASE)
        if desconocidas:
            raise ValueError(f"{self.nombre}: claves base desconocidas {sorted(desconocidas)}")
        if len(self.olas) > 4 or len(self.figuras) > 4:
            raise ValueError(f"{self.nombre}: máximo 4 olas y 4 figuras")
        hay_shaders = bool(self.warp or self.comp)
        l = [
            "MILKDROP_PRESET_VERSION=201",
            f"PSVERSION={2 if hay_shaders else 0}",
            f"PSVERSION_WARP={2 if self.warp else 0}",
            f"PSVERSION_COMP={2 if self.comp else 0}",
            "[preset00]",
        ]
        for corto, (clave, defecto) in _BASE.items():
            l.append(f"{clave}={_num(self.base.get(corto, defecto))}")

        for i in range(4):
            o = self.olas[i] if i < len(self.olas) else None
            p = f"wavecode_{i}_"
            if o is None:
                l += [f"{p}enabled=0"]
                continue
            l += [f"{p}enabled=1", f"{p}samples={int(o.samples)}", f"{p}sep={int(o.sep)}",
                  f"{p}bSpectrum={_num(o.espectro)}", f"{p}bUseDots={_num(o.puntos)}",
                  f"{p}bDrawThick={_num(o.grueso)}", f"{p}bAdditive={_num(o.aditiva)}",
                  f"{p}scaling={_num(o.scaling)}", f"{p}smoothing={_num(o.smoothing)}",
                  f"{p}r={_num(o.r)}", f"{p}g={_num(o.g)}", f"{p}b={_num(o.b)}", f"{p}a={_num(o.a)}"]
            for tipo, codigo in (("init", o.init), ("per_frame", o.por_cuadro), ("per_point", o.por_punto)):
                for n, linea in enumerate(_lineas(codigo), 1):
                    l.append(f"wave_{i}_{tipo}{n}={linea}")

        for i in range(4):
            f = self.figuras[i] if i < len(self.figuras) else None
            p = f"shapecode_{i}_"
            if f is None:
                l += [f"{p}enabled=0"]
                continue
            l += [f"{p}enabled=1", f"{p}sides={int(f.lados)}", f"{p}num_inst={int(f.instancias)}",
                  f"{p}additive={_num(f.aditiva)}", f"{p}thickOutline={_num(f.borde_grueso)}",
                  f"{p}textured={_num(f.texturizada)}", f"{p}x={_num(f.x)}", f"{p}y={_num(f.y)}",
                  f"{p}rad={_num(f.rad)}", f"{p}ang={_num(f.ang)}", f"{p}tex_ang={_num(f.tex_ang)}",
                  f"{p}tex_zoom={_num(f.tex_zoom)}", f"{p}r={_num(f.r)}", f"{p}g={_num(f.g)}",
                  f"{p}b={_num(f.b)}", f"{p}a={_num(f.a)}", f"{p}r2={_num(f.r2)}", f"{p}g2={_num(f.g2)}",
                  f"{p}b2={_num(f.b2)}", f"{p}a2={_num(f.a2)}", f"{p}border_r={_num(f.borde_r)}",
                  f"{p}border_g={_num(f.borde_g)}", f"{p}border_b={_num(f.borde_b)}",
                  f"{p}border_a={_num(f.borde_a)}"]
            for tipo, codigo in (("init", f.init), ("per_frame", f.por_cuadro)):
                for n, linea in enumerate(_lineas(codigo), 1):
                    l.append(f"shape_{i}_{tipo}{n}={linea}")

        for tipo, codigo in (("per_frame_init_", self.init), ("per_frame_", self.frame), ("per_pixel_", self.pixel)):
            for n, linea in enumerate(_lineas(codigo), 1):
                l.append(f"{tipo}{n}={linea}")

        for tipo, codigo in (("warp_", self.warp), ("comp_", self.comp)):
            if codigo:
                for n, linea in enumerate(codigo.strip("\n").splitlines(), 1):
                    l.append(f"{tipo}{n}=`{linea}")
        return "\r\n".join(l) + "\r\n"

    def guardar(self, carpeta: str) -> str:
        os.makedirs(carpeta, exist_ok=True)
        seguro = re.sub(r'[<>:"/\\|?*]', "-", self.nombre).strip()
        ruta = os.path.join(carpeta, seguro + ".milk")
        with open(ruta, "w", encoding="ascii", errors="strict", newline="") as f:
            f.write(self.texto())
        return ruta
