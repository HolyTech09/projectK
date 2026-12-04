"""Genera los presets projectK de Bollywood (filmi, bhangra, pop indio).

Uso: python gen_bollywood.py   -> regenera todo en presets_projectK/Bollywood

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo. El genero se nota
en la paleta (magenta, azafran, dorado, verde pavo real), en mandalas abstractos de simetria
radial, en la tabla (agudos, q3) como patrones rapidos de chispas y en cuerdas que barren
(medios, q2, giran y barren las curvas). Graves (q1) -> pulso de escala/zoom/brillo.

Tecnicas:
1. Mandala de Azafran   - caleidoscopio polar de 8 gajos en el comp sobre feedback.
2. Barrido de Cuerdas   - curvas de rosa que barren el cuadro dejando estelas en abanico.
3. Tunel Dorado         - tunel de zoom con anillos concentricos que nacen con el bajo.
4. Moire Pavo Real      - interferencia de dos familias de anillos (moire) en el comp.
5. Chispas de Tabla     - particulas en orbitas rapidas arrastradas por un remolino.
6. Anillos Girantes     - poligonos instanciados en corona que giran en contrasentido.
7. Recursion Magenta    - IFS de cinco copias giradas en el warp (fractal radial).
8. Seda Liquida         - campo de flujo senoidal que arrastra luz en vetas.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bollywood")
GENERO = "Bollywood"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.88, kt=0.70, refr=0.12, umbral=1.22):
    """q1 graves, q2 medios, q3 agudos (con caida normalizada por fps), q6 cuenta de golpes,
    q7 envolvente del golpe, q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho."""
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
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def mandala_de_azafran():
    p = nuevo("Mandala de Azafran")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = "dx = 0.004*sin(y*12 + q4); dy = 0.004*cos(x*10 - q4);"
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.1*sin(t*3 + q4) + 0.06*q1 + value1*0.08;
    x = 0.5 + rr*cos(t + q4*0.5)*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.55 + 0.3*sin(t*2); b = 0.1 + 0.4*q3; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832*7;
    rr = 0.25 + 0.15*sin(sample*40 + q4*3);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.2; g = 1; b = 0.7; a = min(q3*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.86) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float s = 0.7854;
    a = a - s*floor(a/s);
    a = abs(a - s*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.45, 0.2, 0.1);
    c += float3(0.03, 0.01, 0.0);
""" + final(1.4) + "\n}"
    return p


def barrido_de_cuerdas():
    p = nuevo("Barrido de Cuerdas")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ba = ba + (0.008 + 0.06*q2)*dt;
    {acota("ba", DOSPI*10)}
    q4 = ba;
    q5 = 0.5*sin(ba*0.7);
    zoom = 1.01 + 0.04*q1;
    rot = 0.02*sin(ba*0.5) + 0.03*q2;
    """
    rosa = """
    t = sample*6.2832;
    k = {k};
    rr = (0.38 + 0.08*q1)*cos(t*k + q4*{s}) + value1*0.04;
    an = t + q5*{s};
    x = 0.5 + rr*cos(an)*q19*q18*1.2;
    y = 0.5 + rr*sin(an)*q19;
    r = {r}; g = {g}; b = {b} + 0.3*q3; a = 0.7;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.1,
                      por_punto=rosa.format(k="2.5", s="1", r="1", g="0.1", b="0.6")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.1,
                      por_punto=rosa.format(k="3.5", s="-1", r="0.05", g="0.8", b="0.6")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.15, 0.08, 0.02);
    c += float3(0.02, 0.005, 0.015);
""" + final(1.3) + "\n}"
    return p


def tunel_dorado():
    p = nuevo("Tunel Dorado")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.005 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.03*rad;
    rot = 0.03*sin(q4) + 0.04*q2;
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.02*sin(t*8 + q4*4) + 0.04*q7 + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.75 + 0.2*q7; b = 0.15; a = 0.6 + 0.4*q7;
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832*3 + q4*5;
    rr = 0.1 + 0.05*sin(sample*31);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.9; g = 0.1; b = 0.6; a = min(0.2 + q3*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.85) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.2, 0.08);
    c += float3(0.025, 0.012, 0.0);
""" + final(1.3) + "\n}"
    return p


def moire_pavo_real():
    p = nuevo("Moire Pavo Real")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.25*cos(fa*0.6); q11 = 0.15*sin(fa*0.9);
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.85; b = 0.3; a = min(q3*1.2, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float v = sin(r1*60.0 - q5*3.0) + sin(r2*60.0 + q5*2.0);
    float fino = saturate(v*0.5);
    float tono = 0.5 + 0.5*sin(r1*6.0 - r2*5.0 + q4);
    float3 pal = lerp(float3(0.0, 0.55, 0.45), float3(0.85, 0.05, 0.55), tono);
    float3 c = pal*(0.08 + 0.55*fino*(0.7 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.2) + "\n}"
    return p


def chispas_de_tabla():
    p = nuevo("Chispas de Tabla")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo(kt=0.62) + f"""
    ta = ta + (0.02 + 0.25*q3 + 0.03*q2)*dt;
    {acota("ta", DOSPI*20)}
    q4 = ta;
    q5 = 0.004 + 0.006*q2;
    zoom = 1.005 + 0.04*q1;
    """
    p.pixel = """
    rot = q5*4*(1 - rad);
    dx = 0.003*sin(y*8 + q4*0.3);
    dy = 0.003*cos(x*8 - q4*0.3);
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*12);
    u = sample*12 - k;
    an = u*6.2832 + q4*(1 + k*0.25)*if(k % 2, 1, -1);
    rr = 0.06 + k*0.03 + 0.03*q1;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 3, 0.5, 0.85); b = if(k % 3, 0.05, 0.3);
    a = 0.3 + 0.7*min(q3 + 0.3*q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.9, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.15, 0.4);
    c += float3(0.03, 0.0, 0.02);
""" + final(1.4) + "\n}"
    return p


def anillos_girantes():
    p = nuevo("Anillos Girantes")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.015 + 0.04*q1;
    rot = -0.01 - 0.02*q2;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*8 + q4);"
    p.figuras.append(Figura(lados=6, instancias=12, aditiva=True, rad=0.06, a=0.6, a2=0.0,
                            borde_a=0.8, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    x = 0.5 + 0.28*cos(an)*q8;
    y = 0.5 + 0.28*sin(an)*q9;
    rad = 0.04 + 0.03*q1;
    ang = -q4*2;
    r = 1; g = 0.1 + 0.5*(instance % 2); b = 0.55 - 0.45*(instance % 2); a = 0.5;
    r2 = 0.5; g2 = 0.0; b2 = 0.3; a2 = 0.0;
    border_r = 1; border_g = 0.85; border_b = 0.3; border_a = 0.4 + 0.6*min(q3, 1);
    """))
    p.figuras.append(Figura(lados=5, instancias=8, aditiva=True, rad=0.04, por_cuadro="""
    an = instance/num_inst*6.2832 - q4*1.5;
    x = 0.5 + 0.14*cos(an)*q8;
    y = 0.5 + 0.14*sin(an)*q9;
    rad = 0.03 + 0.02*q2;
    ang = q4*3;
    r = 0.0; g = 0.8; b = 0.6; a = 0.6;
    r2 = 0.0; g2 = 0.3; b2 = 0.3; a2 = 0.0;
    border_a = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.92, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.02, 0.005, 0.015);
""" + final(1.3) + "\n}"
    return p


def recursion_magenta():
    p = nuevo("Recursion Magenta")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    q5 = 2.4 - 0.3*q1;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*5)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*5)*sin(t)*q19*2;
    r = 1; g = 0.6 + 0.3*q3; b = 0.2; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float3 c = float3(0.0, 0.0, 0.0);
    float a0 = q4;
    float2 o = float2(cos(a0), sin(a0))*0.25;
    float2 d = (p - o)*q5;
    float ca = cos(a0); float sa = sin(a0);
    float2 u = 0.5 + float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    c = max(c, tex2D(sampler_main, u).xyz*float3(1.0, 0.3, 0.75)*step(abs(u.x - 0.5), 0.49)*step(abs(u.y - 0.5), 0.49));
    o = float2(cos(a0 + 1.2566), sin(a0 + 1.2566))*0.25;
    d = (p - o)*q5;
    u = 0.5 + float2(d.x*ca + d.y*sa, -d.x*sa + d.y*ca);
    c = max(c, tex2D(sampler_main, u).xyz*float3(1.0, 0.8, 0.3)*step(abs(u.x - 0.5), 0.49)*step(abs(u.y - 0.5), 0.49));
    o = float2(cos(a0 + 2.5133), sin(a0 + 2.5133))*0.25;
    d = (p - o)*q5;
    u = 0.5 + float2(d.x*sa - d.y*ca, d.x*ca + d.y*sa);
    c = max(c, tex2D(sampler_main, u).xyz*float3(0.3, 1.0, 0.8)*step(abs(u.x - 0.5), 0.49)*step(abs(u.y - 0.5), 0.49));
    o = float2(cos(a0 + 3.7699), sin(a0 + 3.7699))*0.25;
    d = (p - o)*q5;
    u = 0.5 + float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    c = max(c, tex2D(sampler_main, u).xyz*float3(1.0, 0.5, 0.9)*step(abs(u.x - 0.5), 0.49)*step(abs(u.y - 0.5), 0.49));
    o = float2(cos(a0 + 5.0265), sin(a0 + 5.0265))*0.25;
    d = (p - o)*q5;
    u = 0.5 + float2(d.x*ca + d.y*sa, -d.x*sa + d.y*ca);
    c = max(c, tex2D(sampler_main, u).xyz*float3(1.0, 0.9, 0.5)*step(abs(u.x - 0.5), 0.49)*step(abs(u.y - 0.5), 0.49));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv) + GetBlur2(uv)*float3(0.5, 0.1, 0.35);
    c += float3(0.06, 0.0, 0.04);
""" + final(1.7) + "\n}"
    return p


def seda_liquida():
    p = nuevo("Seda Liquida")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.006*q2 + 0.004*q1;
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.8 + 0.8*sin(x*3 + q4*0.5);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4*1.5));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*7 - q4*1.2));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.5; b = 0.4; a = 0.4 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.6; g = 1; b = 0.9; a = min(q3*1.4, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.982, 0.97, 0.975) - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.4);
    float t = 0.5 + 0.5*sin(l*5.0 + q4);
    float3 col = lerp(float3(0.9, 0.05, 0.55), float3(1.0, 0.6, 0.05), t)*l + float3(0.0, 0.6, 0.5)*c.g*0.6;
    c = col*1.5 + GetBlur1(uv)*float3(0.3, 0.1, 0.2);
""" + final(1.5) + "\n}"
    return p


PRESETS = [mandala_de_azafran, barrido_de_cuerdas, tunel_dorado, moire_pavo_real,
           chispas_de_tabla, anillos_girantes, recursion_magenta, seda_liquida]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
