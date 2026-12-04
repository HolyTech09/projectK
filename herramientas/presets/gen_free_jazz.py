"""Genera los presets projectK de Free Jazz.

Uso: python gen_free_jazz.py   -> regenera todo en presets_projectK/Free Jazz

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (colores intensos que cambian sin
patron: deriva de tono irregular con saltos al azar), en el movimiento (caos libre, sin pulso fijo:
el sentido de giro y los parametros saltan al azar con algunos golpes) y en la respuesta al ritmo:
- graves (q1) -> pulso de escala/zoom y brillo;  medios (q2) -> giro y forma;  agudos (q3) -> chispa.

Tecnicas (una por preset):
1. Gesto Sin Compas       - curvas de Lissajous irregulares en caleidoscopio de 4 espejos.
2. Tunel Desbocado        - tunel de feedback con centro errante y giro que cambia al azar.
3. Plasma Atonal          - plasma de interferencia con frecuencias que saltan y se deslizan.
4. Moire Libre            - moire de dos familias de anillos con centros que vagan.
5. Espirografo Roto       - espirografo abierto cuya razon salta a valores no enteros.
6. Remolino Improvisado   - tres vortices errantes con sentidos que se invierten al azar.
7. Fractal Disonante      - recursion IFS de tres copias giradas en el warp.
8. Trazos Libres          - campo de flujo que concentra chispas en filamentos de luz.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en ambos ejes; q18 estira en ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Free Jazz")
GENERO = "Free Jazz"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.74, refr=0.11, umbral=1.2):
    """Bloque per_frame comun: q1 graves, q2 medios, q3 agudos (envolventes con caida por fps),
    q7 envolvente del ultimo golpe, q8/q9 aspecto de figuras, q19 aspecto de olas, q18 ancho."""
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
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def caos():
    """Sin pulso fijo: algunos golpes (al azar) invierten el sentido (q10 suavizado) y hacen
    saltar el tono. Paleta intensa: q21-q23 color A, q24-q26 color B, q20 tono.
    q11, q12: valores errantes (-1..1) de senos inconmensurables."""
    return f"""
    dir = if(equal(dir, 0), 1, dir);
    cambio = golpe*below(rand(100), 45);
    dir = if(cambio*below(rand(100), 60), -dir, dir);
    hj = hj + cambio*(0.12 + rand(500)*0.001);
    {acota("hj", 1)}
    hd = hd + (0.0012 + 0.004*q2 + 0.006*q3)*dt*(0.5 + 0.5*abs(sin(time*0.37)*sin(time*0.13)));
    {acota("hd", 1)}
    h = hd + hj + 0.08*sin(time*0.23)*sin(time*0.71);
    q20 = h;
    q21 = min(max(0.5 + 0.8*cos(6.2832*h), 0), 1);
    q22 = min(max(0.5 + 0.8*cos(6.2832*(h - 0.333)), 0), 1);
    q23 = min(max(0.5 + 0.8*cos(6.2832*(h - 0.667)), 0), 1);
    h2 = h + 0.4 + 0.12*sin(time*0.41);
    q24 = min(max(0.5 + 0.8*cos(6.2832*h2), 0), 1);
    q25 = min(max(0.5 + 0.8*cos(6.2832*(h2 - 0.333)), 0), 1);
    q26 = min(max(0.5 + 0.8*cos(6.2832*(h2 - 0.667)), 0), 1);
    ds = ds + (dir - ds)*min(0.15*dt, 1);
    q10 = ds;
    q11 = sin(time*0.31)*sin(time*0.53 + 1) + 0.3*sin(time*1.7)*q2;
    q12 = sin(time*0.47 + 2)*cos(time*0.29) + 0.3*cos(time*1.3)*q2;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


def pre():
    return ritmo() + caos()


# ---------------------------------------------------------------------------
def gesto_sin_compas():
    p = nuevo("Gesto Sin Compas")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = pre() + f"""
    f1 = f1 + (0.008 + 0.06*q2)*dt*q10;
    {acota("f1", DOSPI*10)}
    f2 = f2 + (0.005 + 0.02*q3)*dt;
    {acota("f2", DOSPI*10)}
    q4 = f1; q5 = f2;
    q13 = 2.3 + 0.7*q11; q14 = 1.4 + 0.6*q12;
    zoom = 1.012 + 0.06*q1;
    rot = 0.01*q10;
    """
    p.pixel = "dx = 0.012*sin(y*8 + q5*2)*(x - 0.5); dy = 0.01*cos(x*7 - q4)*(y - 0.5);"
    curva = """
    t = sample*6.2832*2;
    u = sin(t*q13 + q4)*cos(t*{a} - q5);
    w = sin(t*q14 - q4*0.7) + 0.35*sin(t*{b} + q5);
    s = 0.8 + 0.4*q1 + 0.08*value1;
    x = 0.5 + u*0.42*q18*s*q19;
    y = 0.5 + w*0.3*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.9;
    """
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="1.3", b="4.1", r="q21", g="q22", bb="q23")))
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2.7", b="2.2", r="q24", g="q25", bb="q26")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 + c.brg*0.07 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float2 m2 = 0.5 - abs(uv - 0.5);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*0.35 + GetBlur2(m2)*0.15;
""" + final(1.3) + "\n}"
    return p


def tunel_desbocado():
    p = nuevo("Tunel Desbocado")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = pre() + f"""
    fl = fl + (0.01 + 0.05*q2)*dt*q10;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q13 = 0.5 + 0.09*q11; q14 = 0.5 + 0.07*q12;
    zoom = 1.0;
    """
    p.pixel = """
    cx = q13; cy = q14;
    zoom = 1.035 + 0.08*q1 - 0.03*rad;
    rot = (0.05 + 0.12*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=320, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.07 + 0.05*q1 + value1*0.09;
    x = q13 + rr*cos(t + q4)*q19*1.3;
    y = q14 + rr*sin(t + q4)*q19*1.3;
    r = q21; g = q22; b = q23; a = 0.9;
    """))
    p.olas.append(Ola(samples=120, puntos=True, grueso=True, por_punto="""
    an = rand(1000)*0.006283;
    rr = 0.05 + rand(1000)*0.0004;
    x = q13 + rr*cos(an)*q18*q19*1.5;
    y = q14 + rr*sin(an)*q19*1.5;
    r = q24; g = q25; b = q26; a = min(0.2 + q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.965 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
    c += float3(q21, q22, q23)*0.02;
""" + final(1.3) + "\n}"
    return p


def plasma_atonal():
    p = nuevo("Plasma Atonal")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = pre() + f"""
    o1 = if(cambio, 4 + rand(80)*0.1, if(equal(o1, 0), 7, o1));
    o2 = if(cambio*below(rand(100), 50), 5 + rand(80)*0.1, if(equal(o2, 0), 9, o2));
    s1 = s1 + (o1 - s1)*min(0.05*dt, 1);
    s2 = s2 + (o2 - s2)*min(0.05*dt, 1);
    fa = fa + (0.01 + 0.05*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.16*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb; q13 = s1; q14 = s2;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.33*sin(t*3 - q4*1.3) + value1*0.08)*q19;
    r = q24; g = q25; b = q26; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.985).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*q13 + q4) + sin(d.y*q14 - q4*0.8) + sin(r*16.0 - q5*2.0)
            + sin((d.x - d.y)*6.0 + q4*1.3);
    float fino = pow(abs(sin(v*2.2)), 10.0);
    float suave = 0.5 + 0.5*sin(v*1.1 + q4*0.5);
    float3 pal = lerp(float3(q21, q22, q23), float3(q24, q25, q26), suave);
    float3 c = pal*(0.12 + 0.75*fino*(0.6 + 0.6*q3 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.2) + "\n}"
    return p


def moire_libre():
    p = nuevo("Moire Libre")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = pre() + f"""
    fa = fa + (0.04 + 0.3*q1)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.03 + 0.2*q2)*dt*q10;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q13 = 0.22*q11; q14 = 0.15*q12;
    q15 = -0.2*sin(time*0.37 + 1)*cos(time*0.19); q16 = 0.14*sin(time*0.43);
    q17 = 55 - 15*min(q1, 1);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=100, puntos=True, grueso=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 1; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a1 = sin(length(d - float2(q13, q14))*q17 - q4);
    float a2 = sin(length(d - float2(q15, q16))*q17*1.07 + q5);
    float m = a1*a2;
    float bandas = smoothstep(0.2, 0.9, abs(m));
    float3 pal = lerp(float3(q21, q22, q23), float3(q24, q25, q26), 0.5 + 0.5*m);
    float3 c = pal*(0.08 + 0.55*bandas) + tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3, 0.35) + "\n}"
    return p


def espirografo_roto():
    p = nuevo("Espirografo Roto")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = pre() + f"""
    ko = if(cambio, 2.2 + rand(60)*0.1, if(equal(ko, 0), 4.5, ko));
    nk = nk + (ko - nk)*min(0.07*dt, 1);
    q13 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.012*q10 + 0.02*q2*q10;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*3;
    kk = q13 + {dk};
    dd = 0.8 + 0.3*q11 + 0.3*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + abs(dd));
    x = 0.5 + (0.1*q12*{s} + px*sc*1.6*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="q21", g="q22", b="q23")))
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.37", r="q24", g="q25", b="q26")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.95 - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*0.08;
""" + final(1.1) + "\n}"
    return p


def remolino_improvisado():
    p = nuevo("Remolino Improvisado")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = pre() + f"""
    s1 = if(equal(s1, 0), 1, s1); s2 = if(equal(s2, 0), -1, s2); s3 = if(equal(s3, 0), 1, s3);
    s1 = if(cambio*below(rand(100), 50), -s1, s1);
    s2 = if(cambio*below(rand(100), 50), -s2, s2);
    s3 = if(cambio*below(rand(100), 50), -s3, s3);
    m1 = m1 + (s1 - m1)*min(0.1*dt, 1);
    m2 = m2 + (s2 - m2)*min(0.1*dt, 1);
    m3 = m3 + (s3 - m3)*min(0.1*dt, 1);
    q10 = 0.5 + 0.25*sin(time*0.23 + 1)*q8;  q11 = 0.5 + 0.22*sin(time*0.31)*q9;
    q12 = 0.5 + 0.25*cos(time*0.19 + 2)*q8;  q13 = 0.5 + 0.22*sin(time*0.41 + 3)*q9;
    q14 = 0.5 + 0.25*sin(time*0.37 + 4)*q8;  q15 = 0.5 + 0.22*cos(time*0.27 + 5)*q9;
    k = 0.004 + 0.005*q1 + 0.003*q2;
    q16 = k*m1; q17 = k*m2; q27 = k*m3;
    fo = fo + (0.005 + 0.02*q2)*dt;
    {acota("fo", DOSPI)}
    q4 = fo;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    ex = x - q14; ey = y - q15; d3 = ex*ex + ey*ey + 0.006;
    dx = -q16*ay/d1 - q17*by/d2 - q27*ey/d3;
    dy = q16*ax/d1 + q17*bx/d2 + q27*ex/d3;
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.785 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, q21, q24); g = if(k % 2, q22, q25); b = if(k % 2, q23, q26);
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(q21, q22, q23)*0.03;
""" + final(1.5) + "\n}"
    return p


def fractal_disonante():
    p = nuevo("Fractal Disonante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = pre() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*q10;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.012*q3)*dt + cambio*rand(100)*0.01;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*q11;
    q5 = 1.9 - 0.28*q1;
    dd = 0.24 + 0.05*q12;
    q13 = dd*cos(orb);          q14 = dd*sin(orb);
    q15 = dd*cos(orb + 2.3);    q16 = dd*sin(orb + 2.3);
    q17 = dd*cos(orb + 4.1);    q27 = dd*sin(orb + 4.1);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*3)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*3)*sin(t)*q19*2;
    r = q21; g = q22; b = q23; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q13, q14))*q5;
    float2 d2 = (p - float2(q15, q16))*q5;
    float2 d3 = (p - float2(q17, q27))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1;
    c = max(c, tex2D(sampler_main, u2).xyz.brg*m2);
    c = max(c, tex2D(sampler_main, u3).xyz.gbr*m3);
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv) + GetBlur2(uv)*float3(q24, q25, q26)*0.5;
    c += float3(q24, q25, q26)*0.04;
""" + final(1.7) + "\n}"
    return p


def trazos_libres():
    p = nuevo("Trazos Libres")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = pre() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.05*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.007*q3 + 0.004*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*(5.0 + q11) + q4;
    b1 = y*(4.5 + q12) - q4*0.7 + 0.9*sin(x*2.5 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.5*cos(y*11 + q4*1.7)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*9 - q4*1.3));
    """
    p.olas.append(Ola(samples=420, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 1;
    a = 0.35 + 0.45*min(q1, 1);
    """))
    p.olas.append(Ola(samples=160, grueso=False, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    an = q4*2.3 + q11;
    qx = u*0.9/q19;
    qy = value1*0.25;
    x = 0.5 + (qx*cos(an) - qy*sin(an))*q19;
    y = 0.5 + (qx*sin(an) + qy*cos(an))*q19;
    r = 1; g = 1; b = 1; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    l = pow(saturate(l*1.5), 1.4)*1.5;
    float3 colA = float3(q21, q22, q23);
    float3 colB = float3(q24, q25, q26);
    c = lerp(colA, colB, saturate(l*1.5))*saturate(l*2.5) + float3(1.0, 1.0, 1.0)*saturate(l*2.0 - 1.6)*0.5;
    c += GetBlur1(uv)*colA*0.3;
""" + final(1.6) + "\n}"
    return p


PRESETS = [gesto_sin_compas, tunel_desbocado, plasma_atonal, moire_libre,
           espirografo_roto, remolino_improvisado, fractal_disonante, trazos_libres]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
