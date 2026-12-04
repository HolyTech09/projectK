"""Genera los presets projectK de Zouk (zouk antillano, kizomba, zouk love).

Uso: python gen_zouk.py   -> regenera todo en presets_projectK/Zouk

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota solo en la paleta (turquesa, coral, amarillo), en el caracter del movimiento
(caribeno fluido: ondas que se mecen de un lado a otro, giros lentos que van y vuelven) y en una
respuesta de percusion suave (caidas largas, pulsos redondos, nada de golpes secos):
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y forma;
- agudos (q3)   -> destellos finos;
- q6 cuenta golpes; el vaiven sigue el tresillo 3+3+2 del zouk (sentido que se mece).

Tecnicas (una por preset):
1. Mareas Espejadas   - espejo Rorschach de curvas de Lissajous con estelas que se mecen.
2. Tunel Ondulante    - tunel de feedback con centro que se balancea y giro de vaiven.
3. Plasma de Marea    - plasma de interferencia senoidal en el comp.
4. Espirografo Mecido - hipotrocoides con eco de video.
5. Moire Turquesa     - moire de dos familias de anillos con centros que se mecen.
6. Caleidoscopio Coral- pliegue angular (caleidoscopio de 6) sobre el feedback.
7. Remolinos Gemelos  - dos vortices en per_pixel que enroscan chispas.
8. Ecos Concentricos  - poligonos instanciados en anillos con zoom de feedback.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en los dos ejes; en figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Zouk")
GENERO = "Zouk"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.9, kt=0.82, refr=0.2, umbral=1.18):
    """Bloque per_frame comun (zouk: caidas largas, pulso redondo). Ver gen_salsa.ritmo."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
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


def vaiven():
    """Tresillo 3+3+2: el sentido se mece (+1, -1, +1) en ciclos de ocho golpes; suave."""
    return """
    fase8 = cuenta % 8;
    objetivo = if(below(fase8, 2.5), 1, if(below(fase8, 5.5), -1, 0.6));
    sent = sent + (objetivo - sent)*min(0.06*dt, 1);
    mece = sin(time*0.9)*0.6 + sent*0.4;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def mareas_espejadas():
    p = nuevo("Mareas Espejadas")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    tor = tor + (0.005 + 0.03*q2)*dt*sent;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.004 + 0.01*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab; q10 = mece;
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*6 + q5*2)*sx2 + 0.004*q10;
    dy = -0.003 - 0.005*q1*cos(sx2*5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.6);
    w = sin(t*{c} - q4*0.5) + 0.25*sin(t*4 + q5);
    s = 0.85 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb} + 0.2*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.3",
                                             r="0.1", g="0.9", bb="0.8")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.36",
                                             r="1", g="0.45", bb="0.3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.95, 0.93) - 0.022;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.12, 0.35, 0.32) + GetBlur2(m)*float3(0.1, 0.06, 0.02);
""" + final(1.25) + "\n}"
    return p


def tunel_ondulante():
    p = nuevo("Tunel Ondulante")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl; q10 = mece;
    cx = 0.5 + 0.06*mece*q8;
    cy = 0.5 + 0.03*sin(time*0.7)*q9;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.025*rad;
    rot = (0.05 + 0.06*q2)*q10*(1.1 - rad);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q1 + 0.02*sin(t*5 + q4*2) + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    k = 0.5 + 0.5*sin(t*2 + q4);
    r = 0.15 + 0.85*k; g = 0.85 - 0.4*k; b = 0.8 - 0.5*k; a = 0.9;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.1*sample;
    x = 0.5 + rr*cos(t*3 - q4)*q19;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 1; g = 0.9; b = 0.3; a = min(q3*1.2, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.975, 0.965) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.18, 0.16);
    c += float3(0.0, 0.012, 0.014);
""" + final(1.3) + "\n}"
    return p


def plasma_de_marea():
    p = nuevo("Plasma de Marea")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.012 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb; q10 = mece;
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*3 - q4) + value1*0.06)*q19;
    r = 1; g = 0.85; b = 0.25; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*float3(0.9, 0.93, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.x += 0.15*q10;
    float r = length(d);
    float v = sin(d.x*5.0 + q4 + sin(d.y*3.0 + q4)) + sin(d.y*7.0 - q4*0.7)
            + sin(r*11.0 - q5*1.5) + sin((d.x - d.y)*4.0 + q4*1.1);
    float fino = pow(abs(sin(v*1.8)), 8.0);
    float suave = 0.5 + 0.5*sin(v*0.9 + q4*0.4);
    float3 pal = lerp(float3(0.05, 0.7, 0.65), float3(1.0, 0.42, 0.32), suave);
    float3 c = pal*(0.12 + 0.75*fino*(0.7 + 0.5*q3 + 0.4*q1));
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.85, 0.4) + GetBlur1(uv)*float3(0.2, 0.2, 0.1);
""" + final(1.2) + "\n}"
    return p


def espirografo_mecido():
    p = nuevo("Espirografo Mecido")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + vaiven() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 4));
    nk = nk + (obj - nk)*min(0.04*dt, 1);
    q10 = nk;
    fa = fa + (0.008 + 0.04*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q12 = mece;
    zoom = 1.0 + 0.035*q1;
    rot = 0.01*mece + 0.012*q2*sent;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + (0.08*q12 + px*sc*1.7*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="0.33", r="0.1", g="0.9", b="0.8")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-1", dk="1.5", r="1", g="0.82", b="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.94, 0.93) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.12, 0.1) + GetBlur3(uv)*0.06;
""" + final(1.15) + "\n}"
    return p


def moire_turquesa():
    p = nuevo("Moire Turquesa")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    fa = fa + (0.01 + 0.05*q1)*dt;
    {acota("fa", DOSPI*20)}
    gi = gi + (0.003 + 0.01*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = fa;
    q10 = 0.18*cos(gi) + 0.1*mece;  q11 = 0.12*sin(gi*1.3);
    q12 = -q10;                      q13 = -q11;
    q14 = 38.0 + 6.0*q2;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.95; b = 0.5; a = min(q3, 1)*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float a1 = 0.5 + 0.5*sin(r1*q14 - q4*2.0);
    float a2 = 0.5 + 0.5*sin(r2*q14*1.07 - q4*1.6);
    float m = a1*a2;
    float bat = 0.5 + 0.5*sin((r1 - r2)*q14*0.5 + q4);
    float3 c = lerp(float3(0.02, 0.45, 0.45), float3(0.95, 0.38, 0.28), bat)*m*0.55;
    c += float3(0.03, 0.08, 0.07);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.3, 0.3) + "\n}"
    return p


def caleidoscopio_coral():
    p = nuevo("Caleidoscopio Coral")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt*sent;
    {acota("gi", DOSPI)}
    q4 = gi; q10 = mece;
    zoom = 1.015 + 0.08*q1;
    rot = 0.006*mece;
    """
    p.pixel = "dx = 0.004*sin(y*8 + q4*3); dy = 0.004*cos(x*7 - q4*2);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.08*sin(t*3 + q4*4) + value1*0.05 + 0.04*q1;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.4;
    y = 0.5 + rr*sin(t + q4)*q19;
    k = 0.5 + 0.5*sin(t*3);
    r = 1; g = 0.4 + 0.45*k; b = 0.3 - 0.1*k; a = 0.35 + 0.6*min(q1, 1);
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    x = sample;
    y = 0.5 + value1*0.12 + 0.1*sin(sample*9 + q4*2);
    r = 0.1; g = 0.85; b = 0.8; a = 0.5 + 0.4*q2;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.3, 0.2, 0.15);
    c += float3(0.0, 0.015, 0.015);
""" + final(1.3, 0.5) + "\n}"
    return p


def remolinos_gemelos():
    p = nuevo("Remolinos Gemelos")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + (0.2 + 0.05*mece)*cos(orb)*q8;   q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - (0.2 + 0.05*mece)*cos(orb)*q8;   q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = (0.004 + 0.004*q1 + 0.002*q2)*(0.5 + 0.5*abs(sent));
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.05*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.1); g = if(k % 2, 0.45, 0.85) + 0.2*q3; b = if(k % 2, 0.3, 0.8);
    a = (0.25 + 0.75*min(q1 + q7*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.97, 0.965) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c += float3(0.02, 0.03, 0.03);
""" + final(1.4, 0.5) + "\n}"
    return p


def ecos_concentricos():
    p = nuevo("Ecos Concentricos")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + vaiven() + f"""
    gi = gi + (0.005 + 0.025*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi; q10 = mece;
    zoom = 1.02 + 0.05*q1;
    rot = 0.01*mece;
    """
    p.pixel = "zoom = zoom + 0.02*sin(rad*10 - time*1.5)*rad;"
    anillo = """
    k = instance*{paso};
    an = k + q4*{s};
    rr = {rr} + 0.03*q1 + 0.015*sin(k*3 + time);
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = {fr} + 0.03*q1 + 0.01*q3;
    ang = an + q4;
    r = {r}; g = {g}; b = {b}; a = 0.75;
    r2 = {r}; g2 = {g}; b2 = {b}; a2 = 0.2;
    border_r = 1; border_g = 0.9; border_b = 0.5; border_a = 0.3 + 0.5*q3;
    """
    p.figuras.append(Figura(lados=3, instancias=12, aditiva=True,
                            por_cuadro=anillo.format(paso="0.5236", s="1", rr="0.3", fr="0.045",
                                                     r="0.1", g="0.85", b="0.8")))
    p.figuras.append(Figura(lados=5, instancias=8, aditiva=True,
                            por_cuadro=anillo.format(paso="0.7854", s="-1.3", rr="0.17", fr="0.04",
                                                     r="1", g="0.45", b="0.32")))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.02*q1 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.85; b = 0.2; a = 0.6 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.965, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.25, 0.15);
""" + final(1.35) + "\n}"
    return p


PRESETS = [mareas_espejadas, tunel_ondulante, plasma_de_marea, espirografo_mecido,
           moire_turquesa, caleidoscopio_coral, remolinos_gemelos, ecos_concentricos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
