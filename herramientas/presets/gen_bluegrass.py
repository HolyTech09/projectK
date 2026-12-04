"""Genera los presets projectK de Bluegrass (banjo, violin, mandolina, contrabajo).

Uso: python gen_bluegrass.py   -> regenera todo en presets_projectK/Bluegrass

Estilo: ABSTRACTO y PSICODELICO. El genero solo se nota en la paleta (verde pasto, madera clara,
azul), en el movimiento (giros vertiginosos como un violin, arpegios rapidisimos) y en el ritmo:
graves (q1) -> pulso/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> rafagas finas.

Tecnicas (una por preset):
1. Arpegio Vertiginoso   - espirografo de dos curvas con espejo cuadruple (Rorschach 4x).
2. Tunel de Rafagas      - tunel de zoom por pixel con rayos y anillos de chispas.
3. Moire de Cuerdas      - moire/interferencia de anillos de dos centros moviles (comp).
4. Plasma Pradera        - plasma de senos cruzados con bandas finas y feedback suave.
5. Remolino de Arco      - campo de vortice central que enrosca semillas en espirales.
6. Lissajous Rodado      - lissajous de alta frecuencia con eco de video espejado.
7. Fractal Trenzado      - recursion IFS de dos copias giradas en el warp.
8. Caleidoscopio Veloz   - caleidoscopio de seis gajos sobre feedback con chispas.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bluegrass")
GENERO = "Bluegrass"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.82, kt=0.66, refr=0.11, umbral=1.2):
    """Bloque per_frame comun (bluegrass: agudos con caida muy rapida, como rafagas de banjo).

    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variable dt = 60/fps.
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
def arpegio_vertiginoso():
    """Dos curvas de espirografo (verde y madera) con espejo cuadruple y estelas que se abren."""
    p = nuevo("Arpegio Vertiginoso")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.02 + 0.09*q2 + 0.05*q3)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.015 + 0.05*q1;
    rot = 0;
    """
    p.pixel = "rot = 0.03*sin(q4*0.3)*(1 - rad);"
    curva = """
    t = sample*6.2832*3;
    px = cos(t) + {d}*cos(t*{k} + q4);
    py = sin(t) - {d}*sin(t*{k} + q4);
    s = (0.30 + 0.06*q1 + 0.02*value1)/(1 + {d});
    x = 0.5 + px*s*q19*1.5*q18;
    y = 0.5 + py*s*q19;
    r = {r}; g = {g}; b = {b} + 0.4*q3;
    a = 0.8;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(d="0.7", k="4.33", r="0.35", g="1", b="0.25")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(d="1.1", k="-2.5", r="1", g="0.75", b="0.4")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.95, 0.93) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float2 m2 = 0.5 - abs(uv - 0.5);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.15, 0.35, 0.3) + GetBlur2(m)*float3(0.05, 0.08, 0.15);
""" + final(1.3) + "\n}"
    return p


def tunel_de_rafagas():
    """Tunel: zoom por pixel que late con el bajo; rayos verdes y anillos azules de chispas."""
    p = nuevo("Tunel de Rafagas")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.02 + 0.08*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.03*rad;
    rot = (0.06 + 0.12*q2)*(1.1 - rad);
    """
    p.olas.append(Ola(samples=640, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.02 + u*(0.4 + 0.1*q1)/q19;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.3, 0.95); g = if(k % 2, 1, 0.75); b = if(k % 2, 0.3, 0.45);
    a = (1 - u*0.6)*0.9*below(u, 0.97);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.04*q3 + value2*0.03;
    x = 0.5 + rr*cos(t*3 - q4*2)*q19;
    y = 0.5 + rr*sin(t*3 - q4*2)*q19;
    r = 0.4; g = 0.7; b = 1; a = 0.25 + 0.75*min(q3*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.98, 0.97) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.08, 0.15, 0.12);
    c += float3(0.0, 0.015, 0.02);
""" + final(1.3) + "\n}"
    return p


def moire_de_cuerdas():
    """Moire: anillos finos de dos centros que se mueven rapido; la interferencia vibra."""
    p = nuevo("Moire de Cuerdas")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.015 + 0.07*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*5 + q4*3)*q19*1.7;
    y = 0.5 + (0.3*cos(t*7 - q4*2) + value1*0.06)*q19;
    r = 0.9; g = 0.8; b = 0.5; a = 0.2 + 0.8*min(q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.35*sin(q4), 0.2*cos(q4*1.3));
    float2 c2 = float2(-0.35*sin(q4*0.7), -0.2*cos(q4*0.9));
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float a1 = 0.5 + 0.5*sin(r1*70.0 - q5*2.0);
    float a2 = 0.5 + 0.5*sin(r2*70.0 + q5*1.5);
    float m = a1*a2;
    float3 pal = lerp(float3(0.1, 0.55, 0.15), float3(0.15, 0.35, 0.85), 0.5 + 0.5*sin(r1*4.0 - r2*3.0 + q4));
    float3 c = pal*(0.15 + 0.6*m*(0.7 + 0.5*q1)) + float3(0.9, 0.7, 0.4)*pow(m, 6.0)*(0.15 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2) + "\n}"
    return p


def plasma_pradera():
    """Plasma: senos cruzados que fluyen; verde y azul con crestas color madera."""
    p = nuevo("Plasma Pradera")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.32*sin(t*2 - q4*1.4) + value1*0.08)*q19;
    r = 0.95; g = 0.8; b = 0.5; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*float3(0.9, 0.95, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 - q4*1.2) + sin(length(d)*12.0 - q5*2.0)
            + sin((d.x - d.y)*5.0 + q4*0.8);
    float suave = 0.5 + 0.5*sin(v*1.3 + q4*0.4);
    float fino = pow(abs(sin(v*2.5)), 12.0);
    float3 pal = lerp(float3(0.15, 0.6, 0.12), float3(0.1, 0.25, 0.8), suave);
    float3 c = pal*(0.25 + 0.3*q1) + float3(0.95, 0.75, 0.45)*fino*(0.3 + 0.7*q3);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.1) + "\n}"
    return p


def remolino_de_arco():
    """Vortice central: semillas en anillos que el giro enrosca en espirales; el violin (medios)
    lo acelera y el bajo lo aprieta."""
    p = nuevo("Remolino de Arco")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = 0.008 + 0.012*q2 + 0.004*q1;
    zoom = 1.0;
    """
    p.pixel = """
    ax = (x - 0.5); ay = (y - 0.5);
    d = ax*ax + ay*ay + 0.01;
    dx = -q10*ay/d*0.12;
    dy = q10*ax/d*0.12;
    zoom = 1.003 + 0.03*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 3, 0.3, 0.95); g = if(k % 3, 0.95, 0.75); b = if(k % 3, 0.35, 0.45) + 0.5*q3;
    a = (0.4 + 0.6*min(q1 + q3*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.975, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.0, 0.03, 0.05);
""" + final(1.5) + "\n}"
    return p


def lissajous_rodado():
    """Lissajous de alta frecuencia con eco de video espejado y zoom que respira."""
    p = nuevo("Lissajous Rodado")
    p.base.update(decay=0.92, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.5, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.1*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    nk = 3 + int(cuenta/8) % 4;
    q10 = nk;
    zoom = 0.99 + 0.05*q1;
    rot = 0.01 + 0.03*q2;
    """
    lis = """
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*q10 + q4{s})*q19*1.6*q18*(0.85 + 0.2*q1);
    y = 0.5 + 0.36*sin(t*(q10 + 1) - q4*0.7)*q19*(0.85 + 0.2*q1) + value1*0.02;
    r = {r}; g = {g}; b = {b}; a = 0.6 + 0.4*q3;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=lis.format(s="", r="0.3", g="1", b="0.3")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=lis.format(s="*1.3 + 1.57", r="0.3", g="0.5", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.25, 0.15);
""" + final(1.3) + "\n}"
    return p


def fractal_trenzado():
    """Recursion IFS: dos copias giradas y reducidas de la pantalla forman un atractor trenzado."""
    p = nuevo("Fractal Trenzado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.04*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.004 + 0.02*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.4*sin(time*0.19);
    q5 = 1.75 - 0.2*q1;
    dd = 0.22 + 0.04*sin(time*0.13);
    q10 = dd*cos(orb); q11 = dd*sin(orb);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 0.95; g = 0.8; b = 0.45 + 0.5*q3; a = 1;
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
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.55, 1.0, 0.6);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.6, 0.8, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv) + GetBlur2(uv)*float3(0.1, 0.3, 0.4);
    c += float3(0.0, 0.03, 0.04);
""" + final(1.7) + "\n}"
    return p


def caleidoscopio_veloz():
    """Caleidoscopio de seis gajos sobre feedback; chispas de agudos que estallan en rafagas."""
    p = nuevo("Caleidoscopio Veloz")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.06*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1;
    rot = 0.02 + 0.05*q2;
    """
    p.pixel = "dx = 0.004*sin(y*10 + q4); dy = 0.004*cos(x*8 - q4);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    k = rand(3);
    r = if(equal(k,0), 0.3, if(equal(k,1), 0.95, 0.3));
    g = if(equal(k,0), 1, if(equal(k,1), 0.75, 0.55));
    b = if(equal(k,0), 0.3, if(equal(k,1), 0.45, 1));
    a = 0.3 + 0.7*min(q3*1.5 + q1*0.3, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*5 + q4)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*5 + q4)*sin(t)*q19*2;
    r = 0.4; g = 1; b = 0.5; a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.96, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.15, 0.3, 0.3);
    c += float3(0.0, 0.02, 0.03);
""" + final(1.4) + "\n}"
    return p


PRESETS = [arpegio_vertiginoso, tunel_de_rafagas, moire_de_cuerdas, plasma_pradera,
           remolino_de_arco, lissajous_rodado, fractal_trenzado, caleidoscopio_veloz]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
