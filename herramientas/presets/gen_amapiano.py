"""Genera los presets projectK de Amapiano.

Uso: python gen_amapiano.py   -> regenera todo en presets_projectK/Amapiano

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles, recursion). Nada figurativo. El genero se nota en la paleta (cobre, azul noche,
rosa), en el movimiento (groove lento y profundo, sin saltos) y en la respuesta al ritmo:
- graves (q1) -> pulso de escala/zoom y brillo; q5 = "tono" del log drum: sigue al bajo con una
  rampa lenta, asi las formas suben y bajan como el glissando del log drum;
- medios (q2) -> giro y forma; agudos (q3) -> chispa fina continua (shakers).

Las 8 tecnicas:
 1. Espejo de Cobre      - curvas Rorschach en espejo con estelas que suben.
 2. Tunel Nocturno       - tunel en espiral por zoom/rot por pixel.
 3. Plasma Profundo      - plasma de interferencia senoidal en el comp.
 4. Moire Rosa           - dos juegos de anillos concentricos que se cruzan (moire).
 5. Espirografo Lento    - epitrocoides abiertos que cambian de lazos con el tono.
 6. Caleidoscopio Grave  - simetria angular de 6 sectores sobre feedback que gira.
 7. Corriente Suave      - campo de flujo que arrastra chispas en vetas.
 8. Recursion Nocturna   - fractal IFS de tres copias en el warp.

Aspecto: igual que gen_salsa (q8/q9 figuras, q19 olas, (uv-0.5)/aspect.yx en shaders).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Amapiano")
GENERO = "Amapiano"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.9, kt=0.8, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (amapiano: caidas mas largas, tempo lento).
    q1 graves, q2 medios, q3 agudos, q5 tono del log drum (0..1, rampa lenta),
    q6 contador de golpes, q7 envolvente del golpe, q8/q9/q19/q18 aspecto."""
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
    tono = tono + (min(max(bass - 0.6, 0), 1.2)*0.8 - tono)*min(0.04*dt, 1);
    q1 = vb; q2 = vm; q3 = vt; q5 = tono;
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
def espejo_de_cobre():
    p = nuevo("Espejo de Cobre")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.01*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q10 = ab;
    zoom = 1.01 + 0.04*q1;
    rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*7 + q10*2)*sx2;
    dy = -0.003 - 0.005*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q10*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*5 + q10) + (q5 - 0.4)*0.6;
    s = 0.85 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g} + 0.2*q3; b = {bb};
    a = 0.9;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="0.95", g="0.5", bb="0.22")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="1", g="0.35", bb="0.7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.84, 0.95) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.3, 0.15, 0.35) + GetBlur2(m)*float3(0.04, 0.05, 0.15);
    c += float3(0.0, 0.01, 0.04);
""" + final(1.25) + "\n}"
    return p


def tunel_nocturno():
    p = nuevo("Tunel Nocturno")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = sin(time*0.11);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.05*q1 + 0.02*q5 - 0.02*rad;
    rot = (0.06 + 0.06*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    an = k*1.2566 + q4;
    rr = 0.02 + u*(0.42 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.9); g = if(k % 2, 0.35, 0.5); b = if(k % 2, 0.65, 0.2);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.05*q5 + value2*0.04;
    x = 0.5 + rr*cos(t*7 - q4)*q19;
    y = 0.5 + rr*sin(t*7 - q4)*q19;
    r = 0.8; g = 0.7; b = 1; a = 0.25 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.92, 0.99) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.08, 0.2);
    c += float3(0.0, 0.01, 0.035);
""" + final(1.3) + "\n}"
    return p


def plasma_profundo():
    p = nuevo("Plasma Profundo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q10 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.6; b = 0.85; a = 0.15 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*float3(0.9, 0.88, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(r*(10.0 + 8.0*q5) - q10*2.0)
            + sin((d.x - d.y)*4.0 + q4*1.2);
    float fino = pow(abs(sin(v*1.8)), 8.0);
    float suave = 0.5 + 0.5*sin(v*0.9 + q4*0.4);
    float3 pal = lerp(float3(0.03, 0.06, 0.3), float3(0.9, 0.45, 0.18), suave);
    pal = lerp(pal, float3(1.0, 0.4, 0.7), fino*0.6);
    float3 c = pal*(0.15 + 0.7*fino*(0.7 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.1, 0.2);
""" + final(1.2) + "\n}"
    return p


def moire_rosa():
    p = nuevo("Moire Rosa")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    o1 = o1 + (0.003 + 0.015*q2)*dt;
    {acota("o1", DOSPI*10)}
    fr = fr + (0.02 + 0.1*q1)*dt;
    {acota("fr", DOSPI*20)}
    q4 = o1; q10 = fr;
    q11 = 0.25*cos(o1); q12 = 0.15*sin(o1*1.3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.45 + 0.3*q3; b = 0.75; a = 0.6;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*float3(0.93, 0.85, 0.92) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a = d - float2(q11, q12);
    float2 b = d + float2(q11, q12);
    float f = 40.0 + 25.0*q5;
    float r1 = sin(length(a)*f - q10);
    float r2 = sin(length(b)*f + q10*0.7);
    float m = 0.5 + 0.5*r1*r2;
    m = pow(m, 3.0);
    float3 c = lerp(float3(0.02, 0.04, 0.22), float3(1.0, 0.42, 0.7), m*(0.6 + 0.4*q1));
    c += float3(0.6, 0.3, 0.12)*pow(0.5 + 0.5*r1, 12.0)*0.4;
    c *= 0.55;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
""" + final(1.3) + "\n}"
    return p


def espirografo_lento():
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    nk = 3 + q5*4;
    q10 = nk;
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va = va + (0.003 + 0.008*q2)*dt;
    {acota("va", DOSPI*10)}
    q11 = va;
    zoom = 1.0 + 0.03*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.15*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    ccx = 0.1*sin(q11*{fx});
    ccy = 0.05*cos(q11*1.3);
    x = 0.5 + (ccx + px*sc*1.9*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fx="1", fy="1",
                                           r="0.95", g="0.5", b="0.2")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fx="-1.3", fy="2",
                                           r="1", g="0.35", b="0.7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.92, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.04, 0.06, 0.15);
    c += float3(0.0, 0.01, 0.04);
""" + final(1.1) + "\n}"
    return p


def caleidoscopio_grave():
    p = nuevo("Caleidoscopio Grave")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.015 + 0.04*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.pixel = "dx = 0.004*sin(y*8 + q4); dy = 0.004*cos(x*6 - q4);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*q5 + 0.06*sin(t*3 + q4) + value1*0.06;
    x = 0.5 + rr*cos(t)*q19 + 0.1*sin(q4*0.7)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.95; g = 0.5 + 0.2*q1; b = 0.2; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    r = 1; g = 0.5; b = 0.85; a = 0.1 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.97) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 1.0472;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 k = float2(cos(a), sin(a))*r*aspect.yx + 0.5;
    float3 c = tex2D(sampler_main, k).xyz*1.4 + GetBlur1(k)*float3(0.3, 0.2, 0.5);
    float an = pow(0.5 + 0.5*sin(r*24.0 - q4*3.0 + a*6.0), 6.0);
    c += float3(0.35, 0.18, 0.45)*an*(0.25 + 0.9*q1);
    c += float3(0.0, 0.015, 0.06);
""" + final(1.5, 0.5) + "\n}"
    return p


def corriente_suave():
    p = nuevo("Corriente Suave")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2 + 0.02*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = 0.004 + 0.005*q1 + 0.003*q5;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*2.2 + q4*0.4);
    dx = q10*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4*1.4));
    dy = q10*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q4*1.1));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(k, 0.95, 1); g = if(k, 0.5, 0.35) + 0.2*q3; b = if(k, 0.2, 0.7);
    a = 0.35 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.98) - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*float3(0.3, 0.15, 0.3);
    c += float3(0.0, 0.012, 0.05);
""" + final(1.5) + "\n}"
    return p


def recursion_nocturna():
    p = nuevo("Recursion Nocturna")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.0015 + 0.006*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.15);
    q11 = 1.95 - 0.2*q1 - 0.1*q5;
    dd = 0.24 + 0.04*sin(time*0.13);
    q12 = dd*cos(orb);          q13 = dd*sin(orb);
    q14 = dd*cos(orb + 2.094);  q15 = dd*sin(orb + 2.094);
    q16 = dd*cos(orb + 4.189);  q17 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.10 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 1; g = 0.55; b = 0.4 + 0.4*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q12, q13))*q11;
    float2 d2 = (p - float2(q14, q15))*q11;
    float2 d3 = (p - float2(q16, q17))*q11;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.95, 0.6, 0.4);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.5, 0.85));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.6, 0.7, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*1.0 + GetBlur2(uv)*float3(0.15, 0.15, 0.45);
    c += float3(0.0, 0.015, 0.06);
""" + final(1.8) + "\n}"
    return p


PRESETS = [espejo_de_cobre, tunel_nocturno, plasma_profundo, moire_rosa,
           espirografo_lento, caleidoscopio_grave, corriente_suave, recursion_nocturna]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
