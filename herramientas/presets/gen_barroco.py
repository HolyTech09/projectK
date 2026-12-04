"""Genera los presets projectK de Barroco (Bach, Vivaldi, Handel, clavecin, organo, cuerdas).

Uso: python gen_barroco.py   -> regenera todo en presets_projectK/Barroco

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (oro viejo, marfil, burdeos, verde oscuro), en el contrapunto
(lineas que se persiguen e imitan con retraso, ornamentos finos) y en un pulso regular
(q6 cuenta golpes; los cambios caen en multiplos de 4, como un compas parejo).
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro/forma; agudos (q3) -> filigrana.

Tecnicas (una por preset):
 1. Fuga en Espejo        - dos curvas que se persiguen con retraso, espejo izquierda/derecha.
 2. Canon de Espirales    - espirografo doble: la segunda voz imita a la primera con desfase.
 3. Tunel de Imitacion    - tunel de zoom con anillos que nacen en el centro a pulso regular.
 4. Moire Ornamental      - moire de dos rejillas de anillos que se desplazan una tras otra.
 5. Plasma Ostinato       - plasma de interferencia cuya fase avanza a pasos con cada golpe.
 6. Caleidoscopio Dorado  - caleidoscopio de 8 gajos alimentado por chispas y feedback.
 7. Filigrana de Flujo    - campo de flujo que hila chispas en filamentos finos.
 8. Voces en Interferencia- dos fuentes de ondas que orbitan y se cruzan (patron de interferencia).

Aspecto: igual que gen_salsa ((uv-0.5)/aspect.yx en shaders, q19 en olas, q8/q9 en figuras).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Barroco")
GENERO = "Barroco"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.78, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (barroco: caidas medias, pulso parejo).
    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe."""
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
def fuga_en_espejo():
    p = nuevo("Fuga en Espejo")
    p.base.update(decay=0.80, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.04*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.012 + 0.045*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*8 + q4*2)*sx2;
    dy = -0.003 - 0.006*q1*cos(sx2*6);
    """
    # la segunda voz es la misma curva con la fase retrasada (imitacion)
    curva = """
    t = sample*6.2832;
    f = q4 - {lag};
    u = sin(t*2 + f) * cos(t - f*0.7);
    w = sin(t*3 - f*0.6) + 0.25*sin(t*5 + f);
    s = 0.85 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*0.7*q18*s*q19;
    y = 0.5 + w*0.33*s*q19;
    r = {r}; g = {g} + 0.2*q3; b = {b};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(lag="0", r="1", g="0.75", b="0.3")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(lag="0.9", r="0.75", g="0.08", b="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.9, 0.8) - 0.026;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.35, 0.25, 0.1) + GetBlur2(m)*float3(0.05, 0.12, 0.07);
""" + final(1.25) + "\n}"
    return p


def canon_de_espirales():
    p = nuevo("Canon de Espirales")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 7));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q10 = nk;
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.035*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*3;
    f = q4 - {lag};
    kk = q10 + 0.5;
    dd = 0.7 + 0.25*sin(f*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + f);
    py = sin(t) - dd*sin(t*kk + f);
    sc = (0.36 + 0.05*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + ({ox} + px*sc*1.5*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(lag="0", ox="-0.25", r="1", g="0.7", b="0.25")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(lag="1.2", ox="0.25", r="0.2", g="0.6", b="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.94, 0.88) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.1, 0.03, 0.04);
    c += float3(0.02, 0.008, 0.004);
""" + final(1.15) + "\n}"
    return p


def tunel_de_imitacion():
    p = nuevo("Tunel de Imitacion")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = cuenta % 4;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.025*rad;
    rot = (0.03 + 0.06*q2)*sin(q4)*(1 - rad);
    """
    # anillo central que cambia de color con el compas (1-2-3-4) y nace mas grande con el golpe
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.05*q7 + 0.01*value1 + 0.006*sin(t*12 + q4*4);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = if(equal(q10,0), 1, if(equal(q10,2), 0.6, 0.9));
    g = if(equal(q10,0), 0.92, if(equal(q10,1), 0.6, if(equal(q10,2), 0.06, 0.4)));
    b = if(equal(q10,0), 0.75, if(equal(q10,1), 0.2, if(equal(q10,2), 0.15, 0.25)));
    a = 0.6 + 0.4*q7;
    """))
    # ornamento fino: chispas sobre el anillo con los agudos
    p.olas.append(Ola(samples=64, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832 + q4*2;
    rr = 0.09 + 0.02*sin(sample*40);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.95; b = 0.8; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.955, 0.94) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.15, 0.08);
    c += float3(0.006, 0.02, 0.012);
""" + final(1.3) + "\n}"
    return p


def moire_ornamental():
    p = nuevo("Moire Ornamental")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ca = ca + (0.006 + 0.02*q2)*dt;
    {acota("ca", DOSPI*10)}
    cb = cb + (0.03 + 0.12*q1)*dt;
    {acota("cb", DOSPI*20)}
    q4 = ca; q5 = cb;
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.7; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    # dos centros: el segundo sigue al primero con retraso (imitacion)
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.25*sin(q4), 0.12*cos(q4*1.3));
    float2 c2 = float2(0.25*sin(q4 - 0.8), 0.12*cos(q4*1.3 - 1.0));
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float a1 = pow(abs(sin(r1*60.0 - q5)), 6.0);
    float a2 = pow(abs(sin(r2*60.0 - q5)), 6.0);
    float m = a1*a2;
    float3 c = float3(0.85, 0.6, 0.22)*m*(0.6 + 0.5*q1) + float3(0.35, 0.03, 0.08)*a1*0.25
             + float3(0.03, 0.22, 0.12)*a2*0.3;
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.95, 0.85);
""" + final(1.3) + "\n}"
    return p


def plasma_ostinato():
    p = nuevo("Plasma Ostinato")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    pasos = pasos + golpe*0.785;
    {acota("pasos", DOSPI*20)}
    fs = fs + (pasos - fs)*min(0.25*dt, 1);
    q4 = fa; q5 = fs;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.7;
    y = 0.5 + (0.3*sin(t*2 - q4) + value1*0.06)*q19;
    r = 1; g = 0.9; b = 0.7; a = 0.15 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q5) + sin(d.y*8.0 - q4) + sin(length(d)*14.0 - q5*1.5)
            + sin((d.x - d.y)*5.0 + q4*1.2);
    float s = 0.5 + 0.5*sin(v*1.2);
    float fino = pow(abs(sin(v*2.5)), 12.0);
    float3 pal = lerp(float3(0.4, 0.03, 0.1), float3(0.05, 0.28, 0.16), s);
    float3 c = pal*0.5 + float3(0.9, 0.68, 0.28)*fino*(0.5 + 0.4*q1 + 0.4*q3);
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.92, 0.75);
""" + final(1.25) + "\n}"
    return p


def caleidoscopio_dorado():
    p = nuevo("Caleidoscopio Dorado")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.025*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.01 + 0.04*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.pixel = "dx = 0.004*sin(y*10 + q4*3); dy = 0.004*cos(x*10 - q4*2);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.08*sin(t*4 + q4*2) + value1*0.04 + 0.05*q1;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.7 + 0.25*sample; b = 0.3; a = 0.7;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    r = 0.9; g = 0.15; b = 0.25; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float g = 0.7854;
    a = abs(a - g*floor(a/g + 0.5));
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.15, 0.25, 0.15);
    c += float3(0.01, 0.025, 0.015);
""" + final(1.3) + "\n}"
    return p


def filigrana_de_flujo():
    p = nuevo("Filigrana de Flujo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.025*q2 + 0.03*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.005*q3 + 0.004*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*7.0 + q4;
    b1 = y*5.0 - q4*0.6 + 0.8*sin(x*3 + q4*0.5);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*12 + q4*1.5));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*10 - q4));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.8 + 0.15*q3; b = 0.5 + 0.3*q3;
    a = 0.4 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.982, 0.975, 0.965) - 0.0045;
}"""
    # rampa: verde oscuro -> oro viejo -> marfil
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.6);
    float3 col = lerp(float3(0.02, 0.2, 0.1)*l*3.0, float3(0.85, 0.62, 0.22), saturate(l*2.0 - 0.3));
    col = lerp(col, float3(1.0, 0.95, 0.82), saturate(l*2.0 - 1.3));
    c = col + GetBlur1(uv)*float3(0.3, 0.05, 0.08);
""" + final(1.5) + "\n}"
    return p


def voces_en_interferencia():
    p = nuevo("Voces en Interferencia")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.006 + 0.025*q2)*dt;
    {acota("orb", DOSPI*10)}
    ph = ph + (0.05 + 0.2*q1)*dt;
    {acota("ph", DOSPI*20)}
    q4 = orb; q5 = ph;
    q10 = 0.3*cos(orb); q11 = 0.15*sin(orb*2);
    q12 = 0.3*cos(orb - 1.2); q13 = 0.15*sin(orb*2 - 2.4);
    zoom = 1.0 + 0.02*q1;
    rot = 0.004*sin(orb);
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    s = below(sample, 0.5);
    ox = if(s, q10, q12); oy = if(s, q11, q13);
    rr = 0.03 + 0.02*q3;
    x = 0.5 + (ox + rr*cos(t*2))*q19;
    y = 0.5 + (oy + rr*sin(t*2))*q19;
    r = 1; g = 0.95; b = 0.8; a = 0.4 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float w = sin(r1*40.0 - q5) + sin(r2*40.0 - q5*1.05);
    float cr = pow(abs(w*0.5), 4.0);
    float3 c = lerp(float3(0.3, 0.02, 0.08), float3(0.88, 0.66, 0.26), cr)*(0.25 + 0.75*cr);
    c *= 0.8 + 0.3*q1;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


PRESETS = [fuga_en_espejo, canon_de_espirales, tunel_de_imitacion, moire_ornamental,
           plasma_ostinato, caleidoscopio_dorado, filigrana_de_flujo, voces_en_interferencia]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
