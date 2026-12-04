"""Genera los presets projectK de Darkwave (darkwave, coldwave, synth oscuro de los 80).

Uso: python gen_darkwave.py   -> regenera todo en presets_projectK/Darkwave

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (negro de fondo, morado profundo, verde frio), en un movimiento
frio y elegante (giros lentos, estelas largas) y en el bajo pulsante:
- graves (q1)  -> pulso de escala/zoom y brillo;
- medios (q2)  -> giro y forma;
- agudos (q3)  -> destellos finos.

Tecnicas (una por preset):
1. Espejo Nocturno      - simetria espejo (Rorschach) de curvas lissajous con estelas.
2. Tunel Helado         - tunel en espiral por zoom/giro por pixel.
3. Moire Violeta        - moire de anillos concentricos de dos centros (interferencia).
4. Espirografo Frio     - hipotrocoides que cambian de petalos cada ocho golpes.
5. Niebla Liquida       - campo de flujo de remolinos con rampa de color por intensidad.
6. Recursion Sombria    - fractal IFS en el warp (dos copias giradas de la pantalla).
7. Pulso de Ceniza      - anillos de figuras que nacen con el bajo y se expanden en feedback.
8. Caleidoscopio Oscuro - caleidoscopio polar de 6 gajos sobre plasma en el comp.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en los dos ejes; en figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Darkwave")
GENERO = "Darkwave"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.88, kt=0.78, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (darkwave: caidas mas largas, bajo marcado).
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


def final(ganancia=1.4, pulso=0.22):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_nocturno():
    p = nuevo("Espejo Nocturno")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.01*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*7 + q5*2)*sx2;
    dy = 0.003 + 0.005*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.6);
    w = sin(t*{c} - q4*0.5) + 0.3*sin(t*4 + q5);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb} + 0.2*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.34",
                                             r="0.55", g="0.1", bb="0.95")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.15", g="0.9", bb="0.6")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.92, 0.95) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.25, 0.1, 0.4) + GetBlur2(m)*float3(0.06, 0.02, 0.12);
""" + final(1.3) + "\n}"
    return p


def tunel_helado():
    p = nuevo("Tunel Helado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = if(equal(int(cuenta/16) % 2, 0), 1, -1);
    sent = sent + (q10 - sent)*min(0.03*dt, 1);
    q11 = sent;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.025*rad;
    rot = (0.06 + 0.08*q2)*q11*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.55, 0.1); g = if(k % 2, 0.1, 0.85); b = if(k % 2, 0.95, 0.55);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 0.5; g = 0.9; b = 0.8; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.97, 0.98) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.06, 0.16);
    c += float3(0.01, 0.0, 0.02);
""" + final(1.3) + "\n}"
    return p


def moire_violeta():
    p = nuevo("Moire Violeta")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.32*sin(t*3 - q4) + value1*0.06)*q19;
    r = 0.2; g = 0.9; b = 0.6; a = 0.15 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a1 = d - float2(0.25*sin(q4), 0.12*cos(q4*0.7));
    float2 a2 = d + float2(0.25*sin(q4*0.8), 0.12*cos(q4*1.1));
    float r1 = length(a1);
    float r2 = length(a2);
    float m = sin(r1*60.0 - q5*2.0)*sin(r2*60.0 - q5*2.0 + q4);
    float f = smoothstep(0.2, 0.9, m);
    float g = smoothstep(0.2, 0.9, -m);
    float3 c = float3(0.45, 0.08, 0.8)*f*(0.5 + 0.5*q1) + float3(0.05, 0.5, 0.35)*g*(0.25 + 0.4*q2);
    c *= 1.2 - length(d);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
""" + final(1.2) + "\n}"
    return p


def espirografo_frio():
    p = nuevo("Espirografo Frio")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.05*dt, 1);
    q10 = nk;
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.004 + 0.012*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="0.6", g="0.15", b="1")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.15", g="0.95", b="0.6")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.05, 0.02, 0.1);
""" + final(1.1) + "\n}"
    return p


def niebla_liquida():
    p = nuevo("Niebla Liquida")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.008*q3)*dt;
    {acota("hu", DOSPI)}
    q4 = fl; q5 = hu;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    dx = (0.004*sin(y*7.0 + q4*1.3) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.004*cos(x*6.0 - q4) + 0.003*cos(ang*3 + q4))*q11;
    rot = 0.015*sin(rad*6 - q4)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.15*sin(t*3 + q4) + value1*0.1;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 0.7; g = 0.4; b = 1; a = 0.2 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    c = saturate(c);
    float ond = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.012, 0.006, 0.025)*ond*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.3, 0.3))*1.2);
    float3 col = float3(saturate(l*1.6)*0.6, saturate(l*2.2 - 1.1)*0.9, saturate(l*2.0)*0.95);
    float banda = pow(abs(sin(l*8.0 + q5*2.0)), 8.0);
    c = col + float3(0.1, 0.8, 0.5)*banda*l*0.6;
""" + final(1.3) + "\n}"
    return p


def recursion_sombria():
    p = nuevo("Recursion Sombria")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.008*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.15);
    q5 = 1.55 - 0.2*q1;
    dd = 0.2 + 0.04*sin(time*0.13);
    q10 = dd*cos(orb);  q11 = dd*sin(orb);
    q12 = -dd*cos(orb); q13 = -dd*sin(orb);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 0.4; g = 0.9; b = 0.7 + 0.3*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.85, 0.7, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.6, 1.0, 0.85));
    ret = c*0.99 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*1.2 + GetBlur2(uv)*float3(0.6, 0.25, 0.9);
    c = float3(c.r*0.75, c.g*0.9, c.b) + float3(0.02, 0.0, 0.04);
""" + final(1.7) + "\n}"
    return p


def pulso_de_ceniza():
    p = nuevo("Pulso de Ceniza")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.035 + 0.05*q1;
    rot = 0.004 + 0.01*q2;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*6 + q4*3)*rad;"
    p.figuras.append(Figura(lados=6, instancias=12, aditiva=True, rad=0.03, por_cuadro="""
    an = instance/num_inst*6.2832 + q4*2;
    rr = 0.08 + 0.06*q7 + 0.02*q1;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.012 + 0.02*q1;
    ang = q4*3;
    r = if(instance % 2, 0.55, 0.1); g = if(instance % 2, 0.1, 0.9); b = if(instance % 2, 1, 0.6);
    a = 0.5 + 0.5*min(q7 + q1, 1);
    r2 = r*0.3; g2 = g*0.3; b2 = b*0.3; a2 = 0;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.03 + value1*0.02;
    x = 0.5 + rr*cos(t*5 + q4)*q19;
    y = 0.5 + rr*sin(t*5 + q4)*q19;
    r = 0.6; g = 0.9; b = 1; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.15, 0.3);
""" + final(1.3) + "\n}"
    return p


def caleidoscopio_oscuro():
    p = nuevo("Caleidoscopio Oscuro")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    fl = fl + (0.01 + 0.05*q1)*dt;
    {acota("fl", DOSPI*20)}
    q4 = gi; q5 = fl;
    q10 = 0.9 - 0.2*q1;
    zoom = 1.0;
    """
    p.pixel = "rot = 0.01*sin(rad*5 - q5);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.3*sin(t*3 + q5*0.3) + value1*0.05)*q19;
    y = 0.5 + 0.3*cos(t*2 - q4)*q19;
    r = 0.3; g = 0.95; b = 0.7; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d)*q10;
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    a = abs(frac(a/seg + 0.5) - 0.5)*seg;
    float2 k = float2(cos(a), sin(a))*r;
    float v = sin(k.x*14.0 + q5) + sin(k.y*18.0 - q5*0.7) + sin((k.x + k.y)*9.0 + q4*2.0);
    float fino = pow(abs(sin(v*1.8)), 6.0);
    float suave = 0.5 + 0.5*sin(v + q4);
    float3 pal = lerp(float3(0.4, 0.05, 0.75), float3(0.05, 0.6, 0.4), suave);
    float3 c = pal*(0.08 + 0.7*fino*(0.6 + 0.5*q1 + 0.3*q3));
    float2 ku = 0.5 + k*aspect.yx;
    c += tex2D(sampler_main, ku).xyz*0.8 + GetBlur1(uv)*float3(0.1, 0.05, 0.2);
""" + final(1.2) + "\n}"
    return p


PRESETS = [espejo_nocturno, tunel_helado, moire_violeta, espirografo_frio,
           niebla_liquida, recursion_sombria, pulso_de_ceniza, caleidoscopio_oscuro]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
