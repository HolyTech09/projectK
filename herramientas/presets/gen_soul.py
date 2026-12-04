"""Genera los presets projectK de Soul (soul, R&B clasico, gospel, Motown).

Uso: python gen_soul.py   -> regenera todo en presets_projectK/Soul

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (vino, ambar, dorado), en un movimiento calido y sin prisa, y en
como responde al ritmo:
- graves (q1)  -> pulso de escala/zoom y brillo;
- medios (q2)  -> giro y forma; q20 es la "voz que crece": envolvente lenta de los medios
  sostenidos que abre las figuras a lo largo de una frase;
- agudos (q3)  -> destellos finos.

Tecnicas (una por preset):
1. Caleidoscopio Ambar   - plegado angular de 6 gajos en el comp sobre una curva en feedback.
2. Tunel Tibio           - tunel por zoom de feedback con anillos que nacen del centro.
3. Plasma Dorado         - plasma de senos lentos con bandas finas de isolinea.
4. Moire del Alma        - interferencia de dos familias de anillos concentricos que se separan.
5. Espirografo Vino      - dos hipotrocoides abiertos con eco de video y estelas giratorias.
6. Remolino Lento        - remolino por rot dependiente del radio que enrosca chispas.
7. Lissajous Creciente   - curva de Lissajous con espejo cuadruple; la voz la abre.
8. Poligonos en Eco      - poligonos concentricos (figuras con instancias) que dejan ecos.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va con R*q19; en
figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Soul")
GENERO = "Soul"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.9, kt=0.78, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (soul: caidas mas lentas que la salsa).

    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho, q20 voz que crece.
    """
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
    objv = min(max((mid_att - 0.85)*1.6, 0), 1);
    voz = voz + (objv - voz)*min(0.025*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q20 = voz;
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
def caleidoscopio_ambar():
    p = nuevo("Caleidoscopio Ambar")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.015 + 0.05*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = "zoom = zoom + 0.01*sin(rad*8 - q4*2);"
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.12*q20 + 0.08*sin(t*5 + q4) + value1*0.05 + 0.05*q1;
    x = 0.5 + rr*cos(t + q4*0.5)*q19*1.4;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.5 + 0.3*q3; b = 0.1; a = 0.45 + 0.55*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.88, 0.85) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2 + q7*0.25;
    r = r*(1.0 - 0.15*q1);
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.5, 0.15, 0.1);
    c += float3(0.05, 0.0, 0.015);
""" + final(1.4) + "\n}"
    return p


def tunel_tibio():
    p = nuevo("Tunel Tibio")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 + 0.02*q20 - 0.02*rad;
    rot = (0.03 + 0.05*q2)*sin(q4*0.3 + 0.8);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q1 + value1*0.02 + 0.02*sin(t*6 + q4*3);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.6 + 0.2*sin(q4); b = 0.15 + 0.3*q3; a = 0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.86, 0.84) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.4, 0.08, 0.12);
    c += float3(0.04, 0.0, 0.015);
""" + final(1.3) + "\n}"
    return p


def plasma_dorado():
    p = nuevo("Plasma Dorado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.85; b = 0.5; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*9.0 - q5)
            + sin((d.x - d.y)*4.0 + q4*1.2);
    float suave = 0.5 + 0.5*sin(v*1.3 + q4*0.4);
    float fino = pow(abs(sin(v*3.0)), 12.0);
    float3 pal = lerp(float3(0.35, 0.02, 0.1), float3(1.0, 0.6, 0.12), suave);
    float3 c = pal*(0.35 + 0.25*q20) + float3(1.0, 0.8, 0.35)*fino*(0.3 + 0.5*q1);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def moire_del_alma():
    p = nuevo("Moire del Alma")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sep = sep + (0.005 + 0.02*q2)*dt;
    {acota("sep", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = sep; q5 = fb;
    q10 = 0.18*cos(sep)*(0.6 + 0.6*q20); q11 = 0.12*sin(sep*1.3);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + value1*0.06;
    x = 0.5 + rr*cos(t)*q19*1.6;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.9; b = 0.6; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float m1 = 0.5 + 0.5*sin(r1*60.0 - q5);
    float m2 = 0.5 + 0.5*sin(r2*60.0 - q5);
    float m = m1*m2;
    float3 c = lerp(float3(0.3, 0.01, 0.08), float3(1.0, 0.55, 0.1), m)*(0.4 + 0.4*m);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def espirografo_vino():
    p = nuevo("Espirografo Vino")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*3;
    kk = {k};
    dd = 0.7 + 0.3*q20 + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*{ex};
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, por_punto=epi.format(
        k="3.5", s="1", ex="1.6", r="1", g="0.7", b="0.2")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, por_punto=epi.format(
        k="5.25", s="-1", ex="1.9", r="0.8", g="0.08", b="0.25")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.98, 0.87, 0.88) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.15, 0.02, 0.05);
    c += float3(0.03, 0.0, 0.01);
""" + final(1.2) + "\n}"
    return p


def remolino_lento():
    p = nuevo("Remolino Lento")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.005 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = 0.05 + 0.08*q2 + 0.04*q20;
    zoom = 1.0;
    """
    p.pixel = """
    rot = q10*(1 - rad)*sin(q4*0.2 + 1.2);
    zoom = 0.995 + 0.04*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.05 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.6;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.12, 0.62) + 0.2*q3; b = if(k % 2, 0.22, 0.12);
    a = (0.35 + 0.5*min(q1 + 0.3, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.975, 0.9, 0.92) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.1, 0.1);
    c += float3(0.05, 0.0, 0.02);
""" + final(1.4) + "\n}"
    return p


def lissajous_creciente():
    p = nuevo("Lissajous Creciente")
    p.base.update(decay=0.88, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = "dy = -0.003*(y - 0.5); dx = -0.004*(x - 0.5);"
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    am = 0.2 + 0.18*q20 + 0.05*q1;
    x = 0.5 + am*sin(t*3 + q4)*q19*1.8*q18 + value1*0.02;
    y = 0.5 + am*sin(t*4 + q4*0.6)*q19*1.3;
    r = 1; g = 0.55 + 0.35*q3; b = 0.15; a = 0.85;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.96, 0.82, 0.86) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.45, 0.06, 0.15);
    c += float3(0.05, 0.0, 0.02);
""" + final(1.4) + "\n}"
    return p


def poligonos_en_eco():
    p = nuevo("Poligonos en Eco")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1;
    rot = 0.004;
    """
    p.figuras.append(Figura(lados=5, instancias=6, aditiva=True, borde_grueso=True,
                            a=0.0, a2=0.0, borde_a=0.8, por_cuadro="""
    k = instance;
    sides = 3 + k % 4;
    rad = (0.05 + k*0.045)*(1 + 0.3*q1 + 0.2*q20);
    ang = q4*(1 + k*0.2)*if(k % 2, 1, -1);
    border_r = 1; border_g = 0.25 + k*0.1 + 0.2*q3; border_b = 0.1 + 0.05*k;
    border_a = 0.6 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.97, 0.86, 0.87) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.4, 0.06, 0.12);
    c += float3(0.04, 0.0, 0.015);
""" + final(1.3) + "\n}"
    return p


PRESETS = [caleidoscopio_ambar, tunel_tibio, plasma_dorado, moire_del_alma,
           espirografo_vino, remolino_lento, lissajous_creciente, poligonos_en_eco]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
