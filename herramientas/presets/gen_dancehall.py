"""Genera los presets projectK de Dancehall.

Uso: python gen_dancehall.py   -> regenera todo en presets_projectK/Dancehall

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (amarillo, verde, rosa sobre
negro), en el caracter del movimiento (rebotes con gravedad, energia de fiesta) y en el ritmo:
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> chispa;
- q6 cuenta golpes de bajo; el riddim sincopado 3+3+2 (ciclo de ocho) decide sentido y color
  (grupo 0, 1 o 2 en q22); q21 es una altura que rebota con gravedad en cada golpe.

Tecnicas:
1. Moire Sincopado       - interferencia de dos sistemas de anillos (moire) en el comp.
2. Caleidoscopio Brincon - plegado polar de seis gajos sobre el feedback de curvas.
3. Tunel Tres Tres Dos   - tunel de zoom por pixel con giro que cambia en 3+3+2.
4. Espirografo de Riddim - hipotrocoides con eco de video, petalos segun el grupo.
5. Plasma Limon          - plasma de senos cruzados con bandas finas.
6. Poligonos en Rebote   - anillo de poligonos instanciados que saltan, con estelas giratorias.
7. Espejo Saltarin       - Rorschach de curvas en espejo con estelas que rebotan.
8. Remolino de Rejilla   - campo de remolinos que deforma una rejilla de puntos (feedback).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Dancehall")
GENERO = "Dancehall"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.74, refr=0.14, umbral=1.22):
    """Bloque per_frame comun: q1/q2/q3 graves/medios/agudos con caida, q6 contador, q7 ultimo
    golpe, q8/q9/q19/q18 aspecto, q21 altura de rebote, q22 grupo del riddim (0,1,2), sent."""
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
    vel = if(golpe, 0.035 + 0.02*min(vb, 1), vel - 0.0035*dt);
    hh = hh + vel*dt;
    vel = if(below(hh, 0), abs(vel)*0.45, vel);
    hh = max(hh, 0);
    hh = min(hh, 0.3);
    f8 = cuenta % 8;
    grp = if(below(f8, 2.5), 0, if(below(f8, 5.5), 1, 2));
    obj = if(equal(grp, 1), -1, 1);
    sent = sent + (obj - sent)*min(0.2*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    q21 = hh; q22 = grp; q23 = sent;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# color por grupo del riddim: 0 amarillo, 1 verde, 2 rosa (para olas/figuras)
COLOR_GRP = """
    r = if(equal(q22, 1), 0.15, 1);
    g = if(equal(q22, 2), 0.25, if(equal(q22, 1), 0.95, 0.85));
    b = if(equal(q22, 2), 0.65, if(equal(q22, 1), 0.3, 0.05));
"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def moire_sincopado():
    p = nuevo("Moire Sincopado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt*q23;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.06*q21*3 + value1*0.05;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.7;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 0.3; g = 1; b = 0.3; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.99).xyz;
    ret = c*float3(0.9, 0.95, 0.88) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.25*cos(q4), 0.12*sin(q4*1.3) - q21);
    float2 c2 = float2(-0.25*cos(q4*0.7), -0.12*sin(q4) + q21);
    float k = 38.0 + 10.0*q1;
    float v = sin(length(d - c1)*k - q5)*sin(length(d - c2)*k + q5);
    float m = smoothstep(0.2, 0.9, v);
    float n = smoothstep(0.2, 0.9, -v);
    float3 c = float3(1.0, 0.85, 0.05)*m*0.55 + float3(1.0, 0.25, 0.65)*n*0.45;
    c *= 0.6 + 0.5*q1;
    c += tex2D(sampler_main, uv).xyz*0.8 + float3(0.4, 1.0, 0.4)*q3*0.05;
""" + final(1.3) + "\n}"
    return p


def caleidoscopio_brincon():
    p = nuevo("Caleidoscopio Brincon")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.06*q2)*dt*q23;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.02 + 0.06*q1;
    rot = 0.01*q23 + 0.03*q2*q23;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.2*q21 + 0.08*sin(t*5 + q4) + value1*0.04;
    x = 0.5 + rr*cos(t*2 - q4)*q19;
    y = 0.5 + rr*sin(t*3 + q4)*q19;
    """ + COLOR_GRP + "    a = 0.7;\n"))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.3*rand(100)*0.01;
    x = 0.5 + rr*cos(t*7 + q4)*q19;
    y = 0.5 + rr*sin(t*7 + q4)*q19;
    r = 1; g = 0.4; b = 0.8; a = min(q3*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.92) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 1.0472;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 u2 = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u2).xyz + GetBlur1(u2)*float3(0.3, 0.35, 0.1);
""" + final(1.4) + "\n}"
    return p


def tunel_tres_tres_dos():
    p = nuevo("Tunel Tres Tres Dos")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.035*rad;
    rot = (0.06 + 0.08*q2)*q23*(1.1 - rad);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    k = int(q22) + 3;
    rr = 0.06 + 0.04*q1 + 0.02*sin(t*k + q4) + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    """ + COLOR_GRP + "    a = 0.9;\n"))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832*3;
    rr = 0.3 + 0.1*sin(t*2 + q4);
    x = 0.5 + rr*cos(t + q4)*q19*1.6;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.5; g = 1; b = 0.5; a = min(q3, 1)*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.97, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
""" + final(1.3) + "\n}"
    return p


def espirografo_de_riddim():
    p = nuevo("Espirografo de Riddim")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    objk = 3 + q22*2;
    nk = nk + (objk - nk)*min(0.1*dt, 1);
    q10 = nk;
    fa = fa + (0.012 + 0.06*q2)*dt*q23;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.01*q23;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.3 + 0.08*q1 + 0.4*q21 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.6 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.85", b="0.05")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.15", g="1", b="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.1, 0.25);
""" + final(1.2) + "\n}"
    return p


def plasma_limon():
    p = nuevo("Plasma Limon")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt*q23;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.15*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*2 - q4) + value1*0.08 - 0.3 + q21*2)*q19;
    r = 1; g = 0.3; b = 0.7; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.985).xyz;
    ret = c*float3(0.9, 0.85, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.y += q21*0.6;
    float v = sin(d.x*8.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*14.0 - q5*2.0)
            + sin((d.x - d.y)*7.0 + q4*1.2);
    float fino = pow(abs(sin(v*2.0)), 10.0);
    float suave = 0.5 + 0.5*sin(v*1.2 + q4*0.4);
    float3 pal = lerp(float3(0.1, 0.8, 0.2), float3(1.0, 0.85, 0.0), suave);
    float3 c = pal*(0.08 + 0.8*fino*(0.6 + 0.5*q3 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.1, 0.2);
""" + final(1.2) + "\n}"
    return p


def poligonos_en_rebote():
    p = nuevo("Poligonos en Rebote")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.006 + 0.03*q2)*dt*q23;
    {acota("orb", DOSPI)}
    q4 = orb;
    zoom = 1.015 + 0.04*q1;
    rot = 0.012*q23;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    p.figuras.append(Figura(lados=5, instancias=8, aditiva=True, borde_a=0.0, a=1.0, a2=0.0,
                            por_cuadro="""
    k = instance;
    an = k*0.7854 + q4;
    salto = q21*if(equal(k % 3, q22 % 3), 1.3, 0.6);
    rr = 0.28 + salto*0.6;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.1 + 0.05*q1 + 0.2*salto;
    ang = q4*2 + k;
    sides = 3 + k % 4;
    gr = k % 3;
    r = if(equal(gr, 1), 0.15, 1);
    g = if(equal(gr, 2), 0.25, if(equal(gr, 1), 0.95, 0.85));
    b = if(equal(gr, 2), 0.65, if(equal(gr, 1), 0.3, 0.05));
    a = 0.8; r2 = r*0.5; g2 = g*0.5; b2 = b*0.5; a2 = 0.5;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*value1;
    x = 0.5 + rr*cos(t*9 - q4)*q19;
    y = 0.5 + rr*sin(t*9 - q4)*q19;
    r = 1; g = 1; b = 0.6; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.975) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.5 + GetBlur2(uv)*0.3;
""" + final(1.7) + "\n}"
    return p


def espejo_saltarin():
    p = nuevo("Espejo Saltarin")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt*q23;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.004 + 0.012*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.01 + 0.04*q1;
    rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*8 + q5*2)*sx2;
    dy = -0.003 - 0.04*q21 + 0.006*cos(sx2*9 + q4);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*4 + q5);
    s = 0.8 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 - q21*0.8 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.45 + 0.55*min(q1 + q7*0.5, 1);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.7", ey="0.3",
                                             r="1", g="0.85", bb="0.05")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.5", ey="0.35",
                                             r="1", g="0.25", bb="0.65")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.95, 0.85) - 0.025;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.2, 0.4, 0.15) + GetBlur2(m)*float3(0.05, 0.12, 0.04);
""" + final(1.25, 0.45) + "\n}"
    return p


def remolino_de_rejilla():
    p = nuevo("Remolino de Rejilla")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0;
    """
    p.pixel = """
    rot = 0.03*sin(rad*9 - q4*2)*(0.5 + q2)*q23;
    dx = 0.004*sin(y*10 + q4)*q11;
    dy = 0.004*cos(x*8 - q4)*q11 - 0.01*q21;
    zoom = 1.0 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=576, aditiva=True, grueso=True, puntos=True, por_punto="""
    i = int(sample*576);
    cx = i % 32;
    cy = int(i/32);
    x = (cx + 0.5)/32 + 0.004*sin(cy + q4*3);
    y = (cy + 0.5)/18 + 0.004*cos(cx + q4*3);
    gr = (cx + cy) % 3;
    r = if(equal(gr, 1), 0.15, 1);
    g = if(equal(gr, 2), 0.25, if(equal(gr, 1), 0.95, 0.85));
    b = if(equal(gr, 2), 0.65, if(equal(gr, 1), 0.3, 0.05));
    a = 0.5 + 0.5*min(q1 + q7*0.4, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.99, 0.985) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*float3(0.6, 0.8, 0.6) + GetBlur2(uv)*0.4;
    c += float3(0.6, 1.0, 0.5)*q3*0.03;
""" + final(2.0) + "\n}"
    return p


PRESETS = [moire_sincopado, caleidoscopio_brincon, tunel_tres_tres_dos, espirografo_de_riddim,
           plasma_limon, poligonos_en_rebote, espejo_saltarin, remolino_de_rejilla]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
