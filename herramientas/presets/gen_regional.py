"""Genera los presets projectK de Regional Mexicano - version abstracta.

Uso: python gen_regional.py   -> escribe presets_projectK/Regional Mexicano/*.milk

Estilo: psicodelia MilkDrop clasica, nada figurativo. El genero se expresa con la paleta
(verde, blanco, rojo, dorado, terracota, rosa mexicano) y sobre todo con el REBOTE DE DOS
TIEMPOS de la tuba (oompah): el contador de golpes k%2 alterna arriba/abajo, izquierda/
derecha o sentido de giro, como un brinco de zapateado; los metales (medios) abren y
tuercen; las trompetas y platillos (agudos) dan destellos finos.

Sincronia comun (per_frame, copiada a q):
  q1 = graves con caida (tuba / bombo)        -> salto, escala, brillo
  q2 = medios con caida (acordeon, metales)    -> apertura, torsion
  q3 = agudos con caida (trompetas, platillo)  -> destellos
  q4 = fase acumulada que acelera con los medios
  q5 = rebote suavizado de dos tiempos: va hacia +1 en golpes pares y -1 en impares
  q6 = k   contador de golpes de graves (relativo a bass_att, con refractario)
  q7 = k%2
  q8 = segundos desde el ultimo golpe de graves
  q10 = golpe de medios con caida (trompetazo)
Coordenadas: olas x 0..1, y visible 0.22..0.78 (misma escala fisica en x e y);
en shaders uv.y=0 arriba; para distancias redondas se usa (uv-0.5)*float2(texsize.x/texsize.y,1).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "presets_projectK", "Regional Mexicano")
GENERO = "Regional Mexicano"

ASP = "float2(texsize.x/texsize.y, 1.0)"
VERDE = (0.0, 0.92, 0.32)
BLANCO = (1.0, 0.95, 0.88)
ROJO = (1.0, 0.12, 0.10)
ORO = (1.0, 0.72, 0.15)
TERRA = (0.85, 0.36, 0.18)
ROSA = (1.0, 0.10, 0.55)


def f3(c):
    return f"float3({c[0]}, {c[1]}, {c[2]})"


def sincronia(caida_b=0.82, caida_m=0.86, caida_t=0.78):
    return f"""
        eb = max(eb*{caida_b}, min(max(bass-1.0,0)*1.7, 1.4));
        em = max(em*{caida_m}, min(max(mid-1.0,0)*1.6, 1.4));
        et = max(et*{caida_t}, min(max(treb-1.0,0)*2.0, 1.4));
        golpe = above(bass, bass_att*1.2)*above(bass, 0.9)*above(time - tb, 0.2);
        tb = if(golpe, time, tb);
        k = k + golpe;
        tar = above(mid, mid_att*1.2)*above(mid, 0.9)*above(time - tm, 0.16);
        tm = if(tar, time, tm);
        etar = max(etar*0.85, tar);
        fase = fase + 0.008 + 0.035*em;
        par = k - int(k/2)*2;
        reb = reb*0.8 + 0.2*(par*2 - 1);
        q1 = eb; q2 = em; q3 = et; q4 = fase; q5 = reb;
        t0 = if(golpe*equal(par, 0), time, t0);
        t1 = if(golpe*equal(par, 1), time, t1);
        f0 = if(golpe*equal(par, 0), min(max(bass - 1.0, 0.25), 1.2), f0);
        f1 = if(golpe*equal(par, 1), min(max(bass - 1.0, 0.25), 1.2), f1);
        q6 = k; q7 = par; q8 = min(time - tb, 10); q10 = etar;
        q13 = min(time - t0, 10); q14 = min(time - t1, 10); q15 = f0; q16 = f1;
        wave_a = 0;
    """


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.base.update(wave_alpha=0.0, wave_mode=0, decay=0.95, warp=0.0, rating=4.0)
    return p


def comp_brillo(glow=0.5, base=0.72, pulso=0.45, tinte="float3(1.0, 0.9, 0.8)"):
    return f"""
shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv).xyz*{tinte};
    float3 col = c + g*({glow} + 0.5*q1);
    ret = col*({base} + {pulso}*q1);
}}
"""


# ---------------------------------------------------------------- 1. rosa de dos tiempos
def rosa():
    """Rosas polares finas (cos(n*t)) superpuestas que brincan de giro a un lado y al otro
    con cada tiempo de la tuba; el eco de video volteado las duplica en espejo."""
    p = nuevo("Rosa de Dos Tiempos")
    p.base.update(echo_alpha=0.45, echo_zoom=1.35, echo_orient=1)
    p.frame = sincronia() + """
        zoom = 1.0 + 0.045*q1*q5;
        rot = 0;
    """
    p.pixel = """
        rot = 0.025*sin(time*0.5 + q4)*(1 - rad) + 0.02*q5*q1*rad;
    """
    capas = ((4, 0.25, ROSA, 1.0), (3, 0.17, ORO, -1.4), (6, 0.31, BLANCO, 0.6), (5, 0.12, VERDE, -0.8))
    for n, esc, col, vel in capas:
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, por_punto=f"""
            t = sample*6.2832;
            an = t + 0.35*q5 + q4*{vel*0.3};
            rr = {esc}*cos({n}*t + time*{vel*0.2})*(1 + 0.35*q1 + 0.2*q2*sin(t*2)) + value1*0.03;
            x = 0.5 + rr*cos(an);
            y = 0.5 + rr*sin(an);
            br = 0.7 + 0.3*sin(t*{n} + time);
            r = {col[0]}*br; g = {col[1]}*br; b = {col[2]}*br; a = 0.85;
        """))
    p.warp = f"""
shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.88, 0.84) - 0.004;
}}
"""
    p.comp = comp_brillo(0.5, 0.72, 0.45)
    return p


# ---------------------------------------------------------------- 2. pliegue de dos tiempos
def pliegue():
    """Caleidoscopio de espejo (4 pliegues por abs(uv-0.5), y un segundo pliegue interior)
    sobre filamentos verde, blanco y rojo que fluyen en el feedback; con cada tiempo de la
    tuba el espejo se voltea a un lado y al otro, y los metales abren los pliegues."""
    p = nuevo("Pliegue de Dos Tiempos")
    p.frame = sincronia() + "zoom = 1; rot = 0;"
    p.pixel = """
        dx = 0.006*sin(y*8 + time*0.9 + q4)*(1 + q2);
        dy = 0.005*cos(x*7 - time*0.7)*(1 + q1);
        zoom = 1.008 + 0.02*q1;
    """
    p.warp = f"""
shader_body
{{
    float2 p = (uv - 0.5)*{ASP}*2.2;
    float w = p.x*2.0 + sin(p.y*3.0 + time*0.6 + q4)*1.3 + sin(p.y*1.3 - time*0.4)*0.8;
    float fil = exp(-abs(sin(w*2.0))*22.0);
    float idx = frac(w/4.7124 + 10.0);
    float3 col = lerp({f3(VERDE)}, {f3(BLANCO)}, step(0.3333, idx));
    col = lerp(col, {f3(ROJO)}, step(0.6667, idx));
    float3 c = tex2D(sampler_main, uv).xyz*0.90 - 0.004;
    ret = c + col*fil*(0.30 + 0.45*q1 + 0.25*q3);
}}
"""
    p.comp = f"""
shader_body
{{
    float2 d = (uv - 0.5)*{ASP};
    float an = 0.45*q5 + 0.1*sin(time*0.2);
    float ca = cos(an);
    float sa = sin(an);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    d = abs(d);
    float ab = 0.16 + 0.12*q2;
    d = abs(d - ab);
    d = d*(0.95 - 0.15*q1);
    float2 u2 = d*float2(texsize.y/texsize.x, 1.0) + 0.5;
    float3 c = tex2D(sampler_main, u2).xyz;
    float3 g = GetBlur1(u2).xyz;
    ret = (c*1.3 + g*(0.45 + 0.4*q1))*(0.8 + 0.4*q1);
}}
"""
    return p


# ---------------------------------------------------------------- 3. zapateado lissajous
def zapateado():
    """Lissajous de puntos que dejan rastros en zigzag: el feedback salta hacia arriba y
    hacia abajo alternando con cada tiempo, como un zapateado de luz."""
    p = nuevo("Zapateado Lissajous")
    p.frame = sincronia() + """
        dy = 0.014*q5*(0.3 + q1);
        zoom = 1.006 + 0.02*q1; rot = 0;
    """
    p.pixel = "dx = 0.004*sin(y*14 + time*1.7)*(1 + q2);"
    specs = ((3, 2, ORO, 0.0), (5, 4, ROSA, 1.3), (2, 3, BLANCO, 2.6), (4, 5, VERDE, 3.9))
    for fa, fb, col, ph in specs:
        p.olas.append(Ola(samples=512, puntos=True, grueso=True, aditiva=True, por_punto=f"""
            t = sample*6.2832;
            x = 0.5 + 0.32*sin({fa}*t + q4*0.7 + {ph})*(0.85 + 0.25*q1) + value1*0.02;
            y = 0.5 + 0.21*sin({fb}*t + time*0.37 + {ph});
            r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.75 + 0.25*q3;
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.86, 0.80) - 0.003;
}
"""
    p.comp = comp_brillo(0.6, 0.70, 0.5)
    return p


# ---------------------------------------------------------------- 4. estallido tricolor
def estallido():
    """Rafagas de chispas abstractas: en cada tiempo nace una explosion desde un foco
    distinto (izquierda en los pares, derecha en los impares); las chispas salen
    disparadas hasta los bordes con velocidad proporcional al golpe y un remolino de
    feedback las curva y deja estelas largas por toda la pantalla."""
    p = nuevo("Estallido Tricolor")
    p.frame = sincronia() + "zoom = 1; rot = 0;"
    p.pixel = """
        rot = (0.025 + 0.03*q2)*sin(rad*5 - time*0.8)*(2*q7 - 1);
        zoom = 1.012 + 0.01*q1;
        dy = 0.003*sin(x*6 + time);
    """
    for capa, (paleta, lado) in enumerate(((("ROJO", "BLANCO", "VERDE", "ORO"), -1),
                                           (("ROSA", "ORO", "VERDE", "BLANCO"), 1))):
        cols = [globals()[n] for n in paleta]
        sel = "".join(
            f"r = if(equal(cc,{j}),{c[0]},r); g = if(equal(cc,{j}),{c[1]},g); b = if(equal(cc,{j}),{c[2]},b);"
            for j, c in enumerate(cols))
        tq, fq = ("q13", "q15") if capa == 0 else ("q14", "q16")
        p.figuras.append(Figura(lados=8, instancias=48, rad=0.02, aditiva=True, a=1.0, a2=0.3, por_cuadro=f"""
            h = abs(sin(instance*12.9898 + {capa*7.1})*43758.5453); h = h - int(h);
            h2 = abs(sin(instance*78.233 + {capa*3.7})*12345.678); h2 = h2 - int(h2);
            an = instance/num_inst*6.2832 + h*0.5;
            tt = {tq};
            vel = (0.5 + 0.9*h2)*(0.7 + 1.3*{fq});
            dd = vel*(1 - exp(-tt*2.2))*0.9;
            fx = 0.5 + {lado}*0.24 + 0.04*sin(time*0.7);
            fy = 0.5 + 0.06*cos(time*0.5 + {capa});
            x = fx + dd*cos(an)*0.5625;
            y = fy + dd*sin(an);
            rad = (0.02 + 0.02*h)*(1 + 0.6*q1);
            cc = int(h2*4);
            {sel}
            r2 = r; g2 = g; b2 = b;
            a = max(1 - tt*0.45, 0.12);
            a2 = a*0.3;
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv).xyz;
    ret = (c*0.93 + b*0.06)*0.995 - 0.002;
}
"""
    p.comp = comp_brillo(0.4, 0.70, 0.4)
    return p


# ---------------------------------------------------------------- 5. marea terracota
def marea():
    """Plasma organico de ruido con dominio deformado y un remolino que cambia de sentido a
    dos tiempos: fondo casi negro y solo brillan venas finas (verde, rosa mexicano, oro y
    terracota) que la tuba empuja y tuerce."""
    p = nuevo("Marea Terracota")
    p.frame = sincronia() + """
        emp = emp + 0.004 + 0.02*q1;
        emp = emp - int(emp);
        q11 = emp;
        sr = sr*0.88 + 0.12*(q7*2 - 1);
        q12 = sr;
        zoom = 1; rot = 0;
    """
    p.pixel = """
        rot = q12*(0.03 + 0.04*q1)*(1.1 - rad) + 0.01*sin(ang*3 + time*0.4);
        zoom = 1.006 + 0.012*q1;
    """
    p.warp = f"""
shader_body
{{
    float2 p = (uv - 0.5)*{ASP};
    float r = length(p);
    float tw = q12*(1.8 + 1.2*q1)*saturate(0.9 - r) + 0.3*sin(time*0.13);
    float ct = cos(tw);
    float st = sin(tw);
    p = float2(p.x*ct - p.y*st, p.x*st + p.y*ct);
    p = p + 0.05*float2(sin(p.y*7.0 + time*0.5), cos(p.x*6.0 - time*0.4));
    float2 f1 = float2(time*0.004, -time*0.003);
    float n1 = tex2D(sampler_noise_hq, p*0.05 + f1).x;
    float n2 = tex2D(sampler_noise_hq, p*0.10 + float2(n1*0.06, -time*0.005)).y;
    float v = n1*1.6 + n2*1.2;
    float w = v*3.0 + q11;
    float l1 = exp(-abs(sin(w*3.1416))*14.0);
    float l2 = exp(-abs(sin(w*6.2832 + 1.3))*28.0)*0.4;
    float s = 0.5 + 0.5*sin(n1*5.0 + time*0.15);
    float3 col = lerp({f3(VERDE)}, {f3(ROSA)}, s);
    col = lerp(col, {f3(ORO)}, saturate(sin(n2*6.0 - time*0.2))*0.6);
    float3 col2 = lerp({f3(TERRA)}, {f3(BLANCO)}, q3);
    float3 o = col*l1*(0.8 + 0.7*q1) + col2*l2*(0.5 + q2);
    float3 c = tex2D(sampler_main, uv).xyz*0.86 - 0.003;
    ret = c + o*0.32;
}}
"""
    p.comp = comp_brillo(0.5, 0.8, 0.4)
    return p


# ---------------------------------------------------------------- 6. tunel de laton
def tunel():
    """Tunel de feedback: anillos espectrales dorado y rosa nacen en el centro y el zoom
    radial fuerte los lleva hasta los bordes en decenas de copias; el centro del tunel se
    mece de lado a lado a dos tiempos (tuba)."""
    p = nuevo("Tunel de Laton")
    p.frame = sincronia() + """
        cxs = cxs*0.85 + 0.15*q5;
        q11 = cxs;
        zoom = 1; rot = 0;
    """
    p.pixel = """
        zoom = 1.06 + (0.08 + 0.06*q1)*rad;
        rot = 0.012 + 0.03*sin(ang*2 + time*0.5)*rad + 0.025*q2*q5;
    """
    for i, (col, rr) in enumerate(((ORO, 0.07), (ROSA, 0.10), (VERDE, 0.13))):
        p.olas.append(Ola(samples=256, espectro=True, grueso=(i < 2), aditiva=True, por_punto=f"""
            t = sample*6.2832 + q4*{1 if i % 2 == 0 else -1};
            rr = {rr} + value1*0.04 + 0.02*q1;
            x = 0.5 + rr*cos(t);
            y = 0.5 + rr*sin(t);
            r = {col[0]}; g = {col[1]}; b = {col[2]};
            a = ({0.9 if i < 2 else 0.6})*(0.06 + 0.6*q1 + pow(abs(sin(time*{5 + 2*i})), 6)*(0.4 + 1.2*q1));
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.95 - 0.004;
}
"""
    p.comp = f"""
shader_body
{{
    float2 d = (uv - 0.5)*{ASP};
    float r = length(d);
    float2 uvb = uv + float2(0.09*q11, 0.03*sin(time*0.6))*saturate(1.0 - r*1.6);
    float3 c = saturate(tex2D(sampler_main, uvb).xyz*1.4 - 0.05);
    float3 g = saturate(GetBlur1(uvb).xyz - 0.08);
    float l = dot(c, float3(0.4, 0.4, 0.2));
    float3 m = lerp({f3(ROSA)}, {f3(ORO)}, saturate(l*2.0));
    m = lerp(m, {f3(BLANCO)}, saturate(l*2.0 - 1.2));
    ret = (lerp(c, m*saturate(l*2.0), 0.5) + g*(0.15 + 0.4*q1))*(0.62 + 0.75*q1);
}}
"""
    return p


# ---------------------------------------------------------------- 7. oleaje de metales
def oleaje():
    """Cuatro trazos de osciloscopio que giran como un abanico y el feedback ondula en
    cintas retorcidas; los metales (medios) abren la amplitud, la tuba las hace brincar."""
    p = nuevo("Oleaje de Metales")
    p.frame = sincronia() + """
        zoom = 1.01 + 0.025*q1; rot = 0;
        q11 = q4*0.4 + 0.3*q5;
    """
    p.pixel = """
        dy = 0.008*sin(x*9 + time*1.4 + q4)*(1 + 1.5*q1);
        dx = 0.005*cos(y*7 - time*1.1);
    """
    for i, col in enumerate((VERDE, BLANCO, ROJO, ORO)):
        p.olas.append(Ola(samples=256, grueso=False, aditiva=True, smoothing=0.7, por_punto=f"""
            s = sample - 0.5;
            an = q11 + {i}*0.785;
            amp = (0.06 + 0.12*q2 + 0.04*q1)*(1 + 0.45*q5*{1 if i % 2 == 0 else -1});
            v = value1*amp*3 + 0.05*sin(sample*9 + time*1.3 + {i});
            px = s*0.8; py = v;
            x = 0.5 + px*cos(an) - py*sin(an);
            y = 0.5 + px*sin(an) + py*cos(an);
            r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.8;
        """))
    p.warp = """
shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv).xyz;
    ret = (c*0.88 + b*0.10)*0.975 - 0.003;
}
"""
    p.comp = comp_brillo(0.45, 0.72, 0.45)
    return p


# ---------------------------------------------------------------- 8. flor infinita
def flor():
    """Fractal por funciones iteradas en el feedback: tres copias reducidas y giradas de
    la imagen previa (rosa, oro, verde) forman una flor recursiva que se abre y cierra a
    dos tiempos; una ola circular fina la alimenta."""
    p = nuevo("Eco Infinito")
    p.frame = sincronia() + """
        zoom = 1; rot = 0;
        q11 = time*0.15 + q4*0.4 + 0.25*q5;
        q12 = 1.40 - 0.15*q1;
        q13 = 0.36 + 0.07*q5;
    """
    p.olas.append(Ola(samples=128, grueso=True, aditiva=True, por_punto="""
        t = sample*6.2832;
        rr = 0.16 + value1*0.05 + 0.05*q1;
        x = 0.5 + rr*cos(t); y = 0.5 + rr*sin(t);
        r = 1; g = 0.95; b = 0.85; a = 1;
    """))
    copias = []
    for j, col in enumerate((ROSA, ORO, VERDE)):
        copias.append(f"""
    float a{j} = q11 + {j*2.0944:.4f};
    float2 o{j} = float2(cos(a{j}), sin(a{j}))*q13;
    float2 e{j} = d - o{j};
    float2 u{j} = float2(e{j}.x*ca - e{j}.y*sa, e{j}.x*sa + e{j}.y*ca)*q12;
    u{j} = u{j}*float2(texsize.y/texsize.x, 1.0) + 0.5;
    float m{j} = step(abs(u{j}.x - 0.5), 0.5)*step(abs(u{j}.y - 0.5), 0.5);
    c = max(c, tex2D(sampler_main, u{j}).xyz*m{j}*lerp(float3(1.0, 1.0, 1.0), {f3(col)}, 0.6));""")
    p.warp = f"""
shader_body
{{
    float2 d = (uv - 0.5)*{ASP};
    float ca = cos(q11*0.7);
    float sa = sin(q11*0.7);
    float3 c = tex2D(sampler_main, uv).xyz*0.72;{''.join(copias)}
    ret = c*0.975 - 0.002;
}}
"""
    p.comp = comp_brillo(0.5, 0.72, 0.5)
    return p


TODOS = [rosa, pliegue, zapateado, estallido, marea, tunel, oleaje, flor]

if __name__ == "__main__":
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in TODOS:
        print(fn().guardar(CARPETA))
