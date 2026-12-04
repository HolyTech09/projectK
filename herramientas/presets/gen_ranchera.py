"""Genera los presets projectK de Ranchera (ranchera, vals y polka lentos, con sentimiento).

Uso: python gen_ranchera.py   -> regenera todo en presets_projectK/Ranchera

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire). Nada figurativo. El genero se nota en la paleta (rojo, blanco, verde, dorado), en el
movimiento lento y con vaiven (vals de tres tiempos: el primer golpe de cada tres se acentua;
polka: el sentido alterna cada dos golpes) y en los gritos (agudos, q3) como destellos finos.
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> chispas.
- q11 acento del vals (primer tiempo de cada tres), sent = vaiven de polka (+1/-1 cada dos golpes).

Las 8 tecnicas:
1. Lamento en Espejo     - curvas de Lissajous reflejadas (Rorschach) con estelas que suben.
2. Espiral del Vals      - tunel en espiral por feedback que se enrosca y late con el bajo.
3. Plasma Sentido        - plasma de interferencia senoidal con bandas finas.
4. Moire de Tres Tiempos - moire de dos familias de anillos cuyos centros se mecen.
5. Espirografo Dorado    - hipotrocoides abiertos que cambian de lobulos con el vals.
6. Caleidoscopio Bravio  - pliegue polar de seis gajos sobre un remolino de feedback.
7. Chispas del Grito     - campo de flujo con chispas que forman filamentos; agudos = latigazo.
8. Vortices de Polka     - dos vortices que orbitan y alternan el giro al paso de la polka.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Ranchera")
GENERO = "Ranchera"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.9, kt=0.76, refr=0.22, umbral=1.2):
    """Bloque per_frame comun (ranchera: caidas mas lentas, tempo pausado).

    q1 graves, q2 medios, q3 agudos (con caida), q6 cuenta de golpes, q7 envolvente del golpe,
    q11 acento del vals, q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Deja 'sent' (vaiven de polka suavizado). Variables: dt, golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.4, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    va = if(golpe*equal(cuenta % 3, 1), 1, va*pow(0.9, dt));
    objetivo = if(int(cuenta/2) % 2, -1, 1);
    sent = sent + (objetivo - sent)*min(0.06*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q11 = va;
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
def lamento_en_espejo():
    p = nuevo("Lamento en Espejo")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt*sent;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.01*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.01 + 0.04*q1 + 0.02*q11;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*7 + q5*2)*sx2;
    dy = -0.003 - 0.005*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.6);
    w = sin(t*{c} - q4*0.5) + 0.3*sin(t*4 + q5);
    s = 0.85 + 0.3*q1 + 0.1*q11 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="1", g="0.08", bb="0.08")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.15", g="0.85", bb="0.3")))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.9;
    y = rand(1000)*0.001;
    r = 1; g = 0.95; b = 0.8; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.9, 0.86) - 0.022;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.35, 0.25, 0.1) + GetBlur2(m)*float3(0.1, 0.06, 0.02);
""" + final(1.3) + "\n}"
    return p


def espiral_del_vals():
    p = nuevo("Espiral del Vals")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q10 = sent;
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.05*q1 + 0.03*q11 - 0.025*rad;
    rot = (0.07 + 0.08*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*3);
    u = sample*3 - k;
    an = k*2.0944 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(equal(k,1), 0.1, 1); g = if(equal(k,0), 0.08, if(equal(k,1), 0.75, 0.7));
    b = if(equal(k,1), 0.25, if(equal(k,2), 0.15, 0.06)); a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 1; g = 0.95; b = 0.85; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.09, 0.05);
    c += float3(0.015, 0.005, 0.0);
""" + final(1.3) + "\n}"
    return p


def plasma_sentido():
    p = nuevo("Plasma Sentido")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.035*q2)*dt*(0.6 + 0.4*sent);
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.1*q1 + 0.06*q11)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 1; g = 0.95; b = 0.85; a = 0.1 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*float3(0.92, 0.9, 0.85) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 - q4*0.7) + sin(r*14.0 - q5*2.0)
            + sin((d.x - d.y)*5.0 + q4*1.2);
    float fino = pow(abs(sin(v*2.0)), 10.0);
    float suave = 0.5 + 0.5*sin(v*1.1 + q4*0.4);
    float3 pal = lerp(float3(0.7, 0.02, 0.05), float3(0.05, 0.55, 0.2), suave);
    pal = lerp(pal, float3(1.0, 0.75, 0.2), fino*0.6);
    float3 c = pal*(0.12 + 0.8*fino*(0.7 + 0.5*q3 + 0.4*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.25, 0.15);
""" + final(1.2) + "\n}"
    return p


def moire_de_tres_tiempos():
    p = nuevo("Moire de Tres Tiempos")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    me = me + (0.006 + 0.02*q2)*dt;
    {acota("me", DOSPI*10)}
    q4 = 0.18*sin(me)*sent;  q5 = 0.08*cos(me*1.5);
    fr = fr + (0.01 + 0.08*q1 + 0.05*q11)*dt;
    {acota("fr", DOSPI*20)}
    q10 = fr;
    q12 = 60 + 10*sin(me*0.7) + 8*q2;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.92; b = 0.75; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q4, q5));
    float r2 = length(d + float2(q4, q5));
    float a1 = 0.5 + 0.5*sin(r1*q12 - q10*2.0);
    float a2 = 0.5 + 0.5*sin(r2*q12 + q10*2.0);
    float m = a1*a2;
    float3 col = float3(0.75, 0.04, 0.06)*a1 + float3(0.04, 0.5, 0.18)*a2 + float3(0.9, 0.7, 0.25)*m*m;
    float3 c = col*(0.35 + 0.25*q1) + tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.2) + "\n}"
    return p


def espirografo_dorado():
    p = nuevo("Espirografo Dorado")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/3) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 6, 4.5));
    nk = nk + (obj - nk)*min(0.05*dt, 1);
    q10 = nk;
    fa = fa + (0.008 + 0.04*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    vv = vv + (0.003 + 0.008*q2)*dt;
    {acota("vv", DOSPI*10)}
    q12 = vv;
    zoom = 1.0 + 0.03*q1 + 0.02*q11;
    rot = 0.006*sent + 0.015*q2*sent;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.05*q1 + 0.02*value1)/(1 + dd);
    ccx = 0.12*sin(q12*{fx});
    ccy = 0.06*cos(q12*1.3);
    x = 0.5 + (ccx + px*sc*1.9*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fx="1", fy="1",
                                           r="1", g="0.75", b="0.2")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fx="-1.3", fy="2",
                                           r="0.9", g="0.08", b="0.1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.97, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.22, 0.12) + GetBlur3(uv)*0.06;
    c += float3(0.0, 0.012, 0.004);
""" + final(1.1) + "\n}"
    return p


def caleidoscopio_bravio():
    p = nuevo("Caleidoscopio Bravio")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.025*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.01 + 0.04*q1 + 0.02*q11;
    rot = 0.03*sin(rad*5 - q4)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.15 + 0.1*sin(t*5 + q4*2) + value1*0.06 + 0.05*q1;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    k = sample*3 - int(sample*3);
    r = 1; g = 0.1 + 0.7*k; b = 0.08 + 0.15*k; a = 0.8;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = rand(1000)*0.006283;
    rr = rand(1000)*0.0004;
    x = 0.5 + rr*cos(t)*q19; y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 1; b = 0.9; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 u = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*float3(0.2, 0.3, 0.15);
    c = float3(c.r, c.g*0.9 + c.r*0.08, c.b*0.7);
""" + final(1.3) + "\n}"
    return p


def chispas_del_grito():
    p = nuevo("Chispas del Grito")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.025*q2 + 0.05*q3)*dt*(0.6 + 0.4*sent);
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.007*q3 + 0.003*q1;
    q10 = sent;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.7 + 0.9*sin(x*2.5 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.5*cos(y*10 + q4*1.5)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*8 - q4*1.2));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(equal(k,1), 0.15, 1); g = if(equal(k,0), 0.12, if(equal(k,1), 0.8, 0.7));
    b = if(equal(k,1), 0.3, 0.12);
    a = 0.45 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    an = q4*1.5;
    qx = u*0.9/q19;
    qy = value1*0.22;
    x = 0.5 + (qx*cos(an) - qy*sin(an))*q19;
    y = 0.5 + (qx*sin(an) + qy*cos(an))*q19;
    r = 1; g = 0.95; b = 0.85; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*0.5;
""" + final(1.5) + "\n}"
    return p


def vortices_de_polka():
    p = nuevo("Vortices de Polka")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;   q11b = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;   q13 = 0.5 - 0.2*sin(orb)*q9;
    q14 = q11b;
    q16 = (0.004 + 0.005*q1 + 0.002*q2)*sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q14; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.004 + 0.03*q1 + 0.015*q11 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    m = k % 4;
    r = if(equal(m,1), 0.1, 1); g = if(equal(m,0), 0.08, if(equal(m,1), 0.7, if(equal(m,2), 0.7, 0.95)));
    b = if(equal(m,1), 0.25, if(equal(m,3), 0.85, 0.1));
    a = (0.4 + 0.5*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4 + float3(0.03, 0.02, 0.01);
""" + final(1.5) + "\n}"
    return p


PRESETS = [lamento_en_espejo, espiral_del_vals, plasma_sentido, moire_de_tres_tiempos,
           espirografo_dorado, caleidoscopio_bravio, chispas_del_grito, vortices_de_polka]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
