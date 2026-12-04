"""Genera los presets projectK de Soca (soca, calypso rapido, power soca, carnaval).

Uso: python gen_soca.py   -> regenera todo en presets_projectK/Soca

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, plasma, moire).
El genero se nota en la paleta de carnaval (rojo, naranja, amarillo y turquesa), en el
movimiento muy rapido y festivo con energia constante, y en explosiones de color con el bajo.
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> chispas.

Las 8 tecnicas:
1. Caleidoscopio Encendido: caleidoscopio de 6 gajos sobre feedback que gira.
2. Tunel Febril: tunel por zoom radial con anillos que nacen en el centro.
3. Espirografo Festivo: dos epitrocoides con estelas y eco de video en espejo.
4. Plasma Tropical: plasma de interferencia senoidal en el shader comp.
5. Moire de Calor: dos familias de anillos concentricos desplazados que interfieren.
6. Vortice Solar: remolino de feedback que enrosca chispas sembradas.
7. Estallido de Color: rafagas radiales de puntos que explotan con cada golpe.
8. Orbitas Multiples: poligonos instanciados en orbita que dejan estelas giratorias.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Soca")
GENERO = "Soca"
DOSPI = 6.2832


def ritmo(kb=0.78, km=0.82, kt=0.70, refr=0.11, umbral=1.2):
    """Bloque per_frame comun (soca: caidas muy rapidas, tempo alto).
    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho."""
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


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# paleta de carnaval en funcion de una fase h (0..1): rojo -> naranja -> amarillo -> turquesa
PAL = "float3(0.55 + 0.45*cos(6.2832*({h})), 0.45 + 0.4*cos(6.2832*({h} - 0.22)), 0.3 + 0.35*cos(6.2832*({h} - 0.6)))"


# ---------------------------------------------------------------------------
def caleidoscopio_encendido():
    p = nuevo("Caleidoscopio Encendido")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.02 + 0.08*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.06*q1;
    rot = 0.02 + 0.05*q2;
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*sin(t*5 + q4*2) + 0.08*q1 + value1*0.05;
    x = 0.5 + rr*cos(t + q4)*q19*1.6;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.5 + 0.4*sin(t*2 + q4); b = 0.15 + 0.6*q3; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.32 + value2*0.1;
    x = 0.5 + rr*cos(t*3 - q4)*q19*1.5;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 0.1; g = 0.9; b = 0.8; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.92, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a = atan2(d.y, d.x) + q4*0.3;
    float r = length(d);
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*0.3;
""" + final(1.4) + "\n}"
    return p


def tunel_febril():
    p = nuevo("Tunel Febril")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.03 + 0.1*q2)*dt;
    {acota("fa", DOSPI*10)}
    hu = hu + (0.004 + 0.02*q1)*dt;
    {acota("hu", 1)}
    q4 = fa; q5 = hu;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.05 + 0.09*q1 - 0.03*rad;
    rot = (0.06 + 0.08*q2)*(1 - rad);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q1 + value1*0.02 + 0.01*sin(t*8 + q4*3);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    h = q5 + sample*0.25;
    r = 0.6 + 0.4*cos(6.2832*h); g = 0.5 + 0.4*cos(6.2832*(h - 0.22)); b = 0.35 + 0.4*cos(6.2832*(h - 0.6));
    a = 1;
    """))
    p.olas.append(Ola(samples=240, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.12;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.12;
    r = 1; g = 0.9; b = 0.4; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.95, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.15, 0.15);
""" + final(1.3) + "\n}"
    return p


def espirografo_festivo():
    p = nuevo("Espirografo Festivo")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 5, if(equal(k,1), 7, 3.5));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q10 = nk;
    fa = fa + (0.02 + 0.1*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.015 + 0.03*q2;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.2*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.42 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.55", b="0.05")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.1", g="0.85", b="0.75")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.93, 0.93) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*0.1;
    c += float3(0.03, 0.01, 0.0);
""" + final(1.2) + "\n}"
    return p


def plasma_tropical():
    p = nuevo("Plasma Tropical")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.03 + 0.08*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.04 + 0.25*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.03*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.95; b = 0.6; a = q3*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*8.0 + q4) + sin(d.y*10.0 - q4*1.2) + sin(r*14.0 - q5*2.0)
            + sin((d.x - d.y)*7.0 + q4*0.7);
    float h = 0.5 + 0.5*sin(v*0.9 + q4*0.4);
    float3 pal = """ + PAL.format(h="h") + """;
    float fino = pow(abs(sin(v*1.6)), 6.0);
    float3 c = pal*(0.18 + 0.55*fino*(0.8 + 0.6*q1)) + tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def moire_de_calor():
    p = nuevo("Moire de Calor")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.08*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.05 + 0.3*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.22*sin(fa*0.7);  q11 = 0.12*cos(fa*0.9);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*3;
    y = 0.5 + rr*sin(t*2 + q4)*q19*1.5;
    r = 0.2; g = 0.9; b = 0.8; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a = sin(r1*60.0 - q5*3.0);
    float b = sin(r2*60.0 + q5*2.0);
    float m = 0.5 + 0.5*a*b;
    float h = 0.5 + 0.5*sin(r1*4.0 - r2*3.0 + q4);
    float3 pal = """ + PAL.format(h="h") + """;
    float3 c = pal*m*(0.45 + 0.35*q1) + tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def vortice_solar():
    p = nuevo("Vortice Solar")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.01 + 0.04*q2)*dt;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    q16 = 0.006 + 0.008*q1 + 0.004*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - 0.5; ay = (y - 0.5); d1 = ax*ax + ay*ay + 0.01;
    dx = -q16*ay/d1*0.1;
    dy = q16*ax/d1*0.1;
    zoom = 0.995 + 0.04*q1 + 0.02*rad;
    rot = 0.01*sin(q4);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.03 + u*0.45 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    h = k*0.125 + q4*0.05;
    r = 0.6 + 0.4*cos(6.2832*h); g = 0.5 + 0.4*cos(6.2832*(h - 0.22)); b = 0.35 + 0.4*cos(6.2832*(h - 0.6));
    a = (0.4 + 0.6*min(q1 + q3, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c += float3(0.03, 0.01, 0.01);
""" + final(1.4) + "\n}"
    return p


def estallido_de_color():
    p = nuevo("Estallido de Color")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ex = ex + (0.03 + 0.12*q1 + 0.25*q7)*dt;
    ex = ex - int(ex);
    gi = gi + (0.02 + 0.06*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi; q5 = ex;
    zoom = 1.03 + 0.08*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = "zoom = zoom + 0.02*sin(ang*6 + q4*3)*rad;"
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*24);
    u = sample*24 - k;
    an = k*0.2618 + q4;
    rr = 0.04 + (u*0.25 + q5*0.25)*(0.7 + 0.6*q1);
    x = 0.5 + rr*cos(an)*q19*1.6;
    y = 0.5 + rr*sin(an)*q19;
    h = k*0.0417*2 + q5;
    r = 0.6 + 0.4*cos(6.2832*h); g = 0.5 + 0.4*cos(6.2832*(h - 0.22)); b = 0.35 + 0.4*cos(6.2832*(h - 0.6));
    a = 0.5 + 0.5*q7;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.85; b = 0.3; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.94, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4 + GetBlur2(uv)*0.15;
""" + final(1.3) + "\n}"
    return p


def orbitas_multiples():
    p = nuevo("Orbitas Multiples")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.02 + 0.08*q2)*dt;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    zoom = 1.01 + 0.05*q1;
    rot = -0.02 - 0.04*q2;
    """
    p.pixel = "rot = rot + 0.03*sin(rad*8 - q4*2);"
    p.figuras.append(Figura(lados=3, instancias=12, aditiva=True, rad=0.06, a=0.8, a2=0.2,
                            borde_a=0.6, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    rr = 0.28 + 0.06*sin(q4*3 + instance) + 0.06*q1;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    ang = an*2 + q4;
    rad = 0.04 + 0.04*q1;
    sides = 3 + (instance % 3);
    h = instance/num_inst + q4*0.05;
    r = 0.6 + 0.4*cos(6.2832*h); g = 0.5 + 0.4*cos(6.2832*(h - 0.22)); b = 0.35 + 0.4*cos(6.2832*(h - 0.6));
    r2 = r*0.3; g2 = g*0.3; b2 = b*0.3;
    border_r = 1; border_g = 0.9; border_b = 0.5; border_a = 0.3 + 0.7*q3;
    """))
    p.olas.append(Ola(samples=240, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*3 + q4)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*3 + q4)*sin(t)*q19*2;
    r = 0.1; g = 0.9; b = 0.8; a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.94, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.3) + "\n}"
    return p


PRESETS = [caleidoscopio_encendido, tunel_febril, espirografo_festivo, plasma_tropical,
           moire_de_calor, vortice_solar, estallido_de_color, orbitas_multiples]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
