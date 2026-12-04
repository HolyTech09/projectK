"""Genera los presets projectK de Electro (electro funk robotico, 808, vocoder).

Uso: python gen_electro.py   -> regenera todo en presets_projectK/Electro

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (verde fosforo, rojo, negro), en el movimiento angular y
robotico (giros que saltan por pasos de 45 grados en cada golpe y frenan en seco) y en la
respuesta al ritmo: graves (808) -> pulso de escala/zoom/brillo; medios (vocoder) -> giro y
forma; agudos -> chispas finas.

Tecnicas (una por preset):
1. Rejilla Fosforo: moire de dos rejillas cuadradas que giran por pasos.
2. Tunel Cuadrado: tunel de feedback con distancia de Chebyshev (anillos cuadrados).
3. Espirografo Escalonado: lissajous de fase cuantizada con estelas.
4. Plasma Pixelado: plasma de interferencia cuantizado en bloques.
5. Caleidoscopio Octogonal: plegado de ocho espejos sobre el feedback.
6. Vortice Robotico: remolino de malla cuyo giro salta por pasos.
7. Interferencia Cuadrada: dos focos de ondas cuadradas que interfieren.
8. Recursion Poligonal: poligonos instanciados en feedback con zoom y giro escalonado.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19; en figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Electro")
GENERO = "Electro"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.72, refr=0.16, umbral=1.22):
    """Bloque per_frame comun. q1 graves, q2 medios, q3 agudos, q6 cuenta de golpes,
    q7 envolvente del golpe, q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho.
    q20 = giro escalonado (salta 45 grados por golpe, llega rapido y frena)."""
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
    reloj = reloj + dt/60;
    paso = cuenta + int(reloj/2.5);
    paso = paso - int(paso/240)*240;
    obj = paso*0.7854;
    gs = gs - above(gs - obj, 90)*188.496;
    gs = gs + (obj - gs)*min(0.35*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q20 = gs;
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


SEMILLA = """
    t = sample*6.2832;
    k = int(sample*4);
    u = sample*4 - k;
    rr = (0.22 + 0.08*q1 + value1*0.04)/q19;
    cxx = if(equal(k,0), -1+2*u, if(equal(k,1), 1, if(equal(k,2), 1-2*u, -1)));
    cyy = if(equal(k,0), -1, if(equal(k,1), -1+2*u, if(equal(k,2), 1, 1-2*u)));
    ca = cos(q20); sa = sin(q20);
    x = 0.5 + (cxx*ca - cyy*sa)*rr*q19;
    y = 0.5 + (cxx*sa + cyy*ca)*rr*q19;
    """


# ---------------------------------------------------------------------------
def rejilla_fosforo():
    p = nuevo("Rejilla Fosforo")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.01 + 0.04*q1; rot = 0;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=SEMILLA + "r = 0.2 + 0.6*q7; g = 1; b = 0.3; a = 0.8;"))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.97, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q20*0.25);
    float sa = sin(q20*0.25);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float s1 = 18.0 + 3.0*q1;
    float g1 = step(0.82, abs(sin(d.x*s1))) + step(0.82, abs(sin(d.y*s1)));
    float g2 = step(0.82, abs(sin(e.x*(s1 + 1.5) + q4))) + step(0.82, abs(sin(e.y*(s1 + 1.5) - q4)));
    float m = saturate(g1)*saturate(g2);
    float3 c = float3(0.05, 0.6, 0.15)*m*(0.4 + 0.5*q2) + float3(0.5, 0.02, 0.02)*saturate(g1 - g2)*0.25;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.4, 0.1);
""" + final(1.3) + "\n}"
    return p


def tunel_cuadrado():
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q10 = (cuenta % 2)*2 - 1;
    zoom = 1.0;
    """
    p.pixel = """
    ex = abs(x - 0.5)*2; ey = abs(y - 0.5)*2;
    ch = max(ex, ey);
    zoom = 1.04 + 0.08*q1 - 0.03*ch;
    rot = 0.03*q10*(0.3 + q2)*(1 - ch*0.7);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=SEMILLA.replace("0.22 + 0.08*q1", "0.06 + 0.04*q1") +
                      "r = 1; g = 0.15 + 0.7*q3; b = 0.1; a = 0.9;"))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.08;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.08;
    r = 0.2; g = 1; b = 0.3; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.94, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.3, 0.1);
    c = float3(c.r, c.g*1.1, c.b*0.5) + float3(0.0, 0.02, 0.0);
""" + final(1.3) + "\n}"
    return p


def espirografo_escalonado():
    p = nuevo("Espirografo Escalonado")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q5 = int(fa*4)/4;
    zoom = 1.0 + 0.03*q1;
    rot = 0;
    """
    curva = """
    t = sample*6.2832;
    ts = int(t*{n})/{n};
    px = sin(ts*{a} + q5);
    py = sin(ts*{b} + q20*0.5);
    s = 0.36 + 0.07*q1 + 0.02*value1;
    x = 0.5 + px*s*q18*q19*1.4;
    y = 0.5 + py*s*q19*1.1;
    r = {r}; g = {g} + 0.2*q3; b = {bb}; a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(n="9", a="3", b="4", r="0.15", g="1", bb="0.25")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(n="7", a="5", b="2", r="1", g="0.08", bb="0.05")))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*float3(0.95, 0.96, 0.85) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur2(uv)*float3(0.1, 0.15, 0.03);
""" + final(1.3) + "\n}"
    return p


def plasma_pixelado():
    p = nuevo("Plasma Pixelado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 24 + 8*(cuenta % 3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    x = sample;
    y = 0.5 + value1*0.25;
    r = 0.2; g = 1; b = 0.3; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 b = d*q10;
    b = (b - frac(b))/q10;
    float r = max(abs(b.x), abs(b.y));
    float v = sin(b.x*8.0 + q4) + sin(b.y*10.0 - q4*0.7) + sin(r*20.0 - q5*2.0);
    float fino = pow(abs(sin(v*1.7)), 6.0);
    float lado = step(0.0, sin(v*0.8 + q4));
    float3 pal = lerp(float3(0.9, 0.05, 0.03), float3(0.1, 1.0, 0.2), lado);
    float3 c = pal*(0.06 + 0.6*fino*(0.6 + 0.5*q1 + 0.4*q3));
    c += tex2D(sampler_main, uv).xyz*float3(0.4, 1.0, 0.4);
""" + final(1.2) + "\n}"
    return p


def caleidoscopio_octogonal():
    p = nuevo("Caleidoscopio Octogonal")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.015 + 0.05*q1;
    rot = 0.01*sin(q20);
    """
    p.pixel = "dx = 0.004*sin(y*12 + q4); dy = 0.004*cos(x*10 - q4);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample;
    x = 0.5 + (0.05 + t*0.3)*cos(q4*2 + t*3)*q19*(1 + 0.3*q1);
    y = 0.5 + (0.05 + t*0.3)*sin(q4*3 - t*2)*q19*(1 + 0.3*q1) + value1*0.03;
    r = 1; g = 0.1 + 0.8*t*q3; b = 0.05; a = 1;
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample;
    x = 0.5 + (0.08 + t*0.4)*cos(-q4*2.5 + t*5)*q19*1.3;
    y = 0.5 + (0.08 + t*0.4)*sin(q4*1.7 + t*4)*q19*1.3;
    r = 0.15; g = 1; b = 0.25; a = 0.5 + 0.5*min(q1, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.2; g = 1; b = 0.3; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.985, 0.92) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float an = atan2(d.y, d.x) + q20*0.5;
    float rr = length(d);
    float seg = 0.7854;
    float a2 = an/seg;
    a2 = abs(frac(a2*0.5)*2.0 - 1.0)*seg;
    float2 m = 0.5 + float2(cos(a2), sin(a2))*rr*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*1.5 + GetBlur1(m)*float3(0.5, 0.7, 0.2) + GetBlur2(m)*float3(0.3, 0.4, 0.1);
    c = float3(c.r, c.g, c.b*0.4) + float3(0.0, 0.03, 0.0);
""" + final(2.0) + "\n}"
    return p


def vortice_robotico():
    p = nuevo("Vortice Robotico")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    dg = q20 - gprev; gprev = q20;
    q10 = min(max(dg*3, -0.3), 0.3);
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.01 + 0.03*q2 + q10)*(1.1 - rad);
    zoom = 1.01 + 0.1*q1 - 0.02*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q20;
    rr = 0.03 + u*(0.4 + 0.1*q1)/q19;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.1); g = if(k % 2, 0.1, 1); b = 0.1; a = (0.3 + 0.7*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.95, 0.85) - 0.014;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.25, 0.05);
    c += float3(0.0, 0.015, 0.0);
""" + final(1.3, 0.7) + "\n}"
    return p


def interferencia_cuadrada():
    p = nuevo("Interferencia Cuadrada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = fb;
    q10 = 0.35*cos(orb + q20*0.2); q11 = 0.2*sin(orb*1.3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.3; b = 0.2; a = 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a = abs(d - float2(q10, q11));
    float2 b = abs(d + float2(q10, q11));
    float r1 = max(a.x, a.y);
    float r2 = max(b.x, b.y);
    float w1 = step(0.0, sin(r1*30.0 - q4*2.0));
    float w2 = step(0.0, sin(r2*30.0 - q4*2.0));
    float x1 = abs(w1 - w2);
    float3 c = lerp(float3(0.7, 0.03, 0.02), float3(0.05, 0.85, 0.2), w1)*x1*(0.35 + 0.35*min(q1, 1.0));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def recursion_poligonal():
    p = nuevo("Recursion Poligonal")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.03 + 0.07*q1;
    rot = 0.02*sin(q20*2);
    """
    p.figuras.append(Figura(lados=3, instancias=6, aditiva=True, rad=0.1, a=0.0, a2=0.0,
                            borde_a=0.0, por_cuadro="""
    an = instance*1.0472 + q20;
    x = 0.5 + 0.28*cos(an)*q8;
    y = 0.5 + 0.28*sin(an)*q9;
    rad = 0.05 + 0.05*q1;
    ang = q20 + instance;
    r = if(instance % 2, 1, 0.1); g = if(instance % 2, 0.1, 1); b = 0.05; a = 0.35 + 0.4*min(q1, 1);
    r2 = r; g2 = g; b2 = b; a2 = 0;
    border_r = r; border_g = g; border_b = b; border_a = 0.9;
    """))
    p.figuras.append(Figura(lados=4, instancias=1, aditiva=True, rad=0.1, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.04 + 0.08*q1 + 0.03*q2;
    ang = -q20 + 0.7854;
    r = 0.1; g = 0.8; b = 0.2; a = 0.2 + 0.5*q3;
    border_r = 0.2; border_g = 1; border_b = 0.3; border_a = 0.4 + 0.6*q3;
    """))
    p.pixel = "rot = rot + 0.02*q2*(rad - 0.3);"
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.975, 0.85) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.4, 0.08) + GetBlur2(uv)*float3(0.2, 0.25, 0.04);
""" + final(1.6, 0.5) + "\n}"
    return p


PRESETS = [rejilla_fosforo, tunel_cuadrado, espirografo_escalonado, plasma_pixelado,
           caleidoscopio_octogonal, vortice_robotico, interferencia_cuadrada, recursion_poligonal]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
