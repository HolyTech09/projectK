"""Genera los presets projectK de New Age (ambient, meditacion, new age).

Uso: python gen_new_age.py   -> regenera todo en presets_projectK/New Age

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetria, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (turquesa, lavanda, blanco
perla), en el movimiento meditativo (respiraciones larguisimas, luz que fluye suave) y en el ritmo:
graves (q1) -> pulso de escala/brillo; medios (q2) -> giro y forma; agudos (q3) -> destellos finos.
Una respiracion lenta (q20, periodo ~16 s) mantiene vivo el cuadro en las partes sin bateria.

Tecnicas:
1. Respiracion Lavanda   - espejo Rorschach de dos curvas con estelas que suben.
2. Tunel de Perla        - tunel por zoom de feedback con anillos que respiran.
3. Marea Turquesa        - plasma de interferencia en el comp.
4. Espirografo Sereno    - hipotrocoides abiertos con eco de video invertido.
5. Moire Calmo           - moire de dos familias de anillos concentricos que se cruzan.
6. Caleidoscopio Lento   - pliegue angular (6 sectores) del feedback en el warp.
7. Flujo de Seda         - campo de flujo que arrastra chispas y teje hebras.
8. Eco Recursivo         - anillo de poligonos con feedback que gira y se aleja (recursion).

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R*q19 en ambos ejes; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "New Age")
GENERO = "New Age"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.9, kt=0.82):
    """Bloque per_frame comun (caidas lentas). q1 graves, q2 medios, q3 agudos, q20 respiracion
    lenta 0..1, q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho. dt = 60/fps."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    q1 = vb; q2 = vm; q3 = vt;
    resp = resp + 0.0065*dt;
    resp = resp - int(resp/6.2832)*6.2832;
    q20 = 0.5 + 0.5*sin(resp);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.3, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


TURQ = "0.25, 0.85, 0.80"
LAV = "0.72, 0.60, 0.98"
PERLA = "0.95, 0.93, 0.90"


# ---------------------------------------------------------------------------
def respiracion_lavanda():
    p = nuevo("Respiracion Lavanda")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.003 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.002 + 0.008*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.006 + 0.04*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.012*sin(y*6 + q5*2)*sx2;
    dy = -0.003 - 0.005*q1*cos(sx2*5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*4 + q5);
    s = 0.7 + 0.25*q20 + 0.35*q1 + 0.04*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb} ; a = 0.8;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="0.72", g="0.6 + 0.3*q3", bb="0.98")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.36",
                                             r="0.25 + 0.5*q3", g="0.85", bb="0.8")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.93, 0.96) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.3, 0.25, 0.4) + GetBlur2(m)*float3(0.08, 0.06, 0.12);
""" + final(1.25) + "\n}"
    return p


def tunel_de_perla():
    p = nuevo("Tunel de Perla")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.02 + 0.01*q20 + 0.06*q1 - 0.02*rad;
    rot = (0.01 + 0.04*q2)*(1 - rad);
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q20 + 0.05*q1 + 0.02*value1 + 0.01*sin(t*6 + q4*3);
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.95; g = 0.93; b = 0.9; a = 0.6 + 0.4*q1;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.03 + 0.02*q3 + value2*0.02;
    x = 0.5 + rr*cos(t*3 - q4*2)*q19;
    y = 0.5 + rr*sin(t*2 - q4*2)*q19;
    r = 0.3; g = 0.9; b = 0.85; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.96, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.2, 0.25);
    c = lerp(c*float3(0.6, 1.0, 0.95), c*float3(0.85, 0.75, 1.0), saturate(r*1.6));
    c += float3(0.01, 0.02, 0.03);
""" + final(1.3) + "\n}"
    return p


def marea_turquesa():
    p = nuevo("Marea Turquesa")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.006 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*3 - q4) + value1*0.06)*q19;
    r = 0.95; g = 0.93; b = 0.9; a = 0.15 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*4.0 + q4) + sin(d.y*5.0 - q4*0.7) + sin(r*9.0 - q5*1.5)
            + sin((d.x - d.y)*3.5 + q4*1.2);
    float fino = pow(abs(sin(v*1.6)), 6.0);
    float suave = 0.5 + 0.5*sin(v*0.8 + q4*0.4);
    float3 pal = lerp(float3(0.1, 0.55, 0.55), float3(0.55, 0.45, 0.85), suave);
    float3 c = pal*(0.18 + 0.12*q20 + 0.7*fino*(0.6 + 0.5*q3 + 0.6*q1));
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*0.2;
""" + final(1.2) + "\n}"
    return p


def espirografo_sereno():
    p = nuevo("Espirografo Sereno")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=3)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va = va + (0.002 + 0.006*q2)*dt;
    {acota("va", DOSPI*10)}
    q12 = va;
    q10 = 4.5 + 1.5*sin(va*0.4);
    zoom = 1.0 + 0.035*q1;
    rot = 0.004 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.03*q20 + 0.02*value1)/(1 + dd);
    ccx = 0.1*sin(q12*{fx});
    ccy = 0.05*cos(q12*1.3);
    x = 0.5 + (ccx + px*sc*1.8*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fx="1", fy="1",
                                           r="0.25", g="0.85", b="0.8")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fx="-1.3", fy="2",
                                           r="0.72", g="0.6", b="0.98")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.97, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.06, 0.08, 0.1);
    c += float3(0.005, 0.01, 0.015);
""" + final(1.15) + "\n}"
    return p


def moire_calmo():
    p = nuevo("Moire Calmo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    ph = ph + (0.01 + 0.1*q1)*dt;
    {acota("ph", DOSPI*20)}
    q4 = orb; q5 = ph;
    q10 = 0.22*cos(orb); q11 = 0.12*sin(orb*1.3);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.95; g = 0.93; b = 0.9; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a = d - float2(q10, q11);
    float2 b = d + float2(q10, q11);
    float f = 38.0 + 4.0*q20;
    float s1 = 0.5 + 0.5*sin(length(a)*f - q5);
    float s2 = 0.5 + 0.5*sin(length(b)*f - q5*0.9 + q4*3.0);
    float m = s1*s2;
    float lin = pow(m, 3.0);
    float3 col = lerp(float3(0.15, 0.6, 0.6), float3(0.6, 0.5, 0.9), 0.5 + 0.5*sin(length(d)*3.0 - q4*2.0));
    float3 c = col*(0.12 + 0.55*lin*(0.7 + 0.8*min(q1, 1.0))) + float3(0.9, 0.88, 0.86)*0.25*pow(m, 12.0)*q3;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3, 0.25) + "\n}"
    return p


def caleidoscopio_lento():
    p = nuevo("Caleidoscopio Lento")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    q5 = 0.985 - 0.06*q1;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample;
    rr = 0.05 + t*(0.3 + 0.15*q1);
    an = t*4 + q4*3 + value1*0.4;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 0.25 + 0.7*t; g = 0.85 - 0.25*t; b = 0.8 + 0.18*t; a = 0.25 + 0.75*min(q1, 1);
    """))
    p.olas.append(Ola(samples=100, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    r = 0.95; g = 0.93; b = 0.9; a = q3;
    """))
    p.warp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d)*q5;
    float a = atan2(d.y, d.x) + q4*0.2;
    float sec = 1.0472;
    a = a - floor(a/sec)*sec;
    a = abs(a - sec*0.5);
    float2 p = float2(cos(a), sin(a))*r*aspect.yx + 0.5;
    float3 c = tex2D(sampler_main, p).xyz;
    ret = c*float3(0.93, 0.945, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x);
    float pet = pow(abs(cos(a*3.0 + q4)), 4.0);
    float anillo = pow(abs(sin(r*12.0 - q4*4.0 + pet*1.5)), 3.0);
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.25, 0.3);
    c += float3(0.45, 0.4, 0.75)*anillo*(0.03 + 1.1*min(q1, 1.0))*saturate(1.4 - r*1.2);
    c += float3(0.01, 0.015, 0.02)*(0.5 + q20);
""" + final(1.3) + "\n}"
    return p


def flujo_de_seda():
    p = nuevo("Flujo de Seda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.003 + 0.004*q20 + 0.006*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*4.0 + q4;
    b1 = y*3.0 - q4*0.6 + 0.8*sin(x*2.0 + q4*0.3);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*7 + q4));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*6 - q4));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(equal(k,0), 0.25, if(equal(k,1), 0.72, 0.95));
    g = if(equal(k,0), 0.85, if(equal(k,1), 0.6, 0.93));
    b = if(equal(k,0), 0.8, if(equal(k,1), 0.98, 0.9));
    a = 0.35 + 0.45*min(q1, 1) + 0.2*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.982 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.2, 0.3, 0.35);
""" + final(1.5) + "\n}"
    return p


def eco_recursivo():
    p = nuevo("Eco Recursivo")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.015 + 0.035*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.figuras.append(Figura(lados=6, instancias=12, aditiva=True, borde_grueso=False,
                            rad=0.04, a=0.6, a2=0.0, borde_a=0.8, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    rr = 0.2 + 0.05*q20;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.05 + 0.04*q1;
    ang = an + q4*2;
    k = instance % 2;
    r = if(k, 0.25, 0.72); g = if(k, 0.85, 0.6); b = if(k, 0.8, 0.98);
    r2 = r; g2 = g; b2 = b; a = 0.6 + 0.4*q1; a2 = 0.2;
    border_r = 0.95; border_g = 0.93; border_b = 0.9; border_a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.975, 0.985) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur2(uv)*float3(0.05, 0.08, 0.1);
""" + final(1.3) + "\n}"
    return p


PRESETS = [respiracion_lavanda, tunel_de_perla, marea_turquesa, espirografo_sereno,
           moire_calmo, caleidoscopio_lento, flujo_de_seda, eco_recursivo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
