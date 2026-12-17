"""Genera los presets projectK de Death Metal (death, brutal death, death tecnico, gore abstracto).

Uso: python gen_death_metal.py   -> regenera todo en presets_projectK/Death Metal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion, fractales). Nada figurativo: ni
objetos, ni cuerpos, ni paisajes, ni simbolos, ni texto. El genero se nota solo en:
- la paleta: rojo oscuro (sangre seca), negro profundo y verde podrido (bilis, moho);
- el caracter del movimiento: brutal y pesado, con deformaciones organicas VISCOSAS (todo se
  estira, se funde, gotea y se coagula, como un liquido espeso);
- el ritmo: el doble bombo continuo (12-16 golpes/s) se traduce en un temblor/empuje constante
  (q1 con caida muy corta y q6 acumulador de empuje que avanza a cada golpe), no en destellos.

Capas de sincronia (caidas normalizadas por fps, calibradas a 60 fps):
  q1 = bombo (graves, caida corta)        -> pulso de escala/zoom, hinchazon y brillo
  q2 = guitarras (medios)                  -> giro, torsion y forma
  q3 = platillos/blast (agudos)            -> chispa fina, motas
  q4 = fase que acelera con los medios;  q5 = fase lenta (vida en calma)
  q6 = empuje acumulado por el bombo;    q7 = nivel suave de graves
  q8/q9 aspecto de figuras, q19 aspecto de olas; en shaders (uv - 0.5)/aspect.yx.

Las 8 tecnicas:
 1. Coagulos en Fusion: metaballs (isosuperficie de 5 masas) dibujadas en el feedback, que se
    funden entre si y dejan estela que se pudre de rojo a verde.
 2. Remolino Putrefacto: vortice de feedback por pixel alimentado por un anillo de espectro;
    el color envejece en el warp (lo nuevo es sangre, lo viejo se vuelve verde podrido).
 3. Caleidoscopio Necrotico: caleidoscopio de 6 gajos sobre un feedback viscoso alimentado por
    dos curvas de Lissajous.
 4. Moire Visceral: interferencia de anillos de tres centros sobre un dominio deformado.
 5. Tunel Visceral: tunel log-polar acanalado que el doble bombo empuja hacia adelante.
 6. Goteo Espeso: espirografo (hipotrocoide) cuyas estelas escurren hacia abajo en columnas de
    distinta velocidad, en espejo izquierda/derecha.
 7. Coagulo Fractal: conjunto de Julia (escape con trampa de orbita) que respira con el bombo.
 8. Enjambre Gangrenoso: cadena de 48 gotas en un anillo ondulante con feedback que se expande
    y gira (recursion de anillos).

Seguridad: ningun destello blanco a pantalla completa; el golpe hincha y aviva el color local.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Death Metal")
GENERO = "Death Metal"


def ritmo(kb=0.70, km=0.80, kt=0.62, giro=0.05, empuje=0.06):
    """Bloque per_frame comun. Doble bombo: caida del bombo muy corta."""
    return f"""
    ff = min(max(fps, 15), 144); dt = 1/ff; kf = 60*dt;
    eb = max(eb*pow({kb}, kf), min(max(bass - 0.95, 0)*1.7, 1.4));
    em = max(em*pow({km}, kf), min(max(mid - 0.95, 0)*1.7, 1.4));
    et = max(et*pow({kt}, kf), min(max(treb - 0.95, 0)*2.0, 1.4));
    fase = fase + (0.01 + {giro}*em)*kf; fase = fase - int(fase/628.32)*628.32;
    lenta = lenta + 0.005*kf; lenta = lenta - int(lenta/628.32)*628.32;
    emp = emp + (0.004 + {empuje}*eb)*kf; emp = emp - int(emp/200)*200;
    niv = niv + (min(bass_att, 1.8) - niv)*min(1, 0.05*kf);
    q1 = eb; q2 = em; q3 = et; q4 = fase; q5 = lenta; q6 = emp; q7 = niv;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    """


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.init = "niv = 1;"
    p.base.update(wave_alpha=0.0, wave_mode=0, zoom=1.0, warp=0.0, decay=1.0)
    return p


TONO = "ret = 1.0 - exp(-col*1.4);"
PISO = "col += float3(0.018, 0.004, 0.004);"


# ---------------------------------------------------------------------------
# 1. Coagulos en Fusion
# ---------------------------------------------------------------------------
def coagulos():
    p = nuevo("Coagulos en Fusion")
    p.frame = ritmo() + """
    q10 = 0.085 + 0.04*q1 + 0.015*q7;
    """
    blobs = ""
    for i, (a, b, ph) in enumerate([(0.9, 1.3, 0.0), (1.1, 0.7, 1.7), (0.6, 1.0, 3.1),
                                    (1.4, 0.9, 4.4), (0.8, 1.6, 5.5)]):
        blobs += f"""
    float2 c{i} = float2(0.6*sin(q5*{a}*1.6 + q4*0.4 + {ph}), 0.36*cos(q5*{b}*1.6 - q4*0.3 + {ph}*1.3));
    float2 e{i} = p - c{i};
    f += q10*q10/(dot(e{i}, e{i}) + 0.0005);"""
    p.pixel = "zoom = 0.995 + 0.02*q1; rot = 0.004*sin(q4*0.5);"
    p.warp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    p += 0.045*float2(sin(p.y*7.0 + q4), cos(p.x*6.0 - q5*3.0));
    float f = 0.0;""" + blobs + """
    float borde = exp(-(f - 1.0)*(f - 1.0)*10.0);
    float dentro = smoothstep(0.9, 2.5, f);
    float3 nuevo = float3(0.75, 0.04, 0.03)*dentro*(0.25 + 0.35*q1) + float3(0.35, 0.6, 0.08)*borde*(0.3 + 0.3*q2);
    float3 c = tex2D(sampler_main, uv).xyz;
    c = float3(c.r*0.9, c.g*0.95 + c.r*0.03, c.b*0.85);
    ret = max(c - 0.006, nuevo);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 col = c*1.3 + GetBlur1(uv).xyz*float3(0.7, 0.25, 0.1)*0.6 + GetBlur3(uv).xyz*float3(0.4, 0.05, 0.03)*0.4;
    col += float3(0.5, 0.8, 0.3)*pow(saturate(c.g*2.0 - 0.6), 2.0)*q3*0.6;
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 2. Remolino Putrefacto
# ---------------------------------------------------------------------------
def remolino():
    p = nuevo("Remolino Putrefacto")
    p.frame = ritmo()
    p.pixel = """
    zoom = 0.955 + 0.04*rad - 0.04*q1;
    rot = 0.07*(1 - rad) + 0.015 + 0.04*q2;
    dx = 0.006*sin(y*9 + q5*4); dy = 0.006*cos(x*8 - q5*3);
    """
    p.olas.append(Ola(samples=400, smoothing=0.3, grueso=True, r=1, g=0.1, b=0.05, a=1,
                      por_punto="""s = sample*6.2832;
                                   rr = (0.44 + 0.1*value1 + 0.05*q1 + 0.02*sin(s*5 + q4))*q19;
                                   x = 0.5 + rr*cos(s - q4); y = 0.5 + rr*sin(s - q4);
                                   r = 0.9; g = 0.08 + 0.3*q3; b = 0.04; a = 0.85;"""))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 v = float3(c.r*0.93, c.g*0.985 + c.r*0.05, c.b*0.88);
    ret = v - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 col = c*1.4 + GetBlur1(uv).xyz*float3(0.8, 0.3, 0.1)*0.8 + GetBlur3(uv).xyz*float3(0.5, 0.05, 0.03)*0.4;
    col *= smoothstep(0.0, 0.15, rad);
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 3. Caleidoscopio Necrotico
# ---------------------------------------------------------------------------
def caleido():
    p = nuevo("Caleidoscopio Necrotico")
    p.frame = ritmo() + "q10 = q5*0.6 + q4*0.4;"
    p.pixel = """
    zoom = 1.01 + 0.035*q1;
    rot = 0.006 + 0.01*q2;
    dx = 0.005*sin(y*11 + q4); dy = 0.005*sin(x*13 - q5*5);
    """
    liss = """s = sample*6.2832;
              k = 0.8 + 0.3*q1;
              x = 0.5 + {ax}*k*sin(s*{a} + q4)*q19;
              y = 0.5 + {ay}*k*sin(s*{b} + q5*2)*q19*1.78;
              r = {r}; g = {g} + 0.25*q3; b = {bb}; a = 0.7;"""
    p.olas.append(Ola(samples=400, smoothing=0.4, grueso=True,
                      por_punto=liss.format(ax=0.22, ay=0.13, a=3, b=2, r=0.85, g=0.05, bb=0.04)))
    p.olas.append(Ola(samples=400, smoothing=0.4, grueso=False,
                      por_punto=liss.format(ax=0.18, ay=0.1, a=5, b=4, r=0.05, g=0.35, bb=0.03)))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = float3(c.r*0.93, c.g*0.88, c.b*0.8) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float r = length(p);
    float a = atan2(p.y, p.x) + q10;
    float seg = 1.0472;
    a = abs(frac(a/seg + 0.5) - 0.5)*seg;
    r = r*(1.0 + 0.04*sin(r*14.0 - q6*2.0));
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz;
    float3 col = c*1.35 + GetBlur1(m).xyz*float3(0.8, 0.12, 0.06)*0.7 + GetBlur3(m).xyz*float3(0.4, 0.04, 0.03)*0.4;
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 4. Moire Visceral
# ---------------------------------------------------------------------------
def moire():
    p = nuevo("Moire Visceral")
    p.frame = ritmo(empuje=0.12)
    p.pixel = "zoom = 1.0; rot = 0;"
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    p += 0.06*float2(sin(p.y*5.0 + q5*3.0 + q4), sin(p.x*4.0 - q5*2.0));
    float2 a1 = float2(0.35*sin(q5*1.1), 0.2*cos(q5*0.9));
    float2 a2 = float2(-0.4*cos(q5*0.7 + 1.0), 0.18*sin(q5*1.3 + 2.0));
    float2 a3 = float2(0.25*sin(q4*0.2 + 3.0), -0.22*cos(q5*0.8));
    float s1 = sin(length(p - a1)*60.0 - q6*6.0);
    float s2 = sin(length(p - a2)*57.0 - q6*5.0);
    float s3 = sin(length(p - a3)*53.0 + q6*4.0);
    float m = s1*s2 + 0.6*s3;
    float rojo = smoothstep(0.2, 0.9, m);
    float verde = smoothstep(0.4, 1.0, -m*s3);
    float rojo2 = smoothstep(-0.3, 0.6, m)*0.35;
    float3 col = float3(0.95, 0.05, 0.03)*(rojo + rojo2)*(0.8 + 0.6*q1) + float3(0.3, 0.6, 0.07)*verde*(0.8 + 0.5*q2);
    col += float3(0.4, 0.55, 0.2)*pow(saturate(rojo*verde*4.0), 2.0)*q3;
    col *= 0.85 + 0.35*q1;
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 5. Tunel Visceral
# ---------------------------------------------------------------------------
def tunel():
    p = nuevo("Tunel Visceral")
    p.frame = ritmo(empuje=0.10) + "q10 = 0.4*sin(q5*0.7) + q4*0.15;"
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    p += 0.03*float2(sin(p.y*8.0 + q4), cos(p.x*7.0 - q5*4.0));
    float r = length(p) + 0.001;
    float a = atan2(p.y, p.x);
    float z = 0.25/r + q6*1.5;
    float v = a/3.1416*4.0 + q10 + 0.6*sin(z*0.7 + q5*2.0);
    float cost = 0.5 + 0.5*sin(z*6.0 + 1.3*sin(v*3.1416));
    float pliegue = 0.5 + 0.5*sin(v*3.1416*2.0 + z*1.5);
    float3 col = float3(0.6, 0.03, 0.02)*pow(cost, 3.0)*(1.0 + 0.8*q1);
    col += float3(0.2, 0.4, 0.04)*pow(pliegue*(1.0 - cost), 4.0)*(0.8 + 0.6*q2);
    col += float3(0.5, 0.7, 0.3)*pow(cost*pliegue, 12.0)*q3;
    col *= smoothstep(0.02, 0.25, r)*(0.8 + 0.3*q1);
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 6. Goteo Espeso
# ---------------------------------------------------------------------------
def goteo():
    p = nuevo("Goteo Espeso")
    p.frame = ritmo()
    p.pixel = """
    col = 0.5 + 0.5*sin(x*23 + 3*sin(x*7 + q5));
    dy = (0.004 + 0.011*col)*(0.5 + 1.2*q1);
    dx = 0.002*sin(y*10 + q4);
    zoom = 1.006 + 0.025*q1; rot = 0.004*sin(q4*0.6);
    """
    p.olas.append(Ola(samples=512, smoothing=0.2, grueso=True,
                      por_punto="""s = sample*6.2832*0.4 + q5*3;
                                   R = 0.2; rr = 0.075 + 0.03*q2; d = 0.11 + 0.05*q1;
                                   k = R/rr - 1;
                                   ux = (R - rr)*cos(s*3 + q4) + d*cos(k*s*3 - q4*1.3);
                                   uy = (R - rr)*sin(s*3 + q4) - d*sin(k*s*3 - q4*1.3);
                                   x = 0.5 + (-0.45 + ux*1.1 + 0.15*sin(q5*2.3))*q19; y = 0.5 + (uy*1.1 + 0.22*sin(q5*1.7 + q4*0.2))*q19;
                                   r = 0.9; g = 0.03 + 0.08*q3; b = 0.02; a = 0.85;"""))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv).xyz;
    c = lerp(c, b, 0.25);
    ret = float3(c.r*0.95, c.g*0.94 + c.r*0.02, c.b*0.8) - 0.005;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = tex2D(sampler_main, m).xyz;
    float3 col = c*1.4 + GetBlur2(m).xyz*float3(0.8, 0.12, 0.06)*0.8;
    float l = dot(c, float3(0.3, 0.6, 0.1));
    col += float3(0.3, 0.5, 0.1)*pow(saturate(l*2.0 - 0.5), 3.0)*q3;
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 7. Coagulo Fractal
# ---------------------------------------------------------------------------
def fractal():
    p = nuevo("Coagulo Fractal")
    p.frame = ritmo() + """
    q10 = -0.75 + 0.08*sin(q5*1.3) + 0.05*sin(q4*0.3);
    q11 = 0.16 + 0.06*cos(q5*0.9) + 0.03*q2;
    q12 = 1.35 - 0.18*q1;
    q13 = q5*0.4;
    """
    itera = """
    z = float2(z.x*z.x - z.y*z.y, 2.0*z.x*z.y) + cc;
    z = clamp(z, -3.0, 3.0);
    t = min(t, abs(dot(z, z) - 0.25));
    t2 = min(t2, abs(z.y));"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float cs = cos(q13); float sn = sin(q13);
    p = float2(p.x*cs - p.y*sn, p.x*sn + p.y*cs);
    p += 0.02*float2(sin(p.y*9.0 + q4), cos(p.x*8.0 + q5*3.0));
    float2 z = p*q12*2.0;
    float2 cc = float2(q10, q11);
    float t = 10.0;
    float t2 = 10.0;""" + itera * 9 + """
    float3 col = float3(0.7, 0.03, 0.02)*exp(-t*6.0)*(0.9 + 0.7*q1);
    col += float3(0.22, 0.45, 0.05)*exp(-t2*18.0)*(0.7 + 0.5*q2);
    col += float3(0.5, 0.7, 0.3)*exp(-t*40.0)*q3*0.6;
    """ + PISO + "\n    " + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 8. Enjambre Gangrenoso
# ---------------------------------------------------------------------------
def enjambre():
    p = nuevo("Enjambre Gangrenoso")
    p.frame = ritmo()
    p.pixel = """
    zoom = 1.045 + 0.05*q1 - 0.02*rad;
    rot = 0.025*sin(q4*0.5) + 0.02*q2;
    dx = 0.006*sin(y*12 + q5*4); dy = 0.006*cos(x*10 - q5*3);
    """
    p.figuras.append(Figura(lados=24, instancias=48, rad=0.02, aditiva=True,
                            r=0.9, g=0.08, b=0.04, a=0.9, r2=0.25, g2=0.45, b2=0.05, a2=0.3,
                            por_cuadro="""s = instance/num_inst*6.2832;
                                          rr = 0.24 + 0.09*sin(s*5 + q4*1.5) + 0.06*sin(s*3 - q5*4) + 0.05*q1;
                                          x = 0.5 + rr*cos(s + q5)*q8;
                                          y = 0.5 + rr*sin(s + q5)*q9;
                                          rad = 0.02 + 0.016*q1 + 0.008*sin(s*7 + q4);
                                          g = 0.08 + 0.35*q3*abs(sin(s*11));"""))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv).xyz, 0.3);
    ret = float3(c.r*0.95, c.g*0.95 + c.r*0.02, c.b*0.85) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 col = c*1.4 + GetBlur2(uv).xyz*float3(0.6, 0.3, 0.1)*0.5;
    """ + PISO + "\n    " + TONO + """
}"""
    return p


PRESETS = [coagulos, remolino, caleido, moire, tunel, goteo, fractal, enjambre]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in PRESETS:
        print(fn().guardar(CARPETA))


if __name__ == "__main__":
    main()
