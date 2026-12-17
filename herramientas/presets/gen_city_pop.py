"""Genera los presets projectK de City Pop (pop japones de los 80, groove suave, bajo funky).

Uso: python gen_city_pop.py   -> regenera todo en presets_projectK/City Pop

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (azul noche, rosa neon, naranja), en un movimiento elegante y
fluido (giros lentos, caidas largas) y en la respuesta al bajo funky (pulsos cortos y redondos):
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> destellos.

Tecnicas (una por preset):
1. Espejo de Neon       - caleidoscopio de 6 gajos sobre curvas con estela.
2. Tunel de Medianoche  - tunel por zoom de feedback con anillos que nacen del centro.
3. Moire Nocturno       - interferencia moire de dos familias de anillos desplazados.
4. Espirografo de Seda  - hipotrocoides que cambian de lobulos, con eco de video.
5. Plasma Crepuscular   - plasma senoidal con rampa azul -> rosa -> naranja.
6. Remolino Lento       - campo de vortices que enrosca chispas en espirales.
7. Lazos de Lissajous   - figuras de Lissajous con simetria de espejo horizontal y estelas.
8. Eco Recursivo        - recursion (IFS de dos copias giradas) en el warp.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en ambos ejes; q18 estira en x.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "City Pop")
GENERO = "City Pop"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.9, kt=0.8, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (groove medio: caidas algo mas largas que en salsa).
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


def final(ganancia=1.4, pulso=0.18):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_de_neon():
    p = nuevo("Espejo de Neon")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.003 + 0.01*q3)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.01 + 0.04*q1;
    rot = 0.006 + 0.02*q2;
    """
    curva = """
    t = sample*6.2832;
    rr = (0.3 + 0.1*sin(t*{k} + q4) + 0.08*q1 + value1*0.05);
    x = 0.5 + rr*cos(t + q5)*q19*1.4;
    y = 0.5 + rr*sin(t*{m} - q4)*q19;
    r = {r}; g = {g} + 0.3*q3; b = {b};
    a = 0.8;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(k="3", m="2", r="1", g="0.1", b="0.6")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(k="5", m="1", r="1", g="0.5", b="0.1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.91, 0.97) - 0.005;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float an = atan2(d.y, d.x) + q4*0.2;
    float r = length(d);
    float s = 1.0472;
    float a2 = abs(an - s*floor(an/s + 0.5));
    float2 m = 0.5 + float2(cos(a2), sin(a2))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.8, 0.3, 0.9) + GetBlur2(m)*float3(0.3, 0.2, 0.5);
    c += float3(0.01, 0.02, 0.08);
""" + final(1.6, 0.3) + "\n}"
    return p


def tunel_de_medianoche():
    p = nuevo("Tunel de Medianoche")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.02*rad;
    rot = 0.02*sin(q4) + 0.03*q2*(1 - rad);
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*1.3;
    y = 0.5 + rr*sin(t)*q19;
    k = 0.5 + 0.5*sin(q4*3);
    r = 1; g = 0.15 + 0.4*k; b = 0.6 - 0.45*k; a = 0.7 + 0.3*q1;
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.24 + rand(100)*0.004;
    x = 0.5 + rr*cos(t*7 + q4*4)*q19;
    y = 0.5 + rr*sin(t*7 + q4*4)*q19;
    r = 0.6; g = 0.8; b = 1; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.98) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.25, 0.6) + GetBlur2(uv)*float3(0.2, 0.1, 0.4);
    c += float3(0.01, 0.02, 0.1);
""" + final(1.6, 0.3) + "\n}"
    return p


def moire_nocturno():
    p = nuevo("Moire Nocturno")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.18*cos(fa*1.3); q11 = 0.1*sin(fa);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.7; b = 0.9; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float m1 = 0.5 + 0.5*sin(r1*60.0 - q5);
    float m2 = 0.5 + 0.5*sin(r2*60.0 - q5*0.9);
    float v = m1*m2;
    float w = 0.5 + 0.5*sin((r1 - r2)*8.0 + q4);
    float3 pal = lerp(float3(0.9, 0.1, 0.55), float3(1.0, 0.45, 0.05), w);
    float3 c = float3(0.02, 0.03, 0.12) + pal*v*(0.45 + 0.35*q1);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def espirografo_de_seda():
    p = nuevo("Espirografo de Seda")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 7));
    nk = nk + (obj - nk)*min(0.05*dt, 1);
    q10 = nk;
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.005 + 0.012*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.2*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0.33", s="1", r="1", g="0.12", b="0.6")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="-0.5", s="-1", r="0.25", g="0.45", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.1, 0.05, 0.15);
    c += float3(0.0, 0.005, 0.04);
""" + final(1.1) + "\n}"
    return p


def plasma_crepuscular():
    p = nuevo("Plasma Crepuscular")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.015*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.3*cos(t*2 - q4) + value1*0.06)*q19;
    r = 1; g = 0.6; b = 0.8; a = 0.15 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*10.0 - q5*1.5)
            + sin((d.x - d.y)*4.0 + q4*1.2);
    float s = 0.5 + 0.5*sin(v*1.4);
    float3 azul = float3(0.03, 0.05, 0.3);
    float3 rosa = float3(1.0, 0.15, 0.6);
    float3 nar = float3(1.0, 0.5, 0.1);
    float3 pal = lerp(lerp(azul, rosa, saturate(s*2.0)), nar, saturate(s*2.0 - 1.0));
    float3 c = pal*(0.35 + 0.35*q1);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2) + "\n}"
    return p


def remolino_lento():
    p = nuevo("Remolino Lento")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;  q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;  q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.005*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2);
    zoom = 1.003 + 0.025*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 - q4*2;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.15, 0.55); b = if(k % 2, 0.65, 0.15);
    a = (0.4 + 0.5*min(q1 + q7*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c += float3(0.01, 0.01, 0.07);
""" + final(1.4) + "\n}"
    return p


def lazos_de_lissajous():
    p = nuevo("Lazos de Lissajous")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.035*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0;
    """
    p.pixel = """
    dx = -0.006*(x - 0.5)*(1 + q1);
    dy = 0.003*sin(x*8 + q4);
    """
    lis = """
    t = sample*6.2832;
    s = 0.85 + 0.3*q1 + 0.04*value1;
    x = 0.5 + 0.3*sin(t*{a} + q4)*s*q19*1.6*q18;
    y = 0.5 + 0.3*sin(t*{b} + q4*0.5)*s*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb}; a = 0.85;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=lis.format(a="3", b="4", r="1", g="0.12", bb="0.55")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=lis.format(a="5", b="2", r="1", g="0.55", bb="0.12")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.85, 0.97) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(uv.x, 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.2, 0.15, 0.4);
    c += float3(0.0, 0.01, 0.05);
""" + final(1.25) + "\n}"
    return p


def eco_recursivo():
    p = nuevo("Eco Recursivo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.006*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.4*sin(time*0.13);
    q5 = 1.5 - 0.15*q1;
    q10 = 0.2*cos(orb); q11 = 0.2*sin(orb);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 1; g = 0.35 + 0.3*q3; b = 0.7; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p + float2(q10, q11))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.6, 0.9);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.6, 0.75, 1.0));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*1.2 + GetBlur2(uv)*float3(0.6, 0.2, 0.8);
    c += float3(0.02, 0.01, 0.07);
""" + final(1.6) + "\n}"
    return p


PRESETS = [espejo_de_neon, tunel_de_medianoche, moire_nocturno, espirografo_de_seda,
           plasma_crepuscular, remolino_lento, lazos_de_lissajous, eco_recursivo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
