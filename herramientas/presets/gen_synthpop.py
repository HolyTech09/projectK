"""Genera los presets projectK de Synthpop (synthpop, new wave, electro de los 80).

Uso: python gen_synthpop.py   -> regenera todo en presets_projectK/Synthpop

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles, interferencia). El genero se nota solo en la paleta (cian, magenta, plateado),
en el movimiento limpio y escalonado (arpegios: la fase salta por pasos con cada golpe) y en un
pulso brillante pero sin destellos blancos de pantalla completa.
- graves (q1) -> escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> chispa fina;
- q6 cuenta golpes; q10 = paso del arpegio (0..3) suavizado.

Las 8 tecnicas:
1. Caleidoscopio Arpegiado: curvas de Lissajous reflejadas en 4 ejes (espejo en el comp).
2. Tunel de Neon: tunel de feedback con zoom por pixel y anillo que late.
3. Moire Cromado: interferencia de dos familias de anillos concentricos desplazados.
4. Espirografo Digital: hipotrocoides cuyo numero de lazos salta por pasos de arpegio.
5. Plasma Sintetico: plasma senoidal con rampa cian-magenta-plata.
6. Pulso Orbital: figuras multi-instancia en orbita con estelas giratorias.
7. Barrido de Fase: ondas de interferencia que se desplazan con feedback lateral.
8. Remolino Plateado: campo de vortices que enrosca chispas plateadas.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Synthpop")
GENERO = "Synthpop"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.15, umbral=1.2):
    """Bloque per_frame comun: q1/q2/q3 envolventes, q6 cuenta, q7 ultimo golpe,
    q8/q9 aspecto de figuras, q19 de olas, q18 ancho, q10 paso de arpegio suavizado."""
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
    paso = cuenta % 4;
    ps = ps + (paso - ps)*min(0.25*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = ps;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


def caleidoscopio_arpegiado():
    p = nuevo("Caleidoscopio Arpegiado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa + q10*1.5708;
    zoom = 1.015 + 0.05*q1; rot = 0.004 + 0.02*q2;
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.3*q1;
    x = 0.5 + 0.38*sin(t*{a} + q4)*s*q19*q18;
    y = 0.5 + 0.36*sin(t*{b} - q4*0.7)*s*q19;
    r = {r}; g = {g}; b = 1; a = 0.85;
    """
    p.olas.append(Ola(samples=400, aditiva=True, por_punto=curva.format(a="3", b="2", r="0.05", g="0.9")))
    p.olas.append(Ola(samples=400, aditiva=True, por_punto=curva.format(a="5", b="4", r="1", g="0.15")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.93, 0.96) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 - abs(uv - 0.5);
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.25, 0.3, 0.4);
    c += float3(0.4, 0.45, 0.5)*q3*GetBlur2(m);
""" + final(1.3) + "\n}"
    return p


def tunel_de_neon():
    p = nuevo("Tunel de Neon")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.03*rad;
    rot = 0.03*sin(q4) + 0.04*q2*(1 - rad);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    k = 4 + q10;
    rr = (0.12 + 0.06*q1)*(1 + 0.25*cos(t*k + q4)) + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    m = 0.5 + 0.5*sin(t*2 + q4);
    r = m; g = 1 - m*0.8; b = 1; a = 0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.97, 0.99) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.3, 0.4);
    c += float3(0.01, 0.015, 0.03);
""" + final(1.3) + "\n}"
    return p


def moire_cromado():
    p = nuevo("Moire Cromado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t + q4)*q19*q18;
    y = 0.5 + (0.3*cos(t*2) + value1*0.1)*q19;
    r = 0.8; g = 0.85; b = 0.9; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(0.18*cos(q4), 0.12*sin(q4*1.3))*(1.0 + 0.4*q10);
    float r1 = length(d - o);
    float r2 = length(d + o);
    float a1 = step(0.0, sin(r1*60.0 - q5));
    float a2 = step(0.0, sin(r2*60.0 - q5));
    float m = abs(a1 - a2);
    float3 pal = lerp(float3(0.0, 0.8, 1.0), float3(1.0, 0.1, 0.8), 0.5 + 0.5*sin(r1*4.0 - q4));
    float3 c = pal*m*(0.35 + 0.3*q1) + tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.2) + "\n}"
    return p


def espirografo_digital():
    p = nuevo("Espirografo Digital")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1; rot = 0.01 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*3;
    kk = 3 + q10 + {dk};
    dd = 0.7 + 0.2*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.38 + 0.06*q1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18*1.3;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.6 + 0.2*q1;
    """
    p.olas.append(Ola(samples=500, aditiva=True, por_punto=epi.format(s="1", dk="0.33", r="0.1", g="0.9", b="1")))
    p.olas.append(Ola(samples=500, aditiva=True, por_punto=epi.format(s="-1", dk="1.5", r="1", g="0.1", b="0.8")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.94, 0.95, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.05, 0.07, 0.1);
""" + final(1.2) + "\n}"
    return p


def plasma_sintetico():
    p = nuevo("Plasma Sintetico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.85; g = 0.9; b = 1; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*7.0 - q4*1.2) + sin(length(d)*12.0 - q5)
            + sin((d.x - d.y)*5.0 + q4*0.7 + q10*1.57);
    float s = 0.5 + 0.5*sin(v*1.4);
    float3 pal = lerp(float3(0.0, 0.7, 0.95), float3(0.95, 0.05, 0.75), s);
    pal = lerp(pal, float3(0.8, 0.85, 0.9), pow(abs(sin(v*3.0)), 12.0)*0.8);
    float3 c = pal*(0.3 + 0.25*q1) + tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def pulso_orbital():
    p = nuevo("Pulso Orbital")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.008 + 0.04*q2)*dt;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    zoom = 1.02 + 0.05*q1; rot = 0.02 + 0.03*q2;
    """
    fig = """
    an = instance/num_inst*6.2832 + q4*{s} + q10*0.785;
    rr = {rr} + 0.05*q1;
    x = 0.5 + rr*cos(an)*q8*q18;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.06 + 0.04*q1 + 0.01*q3;
    ang = q4;
    """
    p.figuras.append(Figura(lados=4, instancias=8, r=0.0, g=0.9, b=1.0, a=0.9, r2=0.0, g2=0.3, b2=0.6, a2=0.5,
                            por_cuadro=fig.format(s="1", rr="0.3")))
    p.figuras.append(Figura(lados=3, instancias=6, r=1.0, g=0.1, b=0.85, a=0.9, r2=0.4, g2=0.0, b2=0.4, a2=0.5,
                            por_cuadro=fig.format(s="-1.5", rr="0.16")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.975, 0.98, 0.99) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.3, 0.4);
    c += float3(0.01, 0.012, 0.02);
""" + final(1.3) + "\n}"
    return p


def barrido_de_fase():
    p = nuevo("Barrido de Fase")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.015 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.006 + 0.01*q1;
    dy = 0.006*sin(x*8 + q4);
    """
    onda = """
    x = sample;
    y = 0.5 + ({amp}*sin(sample*{f}*6.2832 + q4*{s} + q10*1.57) + value1*0.08)*q19;
    r = {r}; g = {g}; b = 1; a = 0.7 + 0.3*q1;
    """
    p.olas.append(Ola(samples=300, aditiva=True, por_punto=onda.format(amp="0.3", f="2", s="1", r="0.05", g="0.9")))
    p.olas.append(Ola(samples=300, aditiva=True, por_punto=onda.format(amp="0.25", f="3", s="-1.3", r="1", g="0.15")))
    p.olas.append(Ola(samples=300, aditiva=True, por_punto=onda.format(amp="0.18", f="5", s="0.7", r="0.8", g="0.85")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.95, 0.96, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
    float l = 0.5 + 0.5*sin(uv.y*texsize.y*0.5);
    c *= 0.85 + 0.15*l;
""" + final(1.3) + "\n}"
    return p


def remolino_plateado():
    p = nuevo("Remolino Plateado")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q11 = 0.5 + 0.2*cos(orb)*q8; q12 = 0.5 + 0.2*sin(orb)*q9;
    q13 = 0.5 - 0.2*cos(orb)*q8; q14 = 0.5 - 0.2*sin(orb)*q9;
    q15 = 0.004 + 0.005*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q11; ay = y - q12; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q13; by = y - q14; d2 = bx*bx + by*by + 0.008;
    dx = q15*(-ay/d1 + by/d2);
    dy = q15*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.03*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.785 + q4*2;
    rr = 0.04 + u*0.42;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.8, 0.1); g = 0.85; b = 1;
    r = if(equal(k % 4, 1), 1, r); g = if(equal(k % 4, 1), 0.15, g);
    a = (0.4 + 0.5*min(q1 + q3, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.97, 0.975, 0.985) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c += float3(0.03, 0.035, 0.05);
""" + final(1.4) + "\n}"
    return p


PRESETS = [caleidoscopio_arpegiado, tunel_de_neon, moire_cromado, espirografo_digital,
           plasma_sintetico, pulso_orbital, barrido_de_fase, remolino_plateado]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
