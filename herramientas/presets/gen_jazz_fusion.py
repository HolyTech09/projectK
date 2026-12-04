"""Genera los presets projectK de Jazz Fusion.

Uso: python gen_jazz_fusion.py   -> regenera todo en presets_projectK/Jazz Fusion

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (violeta, verde electrico,
naranja), en un movimiento virtuoso y nervioso, y en los cambios de metrica: q6 cuenta golpes de
bajo y el patron alterna entre 7/8 (2+2+3) y 5/4 (3+2); el sentido o la forma cambia en cada
grupo. graves (q1) -> escala/zoom/brillo; medios (q2) -> giro/forma; agudos (q3) -> chispas.

Las 8 tecnicas:
1. Caleidoscopio Modal   - caleidoscopio de 6 gajos que pliega el feedback de curvas lissajous.
2. Tunel Asimetrico      - tunel de anillos poligonales con zoom por pixel y giro que cambia de metrica.
3. Moire Electrico       - interferencia de dos familias de anillos concentricos que se desplazan.
4. Espirografo Impar     - hipotrocoides cuyo numero de lazos cambia con cada grupo de la metrica.
5. Plasma Cromatico      - plasma con deformacion de dominio en violeta/verde/naranja.
6. Poligonos en Fuga     - figuras que mutan de lados con estelas en feedback giratorio.
7. Vortices en Contratiempo - dos vortices que arrastran chispas en espirales enlazadas.
8. Rejilla Elastica      - malla de lineas deformada por ondas radiales (warp por pixel).

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R*q19; en figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Jazz Fusion")
GENERO = "Jazz Fusion"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.12, umbral=1.22):
    """Bloque per_frame comun: q1/q2/q3 envolventes, q6 contador, q7 ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. dt = 60/fps."""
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


def metrica():
    """Cambio de metrica: ciclos de 12 golpes = 7/8 (2+2+3) seguido de 5/4 (3+2).
    Deja 'grupo' (indice de grupo 0..3), 'obj' (+1/-1 alternado por grupo) y 'sent' suavizado."""
    return """
    f12 = cuenta % 12;
    grupo = if(below(f12, 2), 0, if(below(f12, 4), 1, if(below(f12, 7), 2, if(below(f12, 10), 3, 4))));
    obj = if(grupo % 2, -1, 1);
    sent = sent + (obj - sent)*min(0.2*dt, 1);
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
def caleidoscopio_modal():
    p = nuevo("Caleidoscopio Modal")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt*sent;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.005 + 0.02*q3)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.01 + 0.05*q1; rot = 0.01*sent;
    """
    p.pixel = "rot = rot + 0.02*sin(rad*5 - q4);"
    curva = """
    t = sample*6.2832;
    s = 0.3 + 0.1*q1 + 0.03*value1;
    x = 0.5 + s*sin(t*{a} + q4)*q19;
    y = 0.5 + s*sin(t*{b} + q5)*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.8;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False,
                      por_punto=curva.format(a="3", b="2", r="0.6", g="0.15", bb="1")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False,
                      por_punto=curva.format(a="5", b="4", r="0.2", g="1", bb="0.3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 u = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.3, 0.1, 0.35);
    c += float3(0.02, 0.0, 0.03);
""" + final(1.4) + "\n}"
    return p


def tunel_asimetrico():
    p = nuevo("Tunel Asimetrico")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    q10 = sent;
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q11 = 3 + grupo;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.06*q1 - 0.03*rad;
    rot = (0.05 + 0.08*q2)*q10*(1 - rad);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=True, por_punto="""
    k = int(sample*3);
    t = (sample*3 - k)*6.2832;
    n = q11;
    rr = 0.08 + 0.07*k + 0.04*q1 + 0.025*cos(t*n + q4) + value1*0.015;
    x = 0.5 + rr*cos(t + q4*(1 - k))*q19;
    y = 0.5 + rr*sin(t + q4*(1 - k))*q19;
    r = if(equal(k,1), 1, 0.55 + 0.4*q3); g = if(equal(k,1), 0.5, if(k, 0.15, 1)); b = if(equal(k,1), 0.05, if(k, 1, 0.3)); a = 0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.97, 0.99) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
    c += float3(0.02, 0.0, 0.03);
""" + final(1.4) + "\n}"
    return p


def moire_electrico():
    p = nuevo("Moire Electrico")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb; q10 = sent;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.6; b = 0.1; a = q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(0.25*sin(q4), 0.15*cos(q4*1.3));
    float r1 = length(d - o);
    float r2 = length(d + o);
    float a1 = sin(r1*60.0 - q5*2.0);
    float a2 = sin(r2*60.0 + q5*1.5*q10);
    float m = a1*a2;
    float3 v = float3(0.55, 0.1, 0.9);
    float3 g = float3(0.15, 1.0, 0.25);
    float3 c = lerp(v, g, saturate(m*0.5 + 0.5))*(0.35 + 0.5*abs(m));
    c *= 0.6 + 0.5*q1;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def espirografo_impar():
    p = nuevo("Espirografo Impar")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    objn = 3 + 2*grupo;
    nk = nk + (objn - nk)*min(0.1*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1; rot = 0.006*sent;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*{v};
    k = q10 + {dk};
    dd = 0.7 + 0.2*q3;
    px = cos(t) + dd*cos(t*k + q4*{s});
    py = sin(t) - dd*sin(t*k + q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18*1.3;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.6 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False,
                      por_punto=epi.format(v="2", s="1", dk="0.5", r="1", g="0.5", b="0.05")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False,
                      por_punto=epi.format(v="1", s="-1", dk="1.0", r="0.6", g="0.1", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.97, 0.98) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.05, 0.12, 0.04);
    c += float3(0.015, 0.0, 0.025);
""" + final(1.2) + "\n}"
    return p


def plasma_cromatico():
    p = nuevo("Plasma Cromatico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt*(0.7 + 0.3*sent);
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*q18*1.4;
    y = 0.5 + (0.3*sin(t*4 - q4) + value1*0.06)*q19;
    r = 1; g = 0.55; b = 0.1; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.99).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d + 0.15*float2(sin(d.y*5.0 + q4), cos(d.x*4.0 - q4*0.7));
    float v = sin(w.x*8.0 + q4) + sin(w.y*7.0 - q5*0.6) + sin(length(w)*12.0 - q5);
    float s1 = 0.5 + 0.5*sin(v*1.3);
    float s2 = 0.5 + 0.5*sin(v*1.3 + 2.1);
    float3 c = float3(0.55, 0.08, 0.85)*s1 + float3(0.1, 0.9, 0.2)*s2*s1*0.8
             + float3(1.0, 0.45, 0.0)*pow(abs(sin(v*2.5)), 12.0)*(0.4 + q3);
    c *= 0.4 + 0.3*q1;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def poligonos_en_fuga():
    p = nuevo("Poligonos en Fuga")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    fa = fa + (0.01 + 0.06*q2)*dt*sent;
    {acota("fa", DOSPI*10)}
    q4 = fa; q10 = grupo;
    zoom = 1.025 + 0.05*q1; rot = 0.02*sent + 0.03*q2*sent;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*3 + q4);"
    p.figuras.append(Figura(lados=5, instancias=3, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    sides = 3 + q10 + instance;
    ang = q4*(1 + instance*0.5);
    rad = (0.08 + 0.05*instance)*(1 + 0.6*q1);
    x = 0.5; y = 0.5;
    border_r = if(equal(instance, 0), 0.6, if(equal(instance, 1), 0.2, 1));
    border_g = if(equal(instance, 0), 0.1, if(equal(instance, 1), 1, 0.5));
    border_b = if(equal(instance, 0), 1, if(equal(instance, 1), 0.3, 0.05));
    border_a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.25 + 0.1*value1;
    x = 0.5 + rr*cos(t*7 - q4)*q19;
    y = 0.5 + rr*sin(t*7 - q4)*q19;
    r = 1; g = 0.8; b = 0.3; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.97, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.2, 0.35);
    c += float3(0.02, 0.0, 0.03);
""" + final(1.3) + "\n}"
    return p


def vortices_en_contratiempo():
    p = nuevo("Vortices en Contratiempo")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    orb = orb + (0.005 + 0.03*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;  q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;  q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = (0.005 + 0.006*q1 + 0.002*q2)*sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.005 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.6, 0.2); g = if(k % 2, 0.1, 1); b = if(k % 2, 1, 0.3) - 0.3*q3;
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.975) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c += float3(1.0, 0.45, 0.0)*GetBlur2(uv).g*q3*0.6 + float3(0.03, 0.0, 0.04);
""" + final(1.5) + "\n}"
    return p


def rejilla_elastica():
    p = nuevo("Rejilla Elastica")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + metrica() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt*sent;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.pixel = "rot = 0.01*sin(rad*8 - q5);"
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float2 w = d*(1.0 + 0.12*sin(r*14.0 - q5*2.0)*(0.5 + q1));
    float ca = cos(q4*0.3);
    float sa = sin(q4*0.3);
    w = float2(w.x*ca - w.y*sa, w.x*sa + w.y*ca);
    float gx = pow(abs(sin(w.x*18.0 + 0.6*sin(w.y*5.0 + q4))), 14.0);
    float gy = pow(abs(sin(w.y*18.0 + 0.6*sin(w.x*5.0 - q4))), 14.0);
    float3 c = float3(0.6, 0.15, 1.0)*gx + float3(0.15, 1.0, 0.3)*gy
             + float3(1.0, 0.5, 0.05)*gx*gy*(1.0 + 2.0*q3);
    c *= 0.6 + 0.4*q1;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
""" + final(1.3) + "\n}"
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.3; g = 1; b = 0.4; a = 0.3 + 0.6*q3;
    """))
    return p


PRESETS = [caleidoscopio_modal, tunel_asimetrico, moire_electrico, espirografo_impar,
           plasma_cromatico, poligonos_en_fuga, vortices_en_contratiempo, rejilla_elastica]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
