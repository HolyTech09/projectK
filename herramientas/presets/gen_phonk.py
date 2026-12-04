"""Genera los presets projectK de Phonk (phonk, drift phonk, cowbell phonk).

Uso: python gen_phonk.py   -> regenera todo en presets_projectK/Phonk

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (rojo, morado, blanco sobre negro), en el movimiento (derrapes:
giros rapidos que se disparan con el 808 y frenan con inercia, alternando sentido) y en el ritmo:
- graves (q1, 808)      -> pulso de escala/zoom y brillo;
- medios (q2)           -> giro y torsion de las curvas;
- agudos (q3, cencerro) -> chispas y detalle fino agresivo;
- q10 velocidad de derrape (con signo), q11 angulo acumulado del derrape.

Tecnicas de los 8:
1. Derrape de Espejo      - caleidoscopio de 6 gajos sobre curvas lissajous con estela.
2. Tunel Derrapado        - tunel en espiral por feedback con giro por pixel.
3. Plasma Morado          - plasma de interferencia en el comp.
4. Espirografo Sucio      - hipotrocoides con eco de video.
5. Moire Nocturno         - moire de dos rejillas de anillos que se deslizan.
6. Humo Giratorio         - campo de flujo con dos vortices que arrastran chispas.
7. Fractal Quemado        - recursion IFS de dos copias giradas en el warp.
8. Rayos Cromados         - estallido de rayos con separacion cromatica rojo/morado.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R*q19; q18 estira en x en formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Phonk")
GENERO = "Phonk"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.86, kt=0.70, refr=0.16, umbral=1.22):
    """Bloque per_frame comun: q1/q2/q3 envolventes, q6 cuenta de golpes, q7 ultimo golpe,
    q8/q9 aspecto de figuras, q19 de olas, q18 ancho; q10/q11 derrape."""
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
    sg = if(golpe, if(equal(cuenta % 2, 0), 1, -1), if(equal(sg, 0), 1, sg));
    dv = dv*pow(0.9, dt) + golpe*sg*(0.5 + 0.6*min(vb, 1));
    dr = dr + (0.004 + 0.05*dv)*dt;
    dr = dr - int(dr/62.832)*62.832;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = dv; q11 = dr;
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
def derrape_de_espejo():
    """Caleidoscopio de 6 gajos sobre dos lissajous (rojo y morado) que derrapan."""
    p = nuevo("Derrape de Espejo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.01 + 0.05*q1;
    rot = 0.06*q10;
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.35*q1 + 0.05*value1;
    x = 0.5 + 0.35*sin(t*{a} + q4)*s*q19*q18;
    y = 0.5 + 0.30*sin(t*{b} - q4*0.7 + q11)*s*q19;
    r = {r}; g = {g} + 0.4*q3; b = {bb}; a = 0.9;
    """
    p.olas.append(Ola(samples=400, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", r="1", g="0.05", bb="0.15")))
    p.olas.append(Ola(samples=400, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="5", r="0.6", g="0.1", bb="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.85, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float an = atan2(d.y, d.x) + q11*0.3;
    float r = length(d);
    float seg = 1.0472;
    an = abs(frac(an/seg)*seg - seg*0.5);
    float2 m = 0.5 + float2(cos(an), sin(an))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.05, 0.4);
""" + final(1.4) + "\n}"
    return p


def tunel_derrapado():
    """Tunel en espiral: la imagen se enrosca hacia afuera y el derrape tuerce el tunel."""
    p = nuevo("Tunel Derrapado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.012 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.12*q1 - 0.03*rad;
    rot = (0.05 + 0.25*q10)*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=320, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q1 + value1*0.03 + 0.015*sin(t*7 + q4*3);
    x = 0.5 + rr*cos(t + q11)*q19;
    y = 0.5 + rr*sin(t + q11)*q19;
    k = sin(t*4 + q4);
    r = 1; g = 0.05 + 0.6*q3*above(k, 0.7); b = 0.2 + 0.7*above(k, 0); a = 1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.88, 0.96) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.04, 0.25);
    c += float3(0.03, 0.0, 0.04);
""" + final(1.8, 0.35) + "\n}"
    return p


def plasma_morado():
    """Plasma de interferencia en negro/morado/rojo; el 808 empuja los anillos, el cencerro
    enciende las crestas en blanco."""
    p = nuevo("Plasma Morado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.18*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0.03*q10;
    """
    p.olas.append(Ola(samples=256, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*2 - q11) + value1*0.08)*q19;
    r = 0.7; g = 0.1; b = 1; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*float3(0.9, 0.8, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q11*0.2);
    float sa = sin(q11*0.2);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float r = length(d);
    float v = sin(d.x*8.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(r*14.0 - q5*2.0)
            + sin((d.x - d.y)*7.0 + q4*1.2);
    float fino = pow(abs(sin(v*2.0)), 12.0);
    float suave = 0.5 + 0.5*sin(v*1.2 + q4*0.4);
    float3 pal = lerp(float3(0.35, 0.0, 0.6), float3(0.9, 0.0, 0.12), suave);
    float3 c = pal*(0.12 + 0.6*fino*(0.7 + 0.5*q1)) + float3(0.8, 0.75, 0.9)*fino*q3*0.5;
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.2, 0.05, 0.3);
""" + final(1.2) + "\n}"
    return p


def espirografo_sucio():
    """Espirografo: dos hipotrocoides (blanco y rojo) con eco de video espejado."""
    p = nuevo("Espirografo Sucio")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 5.25, 7.5));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q12 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.05*q10;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q12 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.3*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.7*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="1", g="0.05", b="0.1")))
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="0.75", r="0.85", g="0.75", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.86, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.05, 0.3);
""" + final(1.2) + "\n}"
    return p


def moire_nocturno():
    """Moire: dos rejillas de anillos finos cuyos centros se deslizan y derrapan; su
    interferencia dibuja franjas que se mueven rapido."""
    p = nuevo("Moire Nocturno")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q12 = 0.18*cos(q11*0.5 + fa); q13 = 0.12*sin(q11*0.7);
    q14 = 34 + 10*q1;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 1; a = q3*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q12, q13));
    float r2 = length(d + float2(q12, q13));
    float a1 = 0.5 + 0.5*sin(r1*q14 - q4*3.0);
    float a2 = 0.5 + 0.5*sin(r2*q14 + q4*2.0);
    float m = a1*a2;
    float3 c = lerp(float3(0.5, 0.0, 0.8), float3(1.0, 0.05, 0.15), a1)*(pow(m, 1.2)*1.5 + 0.12);
    c *= 0.6 + 0.6*saturate(1.0 - length(d)*0.8);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def humo_giratorio():
    """Campo de flujo con dos vortices opuestos que giran como derrape; arrastran chispas rojas
    y moradas en espirales enlazadas."""
    p = nuevo("Humo Giratorio")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.005 + 0.02*q2 + 0.03*abs(q10))*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q12 = 0.5 + 0.2*cos(orb)*q8;  q13 = 0.5 + 0.2*sin(orb)*q9;
    q14 = 0.5 - 0.2*cos(orb)*q8;  q15 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.005*q1 + 0.006*abs(q10);
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q12; ay = y - q13; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q14; by = y - q15; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.6, 1); g = 0.05 + 0.5*q3; b = if(k % 2, 1, 0.15);
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.9, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.03, 0.0, 0.04);
""" + final(1.5) + "\n}"
    return p


def fractal_quemado():
    """Recursion IFS: cada cuadro la pantalla se vuelve dos copias suyas giradas; el angulo
    sigue el derrape y el 808 abre la escala."""
    p = nuevo("Fractal Quemado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q4 = 0.6 + q11*0.15 + 0.3*sin(time*0.2);
    q5 = 1.55 - 0.2*q1;
    q12 = 0.2*cos(time*0.13); q13 = 0.13*sin(time*0.17);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 1; g = 0.2 + 0.7*q3; b = 0.9; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q12, q13))*q5;
    float2 d2 = (p + float2(q12, q13))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.6, 0.7);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.75, 0.6, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.4, 0.05, 0.5);
    c += float3(0.06, 0.0, 0.08);
""" + final(2.2) + "\n}"
    return p


def rayos_cromados():
    """Estallido de rayos finos que giran con el derrape; separacion cromatica rojo/morado
    que se abre con el 808 y chispas blancas con el cencerro."""
    p = nuevo("Rayos Cromados")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.012*q1;
    zoom = 1.02 + 0.04*q1;
    rot = 0.08*q10;
    """
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*12);
    u = sample*12 - k;
    an = k*0.5236 + q11*0.5 + 0.2*sin(q4 + k);
    rr = 0.03 + u*(0.5 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.85*q3; b = if(k % 2, 1, 0.2); a = (1 - u*0.5)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=150, grueso=False, puntos=True, por_punto="""
    an = rand(6283)*0.001; rr = rand(1000)*0.0005;
    x = 0.5 + rr*cos(an)*q18; y = 0.5 + rr*sin(an);
    r = 1; g = 1; b = 1; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.82, 0.95) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = uv - 0.5;
    float cr = tex2D(sampler_main, 0.5 + d*(1.0 + q5)).x;
    float cg = tex2D(sampler_main, uv).y;
    float cb = tex2D(sampler_main, 0.5 + d*(1.0 - q5)).z;
    float3 c = float3(cr, cg, cb) + GetBlur1(uv)*float3(0.3, 0.03, 0.35);
""" + final(1.3) + "\n}"
    return p


PRESETS = [derrape_de_espejo, tunel_derrapado, plasma_morado, espirografo_sucio,
           moire_nocturno, humo_giratorio, fractal_quemado, rayos_cromados]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
