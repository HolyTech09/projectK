"""Genera los presets projectK de Reggaeton (dembow, trap latino, urbano) - version abstracta.

Uso: python gen_reggaeton.py   -> escribe presets_projectK/Reggaeton/*.milk

Estilo: psicodelia MilkDrop clasica, nada figurativo. El genero se expresa con la paleta
(morado, magenta, cian sobre negro), con un pulso grave pesado (sub 808: zoom, escala,
brillo que late) y con el patron dembow (bombo en cada tiempo, tarola en 3+ y 4):
el contador de bombos k%2 / k%4 cambia de lado o de sentido, y la tarola da latigazos
de giro o destellos.

Sincronia comun (per_frame, copiada a q):
  q1 = eb   graves con caida corta (bombo)          -> pulso, zoom, brillo
  q2 = em   medios con caida                        -> giro, torsion
  q3 = et   agudos con caida (hi-hat)               -> destellos finos
  q4 = fase acumulada que acelera con los medios
  q5 = es   sub 808 sostenido (caida 0.95)          -> amplitud de lo que "retumba"
  q6 = k    contador de bombos (relativo a bass_att, con refractario)
  q7 = k%2, q8 = k%4 (posicion en el compas dembow)
  q9 = segundos desde el ultimo bombo
  q10 = tarola: golpe de medios fuera del bombo, con caida
Coordenadas: olas x 0..1, y visible 0.22..0.78 (misma escala fisica en x e y);
en shaders uv.y=0 arriba; para distancias redondas se usa (uv-0.5)*float2(texsize.x/texsize.y,1).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "presets_projectK", "Reggaeton")
GENERO = "Reggaeton"

ASP = "float2(texsize.x/texsize.y, 1.0)"


def sincronia(caida_b=0.86, caida_m=0.90, caida_t=0.80):
    """Envolventes con caida + contador de bombos y deteccion de tarola (relativos)."""
    return f"""
        eb = max(eb*{caida_b}, min(max(bass-1.0,0)*1.7, 1.4));
        em = max(em*{caida_m}, min(max(mid-1.0,0)*1.6, 1.4));
        et = max(et*{caida_t}, min(max(treb-1.0,0)*2.0, 1.4));
        es = max(es*0.95, eb);
        golpe = above(bass, bass_att*1.2)*above(bass, 0.9)*above(time - tb, 0.24);
        tb = if(golpe, time, tb);
        k = k + golpe;
        tar = above(mid, mid_att*1.2)*above(mid, 0.9)*above(time - tt, 0.18)*above(time - tb, 0.08);
        tt = if(tar, time, tt);
        etar = max(etar*0.85, tar);
        fase = fase + 0.006 + 0.03*em;
        q1 = eb; q2 = em; q3 = et; q4 = fase; q5 = es;
        q6 = k; q7 = k - int(k/2)*2; q8 = k - int(k/4)*4;
        q9 = min(time - tb, 10); q10 = etar;
        wave_a = 0;
    """


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.base.update(wave_alpha=0.0, wave_mode=0, decay=0.95, warp=0.0, rating=4.0)
    return p


def comp_brillo(glow=0.55, base=0.72, pulso=0.45, tinte="float3(1.0, 0.85, 1.0)"):
    """Composicion comun: imagen + halo (blur) que late con el bombo."""
    return f"""
shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv).xyz*{tinte};
    float3 col = c + g*({glow} + 0.5*q1);
    ret = col*({base} + {pulso}*q1);
}}
"""


# ---------------------------------------------------------------- 1. mariposa de neon
def mariposa():
    """Rorschach: dos curvas polares finas, espejo exacto izquierda/derecha, que se
    tuercen con los medios y se abren con el bombo; estelas que se ondulan hacia arriba."""
    p = nuevo("Mariposa de Neon")
    p.frame = sincronia() + """
        zoom = 1.004 + 0.035*q1;
        tw = tw*0.90 + 0.10*(sin(time*0.37)*1.3 + (q10*2.2 + q2*1.6)*(q7*2-1));
        q11 = tw;
    """
    p.pixel = """
        d = abs(x - 0.5);
        dy = 0.005*sin(d*19 - time*2.1 + q4)*(1 + 2.5*q1);
        dx = (x - 0.5)*0.012*q5;
    """
    curvas = (
        # (lobulos, armonico, escala, color r,g,b)
        (2, 5, 0.22, (1.0, 0.15, 0.80)),
        (3, 7, 0.15, (0.95, 0.75, 1.0)),
    )
    for lob, arm, esc, (r, g, b) in curvas:
        for lado in (1, -1):
            p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.5, por_punto=f"""
                t = sample*6.2832;
                rr = {esc}*(sin({lob}*t + q4*0.5) + (0.35 + 0.25*q2)*sin({arm}*t - time*0.8 + q11*1.6))*(1 + 0.5*q1) + value1*0.05;
                px = abs(rr*cos(t + 0.55*q11*sample));
                x = 0.5 + {lado}*(px*1.05 + 0.004);
                y = 0.5 + rr*sin(t)*0.95;
                br = 0.55 + 0.45*sin(t*3 + time*1.3);
                r = {r}*br; g = min({g}*br + q3*0.4, 1); b = {b}*br; a = 0.9;
            """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv).xyz;
    c = c*0.86 + b*0.10;
    ret = c*float3(0.97, 0.84, 0.98) - 0.004;
}
"""
    p.comp = comp_brillo(0.6, 0.70, 0.5)
    return p


# ---------------------------------------------------------------- 2. tunel del sub
def tunel():
    """Tunel infinito procedural: anillos que vienen hacia ti y rayos que se tuercen;
    el sub 808 lo ensancha de golpe y la tarola enciende los rayos."""
    p = nuevo("Garganta del Sub")
    p.frame = sincronia() + """
        zz = zz + 0.008 + 0.05*q1 + 0.02*q2;
        zz = zz - int(zz/2)*2;
        q11 = zz;
        tg = tg*0.9 + 0.1*(q7*2 - 1);
        q12 = tg;
        zoom = 1; rot = 0;
    """
    p.pixel = """
        zoom = 1.025 + 0.05*q1 + 0.02*rad;
        rot = (0.03 + 0.05*q2)*q12*(1.2 - rad);
    """
    p.warp = f"""
shader_body
{{
    float2 d = (uv - 0.5)*{ASP};
    d = d*(1.0 - 0.45*q1);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float zi = 0.30/r;
    float z = zi + q11;
    float tw = a + zi*0.55*q12 + 0.6*sin(zi*0.7 + time*0.4)*(0.4 + q2);
    float anillos = pow(abs(sin(z*3.1416)), 6.0);
    float rayos = pow(abs(sin(tw*4.0)), 10.0);
    float s = 0.5 + 0.5*sin(zi*0.8 + time*0.3);
    float3 mor = float3(0.55, 0.08, 1.0);
    float3 cian = float3(0.10, 0.85, 1.0);
    float3 mag = float3(1.0, 0.12, 0.78);
    float fz = saturate(r*4.0)*saturate((r - 0.04)*10.0);
    float3 col = lerp(mor, cian, s)*anillos*(0.30 + 0.7*q1)*fz
               + lerp(mag, mor, s)*rayos*(0.25 + 0.7*q10 + 0.4*q3)*saturate(r*3.0);
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.78 + col*0.50 - 0.006;
}}
"""
    p.comp = comp_brillo(0.22, 0.75, 0.40)
    return p


# ---------------------------------------------------------------- 3. remolino dembow
def remolino():
    """Fluido: anillos de luz que el campo de remolinos (sin(rad) en per_pixel) estira en
    espirales liquidas; cada dos bombos el giro cambia de sentido (vaiven del dembow)."""
    p = nuevo("Remolino Dembow")
    p.frame = sincronia() + """
        dir = if(below(q8, 2), 1, -1);
        sd = sd*0.72 + 0.28*dir;
        q11 = sd;
        zoom = 1; rot = 0;
    """
    p.pixel = """
        rot = (0.05 + 0.09*q2)*sin(rad*7 - time*1.3 + q4)*q11;
        zoom = 1.0 + 0.02*sin(ang*3 + time*0.7) + 0.05*q1*(1 - rad);
        dx = 0.003*sin(y*9 + time);
    """
    for i, (rr, col) in enumerate(((0.07, (1.0, 0.1, 0.8)), (0.12, (0.1, 0.85, 1.0)), (0.17, (0.55, 0.1, 1.0)))):
        p.olas.append(Ola(samples=128, grueso=True, aditiva=True, por_punto=f"""
            t = sample*6.2832;
            ca = q4*{0.7 + 0.4*i} + {i*2.1};
            cxw = 0.5 + 0.10*cos(ca);
            cyw = 0.5 + 0.08*sin(ca*1.3);
            rr = {rr}*(1 + 0.4*q1) + value1*0.03;
            x = cxw + rr*cos(t);
            y = cyw + rr*sin(t);
            r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.55 + 0.4*q1;
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv).xyz;
    ret = (c*0.88 + b*0.11)*0.985 - 0.002;
}
"""
    p.comp = comp_brillo(0.35, 0.75, 0.45)
    return p


# ---------------------------------------------------------------- 4. caleidoscopio 808
def caleidoscopio():
    """Caleidoscopio de 6 pliegues sobre figuras de Lissajous que dejan estela; el bombo
    acerca el espejo y la fase de medios gira los pliegues."""
    p = nuevo("Caleidoscopio 808")
    p.frame = sincronia() + """
        zoom = 1.015 + 0.03*q1; rot = 0.01 + 0.02*sin(time*0.2);
    """
    for i, (fa, fb, col) in enumerate(((3, 2, (1.0, 0.15, 0.8)), (5, 4, (0.15, 0.85, 1.0)))):
        p.olas.append(Ola(samples=400, grueso=False, aditiva=True, por_punto=f"""
            t = sample*6.2832;
            x = 0.5 + 0.30*sin({fa}*t + q4*{0.6 + i*0.3}) + value1*0.03;
            y = 0.5 + 0.22*sin({fb}*t + time*{0.3 + i*0.2})*(0.8 + 0.4*q1);
            r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.8;
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.86, 0.95) - 0.006;
}
"""
    p.comp = f"""
shader_body
{{
    float2 d = (uv - 0.5)*{ASP};
    float r = length(d)*(1.0 - 0.25*q1);
    float a = atan2(d.y, d.x) + q4*0.35;
    float seg = 1.0472;
    a = frac(a/seg)*seg;
    a = abs(a - seg*0.5);
    float2 u2 = 0.5 + float2(cos(a)*r*texsize.y/texsize.x, sin(a)*r);
    float3 c = tex2D(sampler_main, u2).xyz;
    float3 g = GetBlur1(u2).xyz;
    float3 col = c + g*(0.35 + 0.25*q1)*float3(0.9, 0.6, 1.0);
    col = col*smoothstep(0.06, 0.30, dot(c, float3(0.4, 0.3, 0.4)) + 0.04);
    ret = col*(0.72 + 0.25*q1);
}}
"""
    return p


# ---------------------------------------------------------------- 5. venas de plasma
def venas():
    """Plasma de interferencia convertido en filamentos finos (los ceros de sin(v));
    el campo arrastra la imagen previa y deja venas liquidas. El bombo engrosa las venas."""
    p = nuevo("Venas de Plasma")
    p.frame = sincronia() + "zoom = 1; rot = 0;"
    p.warp = f"""
shader_body
{{
    float2 p = (uv - 0.5)*{ASP}*3.0;
    float t = time*0.35 + q4*0.5;
    float v = sin(p.x*2.1 + t) + sin(p.y*2.7 - t*1.3 + q1*1.2)
            + sin((p.x + p.y)*1.7 + t*0.7)
            + sin(length(p - float2(sin(t*0.6), cos(t*0.5))*1.5)*3.0 - t*2.0);
    float vena = exp(-abs(sin(v*2.2))*(32.0 - 14.0*q1));
    float2 fl = float2(cos(v*1.3), sin(v*1.3))*(0.006 + 0.01*q1);
    float3 c = tex2D(sampler_main, uv + fl).xyz*0.88;
    float s = 0.5 + 0.5*sin(v*0.8 + time*0.5);
    float3 col = lerp(float3(0.55, 0.05, 1.0), float3(1.0, 0.1, 0.75), s);
    col = lerp(col, float3(0.1, 0.9, 1.0), saturate(0.35 + q3 + q10)*step(0.6, s));
    ret = c + col*vena*0.75;
}}
"""
    p.comp = comp_brillo(0.4, 0.70, 0.5)
    return p


# ---------------------------------------------------------------- 6. espirografo
def espirografo():
    """Cuatro espirografos (hipotrocoides) finos que giran a distinta velocidad; el bombo
    abre el brazo de la pluma y el feedback los arrastra hacia dentro en espiral."""
    p = nuevo("Espirografo Nocturno")
    p.frame = sincronia() + """
        zoom = 1.012 + 0.03*q1; rot = 0.012 + 0.03*q2;
    """
    # (radio base de la rueda, vueltas, color): la razon de la rueda deriva con el tiempo y
    # salta con cada 4 bombos (q8), asi la figura nunca se asienta en una estrella cerrada.
    specs = ((0.27, 2, (1.0, 0.12, 0.8)), (0.38, 2, (0.15, 0.85, 1.0)),
             (0.31, 3, (0.95, 0.8, 1.0)), (0.22, 3, (0.55, 0.1, 1.0)))
    p.frame += """
        cuatro = equal(q8, 0)*above(q1, 0.6);
        salto = if(cuatro*above(time - ts, 1.0), salto + 1, salto);
        ts = if(cuatro, time, ts);
        salto = salto - int(salto/5)*5;
        q12 = salto;
    """
    for i, (rr, nv, col) in enumerate(specs):
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, por_punto=f"""
            rw = {rr} + 0.035*sin(time*0.11 + {i*1.7}) + 0.018*q12*{(1 if i % 2 == 0 else -1)};
            kk = (1 - rw)/rw;
            t = sample*6.2832*{nv};
            dd = {0.45 + 0.1*i} + 0.9*q5 + 0.2*sin(time*0.4 + {i});
            px = (1 - rw)*cos(t) + dd*rw*cos(kk*t);
            py = (1 - rw)*sin(t) - dd*rw*sin(kk*t);
            an = q4*{(0.5 + 0.3*i) * (1 if i % 2 == 0 else -1)} + {i*0.8};
            sc = {0.27 - 0.025*i}*(1 + 0.3*sin(time*0.5 + {i*1.6}) + 0.25*q5);
            ox = 0.5 + 0.09*sin(time*0.23 + {i*1.57}) + 0.05*q1*{(1 if i < 2 else -1)};
            oy = 0.5 + 0.07*cos(time*0.19 + {i*2.1});
            x = ox + sc*(px*cos(an) - py*sin(an));
            y = oy + sc*(px*sin(an) + py*cos(an));
            r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.55;
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.90, 0.84, 0.93) - 0.006;
}
"""
    p.comp = comp_brillo(0.5, 0.72, 0.45)
    return p


# ---------------------------------------------------------------- 7. pulso fractal
def fractal():
    """Recursion por zoom+giro: un pentagono y un triangulo de contorno se copian hacia
    dentro sin fin; con cada bombo la espiral se hunde mas y la tarola invierte el giro."""
    p = nuevo("Pulso Fractal")
    p.base.update(tex_wrap=1)
    p.frame = sincronia() + """
        tars = if(above(q10, 0.9)*above(time - tinv, 0.5), -1, 1);
        tinv = if(below(tars, 0), time, tinv);
        sgn = if(sgn, sgn, 1)*tars;
        sg = sg*0.85 + 0.15*sgn;
        q11 = sg;
        zoom = 1; rot = 0;
    """
    p.pixel = """
        zoom = 1.0 + 0.01*sin(rad*5 - time*0.7);
        rot = 0.004*q11;
    """
    p.frame += """
        ga = ga + (0.012 + 0.03*q2)*q11;
        ga = ga - int(ga/6.2832)*6.2832;
        q12 = ga;
        q13 = 1.30 + 0.30*q1;
    """
    # semillas: trazos de osciloscopio finos (no poligonos) que la recursion copia hacia dentro
    for i, col in enumerate(((1.0, 0.15, 0.8), (0.15, 0.85, 1.0))):
        p.olas.append(Ola(samples=512, grueso=True, aditiva=True, smoothing=0.6, por_punto=f"""
            t = sample*6.2832;
            rr = {0.40 + 0.05*i} + value1*0.06*(1 + q1);
            an = t + q4*{0.4 if i == 0 else -0.55};
            x = 0.5 + rr*cos(an)*(0.75 + 0.25*sin(t*{3 + i*2} + time*0.6));
            y = 0.5 + rr*sin(an)*(0.75 + 0.25*cos(t*{2 + i*3} - time*0.5));
            r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.85;
        """))
    p.warp = f"""
shader_body
{{
    float2 d = (uv - 0.5)*{ASP};
    float ca = cos(q12 + 0.35*q11);
    float sa = sin(q12 + 0.35*q11);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*q13;
    float2 u2 = e*float2(texsize.y/texsize.x, 1.0) + 0.5;
    float m = step(abs(u2.x - 0.5), 0.5)*step(abs(u2.y - 0.5), 0.5);
    float3 c = tex2D(sampler_main, uv).xyz*0.80;
    float3 k = tex2D(sampler_main, u2).xyz*m*float3(0.99, 0.93, 1.0);
    ret = max(c, k*1.0) - 0.002;
}}
"""
    p.comp = f"""
shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv).xyz*float3(1.0, 0.7, 1.0);
    float2 d = (uv - 0.5)*{ASP};
    float vin = saturate(1.3 - length(d)*1.2);
    ret = (c*1.15 + g*(0.45 + 0.4*q1))*(0.85 + 0.4*q1)*(0.6 + 0.4*vin);
}}
"""
    return p


# ---------------------------------------------------------------- 8. interferencia morada
def interferencia():
    """Moire de dos sistemas de anillos cuyos centros se mecen de lado a lado con cada
    bombo; las franjas de interferencia magenta/cian se arrastran con el feedback."""
    p = nuevo("Interferencia Morada")
    p.frame = sincronia() + """
        lado = q7*2 - 1;
        sw = sw*0.96 + 0.04*lado;
        q11 = sw;
        zoom = 1.01 + 0.02*q1; rot = 0.004;
    """
    p.warp = f"""
shader_body
{{
    float2 p = (uv - 0.5)*{ASP};
    float2 c1 = float2(0.25*q11 + 0.1*sin(time*0.3), 0.12*sin(time*0.41));
    float2 c2 = float2(-0.25*q11 - 0.1*sin(time*0.3), -0.12*sin(time*0.37));
    float f = 52.0 + 10.0*q5;
    float m = sin(length(p - c1)*f - time*2.5)*sin(length(p - c2)*f + time*1.7 + q4);
    float3 mag = float3(1.0, 0.12, 0.78);
    float3 cian = float3(0.12, 0.85, 1.0);
    float3 col = mag*pow(saturate(m), 3.0) + cian*pow(saturate(-m), 3.0)*(0.45 + 0.7*q3)
               + float3(0.4, 0.05, 0.8)*pow(1.0 - abs(m), 12.0)*0.5;
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.55 + col*0.62;
}}
"""
    p.comp = comp_brillo(0.3, 0.72, 0.5)
    return p


TODOS = [mariposa, tunel, remolino, caleidoscopio, venas, espirografo, fractal, interferencia]

if __name__ == "__main__":
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in TODOS:
        print(fn().guardar(CARPETA))
