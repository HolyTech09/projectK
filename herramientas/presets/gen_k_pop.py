"""Genera los presets projectK de K-Pop.

Uso: python gen_k_pop.py   -> regenera todo en presets_projectK/K-Pop

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (rosa chicle, lila, azul hielo,
plateado), en el movimiento pulido con simetrias exactas y en los cambios de seccion rapidos
(q10 = seccion: cambia cada 8 golpes de bajo y salta de patron).
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro/forma; agudos (q3) -> destellos.

Tecnicas:
1. Caleidoscopio Chicle   - caleidoscopio exacto de 6/8/12 pliegues sobre feedback.
2. Tunel de Hielo         - tunel de anillos por zoom de feedback con giro por seccion.
3. Espirografo Lila       - hipotrocoides cuyo numero de lazos cambia con la seccion.
4. Moire Plateado         - interferencia de dos juegos de anillos concentricos (moire).
5. Plasma Glaseado        - plasma senoidal con rampa rosa/lila/hielo.
6. Espejo Cuadruple       - Rorschach de cuatro cuadrantes con curvas de Lissajous.
7. Remolino Coreografico  - vortice por pixel que arrastra chispas en espiral.
8. Facetas Radiales       - poligonos en simetria radial exacta con estela que se abre.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "K-Pop")
GENERO = "K-Pop"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.85, kt=0.72, refr=0.12, umbral=1.22):
    """Bloque per_frame comun. q1/q2/q3 graves/medios/agudos con caida, q6 cuenta de golpes,
    q7 envolvente del golpe, q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho,
    q10 seccion (0..3, cambia cada 8 golpes), q11 suavizado del cambio de seccion."""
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
    sec = int(cuenta/8) % 4;
    ss = ss + (sec - ss)*min(0.2*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = sec; q11 = ss;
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
def caleidoscopio_chicle():
    p = nuevo("Caleidoscopio Chicle")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = if(equal(sec,0), 6, if(equal(sec,1), 8, if(equal(sec,2), 12, 6)));
    zoom = 1.02 + 0.06*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.12*sin(t*3 + q4) + 0.04*value1 + 0.05*q1;
    x = 0.5 + rr*cos(t + q4*0.5)*q19*1.6;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.3 + 0.3*q3; b = 0.7; a = 0.45 + 0.55*min(q1, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    r = 0.7; g = 0.88; b = 1; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float seg = 6.2832/q5;
    float a = atan2(d.y, d.x) + q4*0.3;
    a = abs(frac(a/seg + 0.5) - 0.5)*seg;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.15, 0.4);
    c += float3(0.03, 0.01, 0.04);
""" + final(1.3, 0.5) + "\n}"
    return p


def tunel_de_hielo():
    p = nuevo("Tunel de Hielo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = if(band(sec, 1), -1, 1);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.05 + 0.08*q1 - 0.04*rad;
    rot = (0.03 + 0.06*q2)*q5*(1 - rad);
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    k = 4 + 2*q10;
    rr = 0.07 + 0.015*sin(t*k + q4*2) + 0.03*q1 + 0.01*value1;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.6 + 0.4*sin(q4); g = 0.8; b = 1; a = 0.9;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.03 + 0.02*rand(100)*0.01;
    x = 0.5 + rr*cos(t*3 + q4)*q19;
    y = 0.5 + rr*sin(t*3 + q4)*q19;
    r = 1; g = 0.4; b = 0.8; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.96, 0.99) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.25, 0.35);
    c += float3(0.02, 0.015, 0.04);
""" + final(1.3) + "\n}"
    return p


def espirografo_lila():
    p = nuevo("Espirografo Lila")
    p.base.update(decay=0.92, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    obj = 3 + q11*1.5;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa; q5 = obj;
    zoom = 1.0 + 0.04*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    curva = """
    t = sample*6.2832*{v};
    kk = q5 + {dk};
    dd = 0.7 + 0.3*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.25*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(v="2", dk="0", s="1", r="0.72", g="0.5", b="1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(v="1", dk="1", s="-1", r="1", g="0.35", b="0.72")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.92, 0.98) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.1, 0.06, 0.12);
    c += float3(0.02, 0.01, 0.03);
""" + final(1.2) + "\n}"
    return p


def moire_plateado():
    p = nuevo("Moire Plateado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q12 = 0.18*cos(fa)*(0.6 + 0.4*sin(q11*1.57));
    q13 = 0.12*sin(fa*1.3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.03*value1;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.5;
    y = 0.5 + rr*sin(t*3)*q19;
    r = 0.8; g = 0.6; b = 1; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 e1 = d - float2(q12, q13);
    float2 e2 = d + float2(q12, q13);
    float f = 40.0 + 6.0*q10;
    float v = sin(length(e1)*f - q5) + sin(length(e2)*f - q5);
    float lin = pow(abs(v*0.5), 6.0);
    float h = 0.5 + 0.5*sin(atan2(d.y, d.x)*2.0 + q4);
    float3 pal = lerp(float3(0.75, 0.8, 0.9), lerp(float3(1.0, 0.35, 0.7), float3(0.6, 0.85, 1.0), h), 0.5);
    float3 c = pal*(0.08 + 0.7*lin*(0.7 + 0.5*q1 + 0.3*q3));
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def plasma_glaseado():
    p = nuevo("Plasma Glaseado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q12 = 4.0 + 1.5*q11;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.9; g = 0.95; b = 1; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 s = abs(d);
    float v = sin(s.x*q12*2.0 + q4) + sin(s.y*q12*2.5 - q4*0.8)
            + sin(length(d)*12.0 - q5*2.0) + sin((s.x + s.y)*q12 + q4*1.3);
    float suave = 0.5 + 0.5*sin(v*1.2);
    float fino = pow(abs(sin(v*2.0)), 8.0);
    float3 pal = lerp(lerp(float3(1.0, 0.3, 0.68), float3(0.65, 0.45, 1.0), suave),
                      float3(0.6, 0.88, 1.0), saturate(sin(v*0.6 + q4)*0.5 + 0.5)*0.6);
    float3 c = pal*(0.22 + 0.25*suave + 0.45*fino*(0.6 + 0.6*q1));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def espejo_cuadruple():
    p = nuevo("Espejo Cuadruple")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    q5 = 2 + q10;
    zoom = 1.015 + 0.05*q1; rot = 0;
    """
    p.pixel = """
    dx = 0.008*sin(y*8 + q4)*(x - 0.5)*4;
    dy = 0.008*sin(x*8 - q4)*(y - 0.5)*4;
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.4*q1;
    x = 0.5 + sin(t*q5 + q4)*{ex}*s*q19*q18;
    y = 0.5 + sin(t*{fy} - q4*0.7)*{ey}*s*q19;
    r = {r}; g = {g} + 0.2*q3; b = {b}; a = 0.5 + 0.5*min(q1, 1);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(ex="0.5", ey="0.38", fy="3", r="1", g="0.3", b="0.72")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(ex="0.35", ey="0.42", fy="5", r="0.6", g="0.85", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.97) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float2 n = 0.5 - abs(uv - 0.5);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, n).xyz);
    c += GetBlur1(m)*float3(0.3, 0.2, 0.4);
    c += float3(0.02, 0.01, 0.03);
""" + final(1.3, 0.5) + "\n}"
    return p


def remolino_coreografico():
    p = nuevo("Remolino Coreografico")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q5 = if(band(sec, 1), -1, 1);
    q12 = (0.03 + 0.05*q2)*q5;
    zoom = 1.0;
    """
    p.pixel = """
    rot = q12*(1 - rad)*(1 - rad);
    zoom = 1.006 + 0.035*q1 - 0.02*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.6;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.6); g = if(k % 2, 0.35, 0.85) + 0.2*q3; b = 1 - 0.3*(k % 2);
    a = (0.4 + 0.6*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.985) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c += float3(0.03, 0.015, 0.045);
""" + final(1.4) + "\n}"
    return p


def facetas_radiales():
    p = nuevo("Facetas Radiales")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.03 + 0.07*q1;
    rot = 0.01*if(band(sec, 1), -1, 1);
    """
    p.figuras.append(Figura(lados=4, instancias=8, aditiva=True, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    dd = 0.3 + 0.06*q1;
    x = 0.5 + dd*cos(an)*q8;
    y = 0.5 + dd*sin(an)*q9;
    sides = 3 + q10;
    rad = 0.09 + 0.05*q1;
    ang = an + q4;
    r = 1; g = 0.35; b = 0.72; a = 0.7;
    r2 = 0.65; g2 = 0.45; b2 = 1; a2 = 0.1;
    border_r = 0.85; border_g = 0.9; border_b = 1; border_a = 0.4 + 0.6*q3;
    """))
    p.figuras.append(Figura(lados=6, instancias=1, aditiva=True, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.13 + 0.06*q1;
    ang = -q4*2;
    r = 0.6; g = 0.85; b = 1; a = 0.75;
    r2 = 0.9; g2 = 0.9; b2 = 1; a2 = 0;
    border_a = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.93, 0.965) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.24, 0.42);
    c += float3(0.02, 0.01, 0.03);
""" + final(1.4) + "\n}"
    return p


PRESETS = [caleidoscopio_chicle, tunel_de_hielo, espirografo_lila, moire_plateado,
           plasma_glaseado, espejo_cuadruple, remolino_coreografico, facetas_radiales]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
