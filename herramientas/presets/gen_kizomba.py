"""Genera los presets projectK de Kizomba.

Uso: python gen_kizomba.py   -> regenera todo en presets_projectK/Kizomba

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos). Nada figurativo.
El genero se nota en la paleta (vino, rosa, dorado), en el movimiento lento y sensual con un
balanceo suave de pendulo, y en el bajo profundo que empuja escala, zoom y brillo.
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> destellos.
- q10 balanceo: pendulo lento cuya fase avanza mas con el bajo.

Tecnicas de los 8 presets:
1. Espejo de Vino: curvas en espejo izquierda/derecha (Rorschach) con estelas que suben.
2. Tunel de Seda: tunel en espiral por feedback con zoom por pixel y giro que se mece.
3. Plasma Rosado: plasma de interferencia senoidal en el comp.
4. Espirografo Dorado: hipotrocoides abiertos con eco de video en espejo.
5. Moire Lento: anillos concentricos de dos centros que se cruzan (moire).
6. Caleidoscopio Carmesi: simetria angular de 6 gajos sobre feedback que gira.
7. Marea Profunda: campo de flujo liquido que arrastra chispas (estelas de tinta).
8. Pendulo de Luz: cintas de lissajous que se mecen con estelas largas y zoom hacia afuera.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R con R*q19; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Kizomba")
GENERO = "Kizomba"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.90, kt=0.80, refr=0.3, umbral=1.2):
    """Bloque per_frame comun (kizomba: caidas lentas, bajo profundo).
    q1 graves, q2 medios, q3 agudos, q7 envolvente del golpe, q8/q9 aspecto de figuras,
    q19 aspecto de olas, q18 factor de ancho, q10 balanceo (-1..1), q11 fase del balanceo."""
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
    vg = if(golpe, 1, vg*pow({kb}, dt));
    fb = fb + (0.012 + 0.03*vb)*dt;
    fb = fb - int(fb/{DOSPI*10})*{DOSPI*10};
    q1 = vb; q2 = vm; q3 = vt; q7 = vg;
    q10 = sin(fb); q11 = fb;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_de_vino():
    p = nuevo("Espejo de Vino")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.01 + 0.05*q1;
    rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*7 + q11)*sx2;
    dy = -0.003 - 0.006*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q11*0.5);
    w = sin(t*{c} - q4*0.5) + 0.25*sin(t*4 + q11);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + (u*{ex}*q18*s + 0.05*q10)*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g} + 0.3*q3; b = {bb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.7", ey="0.32",
                                             r="0.85", g="0.05", bb="0.25")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="1", c="2", ex="0.5", ey="0.36",
                                             r="1", g="0.45", bb="0.6")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.78, 0.86) - 0.025;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.4, 0.1, 0.18) + GetBlur2(m)*float3(0.14, 0.02, 0.05);
""" + final(1.25) + "\n}"
    return p


def tunel_de_seda():
    p = nuevo("Tunel de Seda")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.07*q1 - 0.025*rad;
    rot = (0.05 + 0.06*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*4);
    u = sample*4 - k;
    an = k*1.5708 + q4 + u*1.2*q10;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.35, 0.7); b = if(k % 2, 0.55, 0.25); a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 1; g = 0.8; b = 0.45; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.86, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.18, 0.05, 0.09);
    c += float3(0.025, 0.0, 0.01);
""" + final(1.3) + "\n}"
    return p


def plasma_rosado():
    p = nuevo("Plasma Rosado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.4*sin(t*2 + q4) + 0.04*q10)*q19*1.8;
    y = 0.5 + (0.32*sin(t*3 - q4) + value1*0.06)*q19;
    r = 1; g = 0.7; b = 0.35; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*float3(0.95, 0.85, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*5.0 + q4 + q10*0.8) + sin(d.y*7.0 - q4*0.7) + sin(r*(11.0 - 3.0*q1) - q11*1.5)
            + sin((d.x - d.y)*5.0 + q4*1.2);
    float fino = pow(abs(sin(v*1.8)), 8.0);
    float suave = 0.5 + 0.5*sin(v*1.0 + q4*0.4);
    float3 pal = lerp(float3(0.45, 0.02, 0.12), float3(1.0, 0.45, 0.6), suave);
    float3 c = pal*(0.14 + 0.7*fino*(0.6 + 0.5*q3 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.75, 0.4);
""" + final(1.2) + "\n}"
    return p


def espirografo_dorado():
    p = nuevo("Espirografo Dorado")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01*q10;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = {k} + 0.3*sin(q4*0.2);
    dd = 0.8 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + (0.08*q10 + px*sc*1.7*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", k="3.5", r="1", g="0.72", b="0.25")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", k="5.25", r="0.9", g="0.2", b="0.4")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.88, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.12, 0.03, 0.05);
    c += float3(0.02, 0.0, 0.008);
""" + final(1.1) + "\n}"
    return p


def moire_lento():
    p = nuevo("Moire Lento")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q12 = 0.25*sin(q4*0.7) + 0.12*q10; q13 = 0.12*cos(q4*0.5);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.8; b = 0.5; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q12, q13));
    float r2 = length(d + float2(q12, q13));
    float f = 34.0 - 6.0*q1;
    float a1 = 0.5 + 0.5*sin(r1*f - q11*2.0);
    float a2 = 0.5 + 0.5*sin(r2*f + q11*2.0);
    float m = a1*a2;
    float3 pal = lerp(float3(0.4, 0.02, 0.1), float3(1.0, 0.5, 0.62), m);
    pal = lerp(pal, float3(1.0, 0.78, 0.35), pow(m, 6.0));
    float3 c = pal*(0.35 + 0.4*m) + tex2D(sampler_main, uv).xyz;
""" + final(1.1) + "\n}"
    return p


def caleidoscopio_carmesi():
    p = nuevo("Caleidoscopio Carmesi")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.015 + 0.05*q1;
    rot = 0.012*q10;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*sin(t*3 + q4) + 0.12*q1 + value1*0.04;
    x = 0.5 + (0.1*cos(q4*0.7) + rr*cos(t))*q19;
    y = 0.5 + (0.1*sin(q4*0.9) + rr*sin(t*2))*q19;
    r = 1; g = 0.35 + 0.4*q3; b = 0.45; a = 0.3 + 0.7*min(q1 + q7*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.86, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3 + 0.4*q2;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 k = float2(cos(a), sin(a))*r*(1.0 - 0.3*min(q1, 1.0))*aspect.yx + 0.5;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.35, 0.08, 0.12);
    c += float3(0.03, 0.0, 0.01)*(1.0 - r);
""" + final(1.8, 0.8) + "\n}"
    return p


def marea_profunda():
    p = nuevo("Marea Profunda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.006*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*2.0 + q11);
    dx = q5*(sin(a1)*cos(b1) + 0.4*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*7 - q4));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.3 + 0.4*q3; b = 0.4;
    a = 0.6 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.99, 0.975, 0.98) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(c, float3(0.5, 0.3, 0.2))*1.5), 1.4)*1.6;
    float3 col = lerp(float3(0.5, 0.02, 0.12), float3(1.0, 0.45, 0.6), saturate(l*1.5));
    col = lerp(col, float3(1.0, 0.8, 0.4), saturate(l*1.5 - 1.0));
    c = col*saturate(l*2.0) + GetBlur1(uv)*float3(0.3, 0.05, 0.1);
""" + final(1.5) + "\n}"
    return p


def pendulo_de_luz():
    p = nuevo("Pendulo de Luz")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.008 + 0.04*q1;
    rot = 0.006*q10;
    dx = 0.002*q10;
    """
    cinta = """
    t = sample*6.2832;
    x = 0.5 + (0.42*sin(t*{fx} + q4*{s}) + 0.08*q10)*q19*q18;
    y = 0.5 + (0.36*sin(t*{fy} + q4*0.6) + 0.05*value1)*q19*(0.9 + 0.2*q1);
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.3*q3;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.5,
                      por_punto=cinta.format(fx="3", fy="2", s="1", r="1", g="0.7", b="0.3")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.5,
                      por_punto=cinta.format(fx="2", fy="5", s="-0.8", r="0.9", g="0.15", b="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.9, 0.93) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.3, 0.08, 0.14);
    c += float3(0.02, 0.0, 0.008);
""" + final(1.3) + "\n}"
    return p


PRESETS = [espejo_de_vino, tunel_de_seda, plasma_rosado, espirografo_dorado,
           moire_lento, caleidoscopio_carmesi, marea_profunda, pendulo_de_luz]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
