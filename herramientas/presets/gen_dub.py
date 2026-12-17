"""Genera los presets projectK de Dub (dub jamaicano, dub techno, steppers).

Uso: python gen_dub.py   -> regenera todo en presets_projectK/Dub

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (verde profundo, ambar, negro), en el caracter del movimiento
(lento, pesado, con ecos: cada golpe deja repeticiones que se alejan y se apagan) y en el ritmo:
- graves (q1)  -> pulso de escala/zoom y brillo; cada golpe (q7) siembra un eco nuevo;
- medios (q2)  -> giro y forma; agudos (q3) -> destellos finos.

Tecnicas (una por preset):
1. Eco Infinito        - tunel de feedback que se encoge: anillos que se alejan al centro.
2. Reflejo Profundo    - caleidoscopio de 6 gajos sobre un feedback que gira.
3. Delay Espiral       - espirografo con eco de video y estelas que giran.
4. Moire Sumergido     - moire de anillos concentricos de tres centros que derivan.
5. Deriva Lateral      - lissajous cuyas repeticiones se desplazan y se encogen de lado.
6. Recursion Ambar     - recursion (IFS) de dos copias que se van alejando.
7. Corriente Verde     - campo de flujo liquido que arrastra la luz en vetas.
8. Ondas de Bajo       - ondas concentricas de interferencia que nacen en cada golpe.

Aspecto: shaders con (uv - 0.5)/aspect.yx; olas con R*q19 en ambos ejes (q18 estira en x).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Dub")
GENERO = "Dub"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.90, kt=0.78, refr=0.25, umbral=1.2):
    """Bloque per_frame comun (dub: caidas largas, tempo lento). q1 graves, q2 medios,
    q3 agudos, q6 contador de golpes, q7 envolvente del ultimo golpe, q8/q9/q19/q18 aspecto."""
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


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# paleta: verde profundo -> ambar segun intensidad
RAMPA = """    float l = saturate(dot(c, float3(0.35, 0.45, 0.2))*1.3);
    c = lerp(float3(0.03, 0.7, 0.25)*sqrt(l)*1.4, float3(1.0, 0.62, 0.12), saturate(l*1.6 - 0.5));
"""


def eco_infinito():
    p = nuevo("Eco Infinito")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.975 - 0.03*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.36 + 0.08*q7 + value1*0.04;
    x = 0.5 + rr*cos(t + q4)*q19*q18;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 1; g = 0.6 + 0.2*q3; b = 0.1; a = 0.25 + 0.75*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.98, 0.92) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.6, 0.25) + GetBlur3(uv)*float3(0.1, 0.4, 0.15);
    c += float3(0.0, 0.03, 0.012);
""" + final(1.8, 0.6) + "\n}"
    return p


def reflejo_profundo():
    p = nuevo("Reflejo Profundo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.97 - 0.02*q1;
    rot = 0.02*sin(time*0.13) + 0.02*q2;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.15 + 0.3*sample + 0.08*q1)*cos(t*2 + q4)*q19*q18 + value1*0.03;
    y = 0.5 + (0.15 + 0.3*sample + 0.08*q1)*sin(t*3 - q4)*q19;
    r = 0.3 + 0.7*q7; g = 0.8; b = 0.25; a = 0.4 + 0.6*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.98, 0.93) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*0.8 + GetBlur3(m)*0.5;
""" + RAMPA + final(1.8, 0.6) + "\n}"
    return p


def delay_espiral():
    p = nuevo("Delay Espiral")
    p.base.update(decay=0.97, wave_alpha=0.0, echo_zoom=0.9, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.985 - 0.015*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832*3;
    kk = 3.33;
    px = cos(t) + 0.9*cos(t*kk + q4);
    py = sin(t) - 0.9*sin(t*kk + q4);
    sc = 0.2 + 0.05*q1 + 0.02*value1;
    x = 0.5 + px*sc*q19*q18;
    y = 0.5 + py*sc*q19;
    r = 1; g = 0.6 + 0.3*q3; b = 0.1; a = 0.5 + 0.4*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.97, 0.86) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.05, 0.3, 0.12);
""" + final(1.3) + "\n}"
    return p


def moire_sumergido():
    p = nuevo("Moire Sumergido")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*q18;
    y = 0.5 + (0.3*sin(t*3 - q4) + value1*0.05)*q19;
    r = 1; g = 0.7; b = 0.2; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.99).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a1 = d - 0.3*float2(cos(q4), sin(q4*1.3));
    float2 a2 = d - 0.3*float2(cos(q4 + 2.1), sin(q4*0.7 + 2.1));
    float2 a3 = d - 0.3*float2(cos(q4 + 4.2), sin(q4*1.1 + 4.2));
    float v = sin(length(a1)*40.0 - q5) + sin(length(a2)*40.0 - q5) + sin(length(a3)*40.0 - q5);
    float fino = pow(abs(sin(v*1.2)), 6.0);
    float3 c = lerp(float3(0.0, 0.3, 0.1), float3(1.0, 0.6, 0.1), saturate(v*0.3 + 0.2*q1))*fino*0.5;
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2) + "\n}"
    return p


def deriva_lateral():
    p = nuevo("Deriva Lateral")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0;
    """
    # las repeticiones se desplazan hacia la derecha y se encogen hacia la linea central
    p.pixel = """
    dx = -0.006 - 0.008*q1;
    dy = (y - 0.5)*0.02;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    x = 0.25 + (0.12 + 0.04*q7)*sin(t*3 + q4)*q19;
    y = 0.5 + (0.3 + 0.08*q1)*sin(t*2 + q4*0.7)*q19 + value1*0.03;
    r = 1; g = 0.62 + 0.3*q3; b = 0.1; a = 0.5 + 0.5*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.85, 0.975, 0.88) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.3, 0.12);
    c += float3(0.0, 0.02, 0.008);
""" + final(1.4) + "\n}"
    return p


def recursion_ambar():
    p = nuevo("Recursion Ambar")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    q5 = 1.6 - 0.2*q1;
    q10 = 0.22*cos(gi*0.5); q11 = 0.12*sin(gi*0.7);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.06*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*2*q18;
    y = 0.5 + rr*sin(t*2)*q19*2;
    r = 1; g = 0.65; b = 0.15 + 0.3*q3; a = 1;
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
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.7, 0.95, 0.6);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.8, 0.5));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*2.0 + GetBlur1(uv)*1.2 + GetBlur3(uv)*0.6;
""" + RAMPA + final(2.2) + "\n}"
    return p


def corriente_verde():
    p = nuevo("Corriente Verde")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.006*q1;
    zoom = 0.99;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6;
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*7 - q4));
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.4 + 0.6*q3; g = 1; b = 0.35; a = 0.35 + 0.5*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.985, 0.96) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.4;
""" + RAMPA + final(1.5) + "\n}"
    return p


def ondas_de_bajo():
    p = nuevo("Ondas de Bajo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = time - tg;
    q5 = min(q5, 20);
    zoom = 1.0 + 0.03*q1;
    rot = 0.01*sin(q4);
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.07*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*3 + q4)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*3 + q4)*sin(t)*q19*2;
    r = 1; g = 0.7; b = 0.2 + 0.4*q3; a = 1.0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.98, 0.95) - 0.005;
}"""
    # cuatro frentes de onda: el ultimo golpe y sus ecos, cada uno mas lejos y mas tenue
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.02*sin(atan2(d.y, d.x)*6.0 + q4);
    float t = q5*0.35;
    float e = pow(saturate(1.0 - abs(r - t)*12.0), 3.0)
            + 0.6*pow(saturate(1.0 - abs(r - t*0.66)*12.0), 3.0)
            + 0.36*pow(saturate(1.0 - abs(r - t*0.4)*12.0), 3.0)
            + 0.2*pow(saturate(1.0 - abs(r - t*0.2)*12.0), 3.0);
    e *= saturate(1.2 - t);
    float fondo = 0.5 + 0.5*sin(r*30.0 - q4*3.0);
    float3 c = float3(1.0, 0.6, 0.1)*e*0.8 + float3(0.0, 0.3, 0.12)*fondo*(0.5 + 0.4*q2);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.6, 0.3) + GetBlur2(uv)*float3(0.2, 0.3, 0.1);
""" + final(1.6, 0.3) + "\n}"
    return p


PRESETS = [eco_infinito, reflejo_profundo, delay_espiral, moire_sumergido,
           deriva_lateral, recursion_ambar, corriente_verde, ondas_de_bajo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
