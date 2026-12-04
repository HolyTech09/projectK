"""Genera los presets projectK de Chiptune (8 bits, musica de consola, arpegios rapidos).

Uso: python gen_chiptune.py   -> regenera todo en presets_projectK/Chiptune

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta limitada de 4 colores saturados (cian, magenta, amarillo, verde),
en el pixelado/posterizado y en el arpegio: q5 salta de nota (0..3) muchas veces por segundo y
cambia color, numero de lobulos o frecuencia de onda.
- graves (q1) -> pulso de zoom/escala/brillo; medios (q2) -> giro y forma; agudos (q3) -> chispas.

Tecnicas (una por preset):
1. Tunel Cuantizado: tunel de zoom por pixel con anillo de onda cuadrada, imagen pixelada.
2. Ondas Cuadradas: trenes de onda cuadrada con estelas que se abren y espejo vertical.
3. Plasma de Bloques: plasma de interferencia calculado en bloques y paleta de 4 colores.
4. Arpegio Espiral: espirografo cuyo numero de lobulos salta con cada nota del arpegio.
5. Moire Binario: dos rejillas binarias giratorias que se cruzan (XOR) formando moire.
6. Caleidoscopio 8 Bits: feedback giratorio de chispas cuadradas plegado en 6 sectores.
7. Remolino Escalonado: anillos concentricos que giran en sentidos alternos, a saltos.
8. Chispas Tramadas: campo de flujo de chispas con tramado ordenado (dithering) de 4 tonos.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R*q19; q18 ensancha en 16:9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Chiptune")
GENERO = "Chiptune"
DOSPI = 6.2832


def ritmo(kb=0.76, km=0.80, kt=0.66, refr=0.10, umbral=1.2):
    """Bloque per_frame comun: q1/q2/q3 graves/medios/agudos con caida, q6 golpes, q7 envolvente
    del golpe, q8/q9/q19 aspecto, q18 ancho. Arpegio: q5 nota 0..3 (rapida), q11..q13 color RGB
    de la nota, q16 deriva lenta de paleta."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    ar = ar + (0.13 + 0.12*q3)*dt + golpe;
    ar = ar - int(ar/240)*240;
    n = int(ar) % 4;
    q5 = n;
    q11 = if(equal(n,0), 0, if(equal(n,3), 0.15, 1));
    q12 = if(equal(n,1), 0.1, if(equal(n,0), 0.9, if(equal(n,2), 0.95, 1)));
    q13 = if(equal(n,0), 1, if(equal(n,1), 0.9, if(equal(n,2), 0.1, 0.25)));
    pd = pd + 0.0015*dt*(1 + q2);
    pd = pd - int(pd);
    q16 = pd;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def pal(v, expr):
    """HLSL: float3 {v} = color de la paleta de 4 (cian, magenta, amarillo, verde) segun expr."""
    return f"""    float {v}k = frac({expr})*4.0;
    float3 {v} = float3(0.0, 0.9, 1.0)*step({v}k, 1.0)
        + float3(1.0, 0.1, 0.9)*step(1.0, {v}k)*step({v}k, 2.0)
        + float3(1.0, 0.95, 0.1)*step(2.0, {v}k)*step({v}k, 3.0)
        + float3(0.15, 1.0, 0.25)*step(3.0, {v}k);
"""


def pixel(filas):
    """HLSL: float2 pu = uv pixelado en bloques cuadrados (filas bloques de alto)."""
    return f"""    float2 nb = float2({filas:.1f}*texsize.x*texsize.w, {filas:.1f});
    float2 pu = (floor(uv*nb) + 0.5)/nb;
"""


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


COLOR_NOTA = "r = q11; g = q12; b = q13;"


# ---------------------------------------------------------------------------
def tunel_cuantizado():
    p = nuevo("Tunel Cuantizado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.09*q1 - 0.04*rad;
    rot = 0.03 + 0.07*q2;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    sq = min(max(sin(t*8 + q4*3)*8, -1), 1);
    rr = 0.13 + 0.05*q1 + 0.035*sq + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    {COLOR_NOTA} a = 0.9;
    """))
    p.olas.append(Ola(samples=64, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.25*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.25;
    r = 1; g = 0.95; b = 0.1; a = min(q3*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.008;
}"""
    p.comp = "shader_body\n{\n" + pixel(54) + """    float3 c = tex2D(sampler_main, pu).xyz;
    c = floor(c*3.0 + 0.35)/3.0;
""" + final(1.3) + "\n}"
    return p


def ondas_cuadradas():
    p = nuevo("Ondas Cuadradas")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.08*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3 + q5*2;
    zoom = 1.0;
    """
    p.pixel = """
    dy = (0.004 + 0.012*q1)*if(above(y, 0.5), 1, -1)*min(abs(y - 0.5)*12, 1);
    dx = 0.003*sin(y*20 + q4);
    """
    onda = """
    sq = min(max(sin(sample*6.2832*{f} + q4*{s})*10, -1), 1);
    x = sample;
    y = 0.5 + (0.05 + 0.06*q1)*sq*q19 + value1*0.02;
    r = {r}; g = {g}; b = {b}; a = 0.85;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=onda.format(f="q10", s="1", r="0", g="0.9", b="1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=onda.format(f="(q10*0.5 + 1)", s="-1.3", r="1", g="0.1", b="0.9")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = float3(c.r*0.93 + c.g*0.03, c.g*0.95, c.b*0.94 + c.r*0.03) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.3, 0.3);
""" + final(1.4) + "\n}"
    return p


def plasma_de_bloques():
    p = nuevo("Plasma de Bloques")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q10 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 0.3; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.85 - 0.01;
}"""
    p.comp = "shader_body\n{\n" + pixel(36) + """    float2 d = (pu - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 - q4*0.8) + sin(length(d)*14.0 - q10*2.0)
            + sin((d.x - d.y)*5.0 + q4*1.4);
    float m = pow(abs(sin(v*1.7)), 3.0);
""" + pal("col", "v*0.18 + q16") + """    float3 c = col*m*(0.35 + 0.45*min(q1, 1.0)) + tex2D(sampler_main, pu).xyz;
""" + final(1.3) + "\n}"
    return p


def arpegio_espiral():
    p = nuevo("Arpegio Espiral")
    p.base.update(decay=0.92, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3 + q5;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    dd = 0.7 + 0.2*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*q10 + q4);
    py = sin(t) - dd*sin(t*q10 + q4);
    sc = (0.42 + 0.07*q1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18;
    y = 0.5 + py*sc*q19;
    {COLOR_NOTA} a = 0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.96 - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.6 + GetBlur2(uv)*0.3;
    c = floor(c*4.0 + 0.3)/4.0;
""" + final(1.3) + "\n}"
    return p


def moire_binario():
    p = nuevo("Moire Binario")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.004 + 0.02*q2)*dt;
    {acota("ga", DOSPI*10)}
    q4 = ga;
    q10 = 14 + 4*q1;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=120, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.15; g = 1; b = 0.25; a = min(q3*1.4, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.8 - 0.01;
}"""
    p.comp = "shader_body\n{\n" + pixel(90) + """    float2 d = (pu - 0.5)/aspect.yx;
    float c1 = cos(q4);
    float s1 = sin(q4);
    float a1 = d.x*c1 - d.y*s1;
    float a2 = d.x*s1 + d.y*c1;
    float g1 = step(0.5, frac(a1*q10));
    float g2 = step(0.5, frac((d.x*cos(-q4*1.3) - d.y*sin(-q4*1.3))*(q10*1.08)));
    float g3 = step(0.5, frac(length(d)*q10*0.9 - q4*2.0));
    float m = abs(g1 - g2)*(0.6 + 0.4*g3);
""" + pal("col", "a2*0.6 + q16") + """    float3 c = col*m*0.55 + tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def caleidoscopio_8bits():
    p = nuevo("Caleidoscopio 8 Bits")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gk = gk + (0.003 + 0.02*q2)*dt;
    {acota("gk", DOSPI*10)}
    q4 = gk;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.02 + 0.04*q1 - 0.02*rad;
    rot = 0.02 + 0.05*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto=f"""
    k = int(sample*9);
    x = 0.5 + (0.08 + 0.32*rand(1000)*0.001)*cos(k*0.698 + q4*3)*q19;
    y = 0.5 + (0.08 + 0.32*rand(1000)*0.001)*sin(k*0.698 + q4*3)*q19;
    {COLOR_NOTA} a = 0.6 + 0.4*min(q1 + q3, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.985 - 0.003;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float sec = 1.0472;
    a = abs(frac(a/sec + 0.5) - 0.5)*sec;
    r = r*0.8;
    float2 u2 = 0.5 + r*float2(cos(a), sin(a))*aspect.yx;
    float2 nb = float2(60.0*texsize.x*texsize.w, 60.0);
    u2 = (floor(u2*nb) + 0.5)/nb;
    float3 c = tex2D(sampler_main, u2).xyz*1.3 + GetBlur1(u2)*0.6 + GetBlur2(u2)*0.3;
""" + final(1.6) + "\n}"
    return p


def remolino_escalonado():
    p = nuevo("Remolino Escalonado")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = 0.03 + 0.08*q2 + 0.03*q1;
    zoom = 1.0;
    """
    p.pixel = """
    k = int(rad*9);
    rot = q10*if(k % 2, 1, -1)*(0.6 + 0.4*sin(k*1.7 + q4));
    zoom = 1.004 + 0.03*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.02 + u*0.5;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 1; b = 1; a = (0.35 + 0.5*min(q1, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.96 - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float3 c0 = tex2D(sampler_main, uv).xyz;
    float l = dot(c0, float3(0.33, 0.34, 0.33));
    l = floor(l*4.0 + 0.4)/4.0;
""" + pal("col", "floor(length(d)*10.0)*0.25 + q16") + """    float3 c = col*(l*1.4 + 0.06) + GetBlur1(uv)*float3(0.25, 0.45, 0.5) + GetBlur2(uv)*0.2;
""" + final(1.3) + "\n}"
    return p


def chispas_tramadas():
    p = nuevo("Chispas Tramadas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2 + 0.04*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = 0.005 + 0.006*q3 + 0.004*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.7;
    dx = q10*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4*1.5));
    dy = q10*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q4*1.2));
    zoom = 1.0 + 0.03*q1*(0.5 - rad);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 1; a = 0.45 + 0.45*min(q1 + q3, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.982 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.5;
    float l = saturate(dot(c0, float3(0.33, 0.34, 0.33))*1.6);
    float2 ip = floor(uv*texsize.xy*0.5);
    float th = frac(ip.x*0.5)*0.5 + frac(ip.y*0.5)*0.25 + 0.1;
    float lv = floor(l*4.0);
    float on = step(th, l*4.0 - lv);
    float nivel = saturate((lv + on)/4.0);
""" + pal("col", "nivel*0.75 + q16") + """    float3 c = col*nivel*1.2;
""" + final(1.3) + "\n}"
    return p


PRESETS = [tunel_cuantizado, ondas_cuadradas, plasma_de_bloques, arpegio_espiral,
           moire_binario, caleidoscopio_8bits, remolino_escalonado, chispas_tramadas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
