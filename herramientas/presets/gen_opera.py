"""Genera los presets projectK de Opera.

Uso: python gen_opera.py   -> regenera todo en presets_projectK/Opera

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetria, espirografos, plasma, moire,
tuneles). El genero se nota en la paleta (rojo profundo, dorado, negro), en el movimiento
dramatico y en el ritmo: graves (q1) pulso/zoom/brillo, medios (q2) giro/forma y una envolvente
lenta de medios (q21) que crece cuando la voz se eleva; q20 es el crescendo (sube rapido con la
energia, cae muy despacio). Agudos (q3) solo destellos finos.

Tecnicas:
1. Aria Ascendente      - curvas en espejo cuadruple con estelas que suben.
2. Abismo Carmesi       - tunel infinito con anillos que nacen en el centro.
3. Plasma Dramatico     - plasma de interferencia en el comp sobre feedback.
4. Espiral Coloratura   - espirografo (hipotrocoide) que se abre con los medios.
5. Eco Infinito         - recursion IFS de tres copias en el warp.
6. Moire Dorado         - dos familias de anillos concentricos que interfieren.
7. Vortice Lirico       - campo de flujo con chispas arrastradas por dos vortices.
8. Caleidoscopio Sombrio - pliegue polar de seis gajos sobre un remolino de feedback.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Opera")
GENERO = "Opera"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.92, kt=0.78, umbral=1.22):
    """per_frame comun. q1 graves, q2 medios, q3 agudos (con caida), q7 ultimo golpe,
    q20 crescendo (caida lenta), q21 voz que crece (medios suavizados), q8/q9/q18/q19 aspecto."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + 0.2);
    tg = if(golpe, time, tg);
    vg = if(golpe, 1, vg*pow({kb}, dt));
    en = min((bass_att + mid_att)*0.5, 2);
    cr = if(above(en, cr), cr + (en - cr)*min(0.08*dt, 1), cr*pow(0.995, dt));
    vz = vz + (min(mid_att, 2) - vz)*min(0.02*dt, 1);
    q1 = vb; q2 = vm; q3 = vt; q7 = vg;
    q20 = min(max(cr - 0.6, 0), 1);
    q21 = min(max(vz - 0.7, 0), 1);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0) + 0.15*q20;
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


WARP_SIMPLE = """shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3({a}) - {b};
}}"""


# ---------------------------------------------------------------------------
def aria_ascendente():
    p = nuevo("Aria Ascendente")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.006 + 0.04*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.01 + 0.08*q1;
    """
    p.pixel = """
    dy = -0.004 - 0.008*q21 - 0.004*q1;
    dx = 0.01*sin(y*8 + q4)*(x - 0.5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t - q4*0.5);
    w = sin(t*{c} - q4*0.7)*(0.6 + 0.4*q21);
    s = 0.8 + 0.35*q1 + 0.2*q20;
    x = 0.5 + u*0.7*q18*s*q19;
    y = 0.45 + w*0.35*s*q19;
    r = {r}; g = {g} + 0.25*q3; b = {b};
    a = 0.85;
    """
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", c="3", r="1", g="0.05", b="0.08")))
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", c="2", r="1", g="0.7", b="0.2")))
    p.warp = WARP_SIMPLE.format(a="0.96, 0.8, 0.7", b="0.02")
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(0.5 + abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.4, 0.1, 0.05);
""" + final(1.3, 0.55) + "\n}"
    return p


def abismo_carmesi():
    p = nuevo("Abismo Carmesi")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.08*q1 + 0.03*q20 - 0.02*rad;
    rot = (0.02 + 0.06*q2 + 0.04*q21)*(1 - rad);
    """
    p.olas.append(Ola(samples=256, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q1 + value1*0.02 + 0.01*sin(t*6 + q4*3);
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 1; g = 0.15 + 0.6*q7; b = 0.05 + 0.15*q3; a = 0.9;
    """))
    p.warp = WARP_SIMPLE.format(a="0.98, 0.9, 0.82", b="0.008")
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.08, 0.03);
""" + final(1.3) + "\n}"
    return p


def plasma_dramatico():
    p = nuevo("Plasma Dramatico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=200, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*3 - q4) + value1*0.06)*q19;
    r = 1; g = 0.8; b = 0.3; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.985).xyz;
    ret = c*float3(0.92, 0.8, 0.7) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(r*12.0 - q5*2.0);
    float fino = pow(abs(sin(v*1.8)), 8.0);
    float suave = 0.5 + 0.5*sin(v + q4*0.4);
    float3 pal = lerp(float3(0.55, 0.0, 0.03), float3(1.0, 0.7, 0.15), suave*suave);
    float3 c = pal*(0.08 + 0.75*fino*(0.6 + 0.5*q1 + 0.4*q20 + 0.3*q3));
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.75, 0.4);
""" + final(1.2) + "\n}"
    return p


def espiral_coloratura():
    p = nuevo("Espiral Coloratura")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3.0 + 3.0*q21 + 0.25*sin(time*0.1);
    zoom = 1.0 + 0.035*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.04*q20)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.75", b="0.2")))
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.95", g="0.05", b="0.08")))
    p.warp = WARP_SIMPLE.format(a="0.97, 0.88, 0.8", b="0.006")
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.12, 0.03, 0.0);
""" + final(1.1) + "\n}"
    return p


def eco_infinito():
    p = nuevo("Eco Infinito")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.008*q21)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.19);
    q5 = 1.95 - 0.25*q1 - 0.1*q20;
    dd = 0.24 + 0.04*sin(time*0.13);
    q10 = dd*cos(orb);          q11 = dd*sin(orb);
    q12 = dd*cos(orb + 2.094);  q13 = dd*sin(orb + 2.094);
    q14 = dd*cos(orb + 4.189);  q15 = dd*sin(orb + 4.189);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=300, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 1; g = 0.7 + 0.2*q3; b = 0.2; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 d3 = (p - float2(q14, q15))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.8, 0.5);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.3, 0.2));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.9, 0.6));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv) + GetBlur2(uv)*float3(0.5, 0.08, 0.02);
    c = float3(c.r, c.g*0.75, c.b*0.5) + float3(0.06, 0.0, 0.0);
""" + final(1.8) + "\n}"
    return p


def moire_dorado():
    p = nuevo("Moire Dorado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=160, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.6; a = 0.5*q3;
    """))
    p.warp = WARP_SIMPLE.format(a="0.9, 0.85, 0.8", b="0.01")
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(0.18*cos(q4), 0.12*sin(q4*1.3))*(1.0 + q21);
    float r1 = length(d - o);
    float r2 = length(d + o);
    float a1 = sin(r1*(60.0 + 20.0*q20) - q5*2.0);
    float a2 = sin(r2*(60.0 + 20.0*q20) - q5*2.0);
    float m = 0.5 + 0.5*a1*a2;
    m = m*m;
    float vig = saturate(1.2 - length(d)*1.4);
    float3 c = lerp(float3(0.5, 0.0, 0.02), float3(1.0, 0.72, 0.2), m)*m*vig*(0.6 + 0.7*q1);
    c += float3(0.18, 0.0, 0.01)*vig*(1.0 - m);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def vortice_lirico():
    p = nuevo("Vortice Lirico")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;    q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;    q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.005*q1 + 0.004*q21;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2);
    zoom = 1.004 + 0.03*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=512, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.08, 0.65) + 0.2*q7; b = if(k % 2, 0.05, 0.15);
    a = (0.25 + 0.75*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = WARP_SIMPLE.format(a="0.965, 0.9, 0.85", b="0.008")
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c = float3(c.r, c.g*0.85, c.b*0.6) + float3(0.06, 0.0, 0.0);
    c *= 0.6 + 1.2*min(q1, 1.0);
""" + final(2.0, 0.2) + "\n}"
    return p


def caleidoscopio_sombrio():
    p = nuevo("Caleidoscopio Sombrio")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2 + 0.01*q21)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.015 + 0.05*q1 - 0.02*rad;
    rot = 0.01 + 0.03*q2;
    dx = 0.004*sin(y*10 + q4*3);
    """
    p.olas.append(Ola(samples=300, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.08*sin(t*5 + q4*2) + 0.05*q1 + value1*0.06;
    x = 0.5 + rr*cos(t)*q19*1.4;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.1 + 0.6*q3; b = 0.05; a = 0.8;
    """))
    p.olas.append(Ola(samples=120, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    r = 1; g = 0.8; b = 0.3; a = 0.3 + 0.6*q3;
    """))
    p.warp = WARP_SIMPLE.format(a="0.97, 0.88, 0.8", b="0.008")
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float s = 1.0472;
    a = abs(a - s*floor(a/s + 0.5));
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.3, 0.08, 0.02);
""" + final(1.4) + "\n}"
    return p


PRESETS = [aria_ascendente, abismo_carmesi, plasma_dramatico, espiral_coloratura,
           eco_infinito, moire_dorado, vortice_lirico, caleidoscopio_sombrio]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
