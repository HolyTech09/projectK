"""Genera los presets projectK de J-Pop.

Uso: python gen_j_pop.py   -> regenera todo en presets_projectK/J-Pop

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (rosa sakura, celeste,
amarillo), en el movimiento brillante y alegre (todo tiende a SUBIR, como las melodias) y en las
chispas finas de los agudos.
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> chispas.

Tecnicas (una por preset):
1. Espiral Ascendente    - espirografo doble (epitrocoides) con eco de video espejado.
2. Chispas que Suben     - feedback con deriva hacia arriba y nube de puntos finos.
3. Plasma Caramelo       - plasma de interferencia senoidal en el comp.
4. Caleidoscopio Pastel  - simetria caleidoscopica de 6 gajos sobre una curva lissajous.
5. Tunel Celeste         - tunel de zoom por pixel con anillos que nacen en el centro.
6. Moire Brillante       - moire de dos sistemas de anillos concentricos que se desplazan.
7. Espejo de Cintas      - Rorschach: cintas finas reflejadas izquierda/derecha con estelas.
8. Remolino Dulce        - campo de dos vortices que enroscan semillas de luz.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R con R*q19; q18 estira a lo ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "J-Pop")
GENERO = "J-Pop"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.72, refr=0.14, umbral=1.22):
    """Bloque per_frame comun: q1 graves, q2 medios, q3 agudos (con caida normalizada por fps),
    q6 contador de golpes, q7 envolvente del golpe, q8/q9 aspecto de figuras, q19 de olas,
    q18 factor de ancho."""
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


def final(ganancia=1.4, pulso=0.18):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# paleta en texto HLSL
ROSA = "float3(1.0, 0.55, 0.78)"
CELESTE = "float3(0.45, 0.8, 1.0)"
AMARILLO = "float3(1.0, 0.9, 0.35)"


# ---------------------------------------------------------------------------
def espiral_ascendente():
    p = nuevo("Espiral Ascendente")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 5, if(equal(k,1), 7, 3));
    nk = nk + (obj - nk)*min(0.08*dt, 1);
    q10 = nk;
    fa = fa + (0.012 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01 + 0.02*q2;
    dy = -0.002;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.5", b="0.78")))
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.45", g="0.8", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.97) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.1, 0.08, 0.02);
    c += float3(0.02, 0.012, 0.02);
""" + final(1.2) + "\n}"
    return p


def chispas_que_suben():
    p = nuevo("Chispas que Suben")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = """
    dy = -0.006 - 0.01*q1;
    dx = 0.004*sin(y*12 + q4*2) + 0.003*sin(x*7 - q4);
    """
    p.olas.append(Ola(samples=400, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = 0.15 + rand(1000)*0.0007;
    k = rand(3);
    r = if(equal(k,1), 0.45, 1); g = if(equal(k,0), 0.55, if(equal(k,1), 0.8, 0.9));
    b = if(equal(k,0), 0.78, if(equal(k,1), 1, 0.35));
    a = 0.35 + 0.35*min(q1, 1) + 0.3*q3;
    """))
    p.olas.append(Ola(samples=256, grueso=True, por_punto="""
    t = sample;
    x = t;
    y = 0.2 + value1*0.12 + 0.03*sin(t*12 + q4*3);
    r = 1; g = 0.6 + 0.3*q3; b = 0.8; a = 0.4 + 0.4*q2;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.975, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.5 + GetBlur2(uv)*float3(0.15, 0.1, 0.2);
    c += float3(0.025, 0.015, 0.03);
""" + final(1.4) + "\n}"
    return p


def plasma_caramelo():
    p = nuevo("Plasma Caramelo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; dy = -0.003;
    """
    p.olas.append(Ola(samples=256, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*2 - q4) + value1*0.08)*q19;
    r = 1; g = 0.95; b = 0.6; a = 0.2 + 0.5*q3;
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
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 + q5) + sin(r*12.0 - q5*1.5) + sin((d.x - d.y)*5.0 - q4*1.2);
    float s1 = 0.5 + 0.5*sin(v*1.2);
    float s2 = 0.5 + 0.5*sin(v*1.2 + 2.1);
    float3 pal = float3(1.0, 0.55, 0.78)*s1 + float3(0.45, 0.8, 1.0)*s2 + float3(1.0, 0.9, 0.35)*(1.0 - s1)*(1.0 - s2);
    float fino = pow(abs(sin(v*2.5)), 12.0);
    float3 c = pal*(0.12 + 0.18*q1) + pal*fino*(0.25 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.2) + "\n}"
    return p


def caleidoscopio_pastel():
    p = nuevo("Caleidoscopio Pastel")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI)}
    fa = fa + (0.015 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = gi; q5 = fa;
    zoom = 1.015 + 0.05*q1;
    rot = 0.01;
    """
    p.olas.append(Ola(samples=360, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.3 + 0.08*q1)*sin(t*3 + q5)*q19 + value1*0.03;
    y = 0.5 + (0.26 + 0.06*q1)*sin(t*4 - q5*0.7)*q19;
    r = 1; g = 0.5 + 0.4*sin(t + q5); b = 0.8; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5*q19;
    y = 0.5 + rand(1000)*0.0003;
    r = 1; g = 0.95; b = 0.5; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    a = abs(a - seg*floor(a/seg) - seg*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.5, 0.55, 0.7) + GetBlur3(m)*float3(0.3, 0.25, 0.35);
    c += float3(1.0, 0.55, 0.78)*0.03*(1.0 - r);
""" + final(1.4) + "\n}"
    return p


def tunel_celeste():
    p = nuevo("Tunel Celeste")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.03*rad;
    rot = (0.03 + 0.06*q2)*(1 - rad);
    cy = 0.5 + 0.03*sin(q4);
    """
    p.olas.append(Ola(samples=300, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.02*q1 + value1*0.02 + 0.01*sin(t*5 + q4*3);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + 0.03*sin(q4) + rr*sin(t)*q19;
    k = int(q4*2) % 3;
    r = if(equal(k,1), 0.45, 1); g = if(equal(k,0), 0.55, if(equal(k,1), 0.8, 0.9));
    b = if(equal(k,0), 0.78, if(equal(k,1), 1, 0.35)); a = 0.9;
    """))
    p.olas.append(Ola(samples=120, grueso=False, puntos=True, por_punto="""
    an = rand(628)*0.01;
    rr = 0.1 + rand(400)*0.001;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 1; b = 0.7; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.97, 0.99) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.3, 0.4);
    c += float3(0.01, 0.02, 0.035);
""" + final(1.3) + "\n}"
    return p


def moire_brillante():
    p = nuevo("Moire Brillante")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.03 + 0.15*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.25*cos(fa); q11 = 0.15*sin(fa*1.3);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.95; b = 0.6; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv + float2(0.0, 0.003)).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a1 = 0.5 + 0.5*sin(r1*70.0 - q5*3.0);
    float a2 = 0.5 + 0.5*sin(r2*70.0 - q5*3.0 + q4);
    float m = a1*a2;
    float b = 0.5 + 0.5*sin(r1*6.0 - r2*6.0 + q4);
    float3 pal = lerp(float3(1.0, 0.55, 0.78), float3(0.45, 0.8, 1.0), b);
    float3 c = pal*m*(0.35 + 0.35*min(q1, 1.0)) + float3(1.0, 0.9, 0.35)*pow(m, 6.0)*0.3*(0.5 + q2);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def espejo_de_cintas():
    p = nuevo("Espejo de Cintas")
    p.base.update(decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.005 + 0.012*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.012 + 0.05*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.02*sin(y*8 + q5*2)*sx2;
    dy = 0.006 + 0.006*q1*cos(sx2*7);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*5 + q5);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.9;
    """
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.7", ey="0.32",
                                             r="1", g="0.5", bb="0.78")))
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.36",
                                             r="0.45", g="0.8", bb="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.9, 0.95) - 0.025;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.35, 0.3, 0.35) + GetBlur2(m)*float3(0.1, 0.09, 0.03);
""" + final(1.25) + "\n}"
    return p


def remolino_dulce():
    p = nuevo("Remolino Dulce")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.005 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;   q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;   q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.005 + 0.005*q1 + 0.003*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2) - 0.002;
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    m = k % 3;
    r = if(equal(m,1), 0.45, 1); g = if(equal(m,0), 0.55, if(equal(m,1), 0.8, 0.9));
    b = if(equal(m,0), 0.78, if(equal(m,1), 1, 0.35));
    a = (0.15 + 0.85*min(q1 + q7*0.5, 1) + 0.2*q3)*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.93, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.03, 0.02, 0.035);
""" + final(1.7, 0.8) + "\n}"
    return p


PRESETS = [espiral_ascendente, chispas_que_suben, plasma_caramelo, caleidoscopio_pastel,
           tunel_celeste, moire_brillante, espejo_de_cintas, remolino_dulce]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
