"""Genera los presets projectK de Country.

Uso: python gen_country.py   -> regenera todo en presets_projectK/Country

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, espirografos, plasma,
moire, tuneles). Nada figurativo. El genero se nota en la paleta (cafe cuero, mostaza, azul
denim, rojo), en el balanceo constante de lado a lado y en el two-step: q6 cuenta golpes de
bajo y el sentido 'sent' alterna +1/-1 en cada golpe (paso-paso), siempre suavizado.
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> chispa.

Las 8 tecnicas:
1. Vaiven Espejado      - curvas Rorschach con espejo izquierda/derecha y estelas que suben.
2. Tunel de Dos Pasos   - tunel en espiral cuyo giro se balancea con el two-step.
3. Plasma Mostaza       - plasma de interferencia senoidal en el comp.
4. Moire Denim          - anillos concentricos de dos centros que se balancean (moire).
5. Espirografo Twang    - hipotrocoides que cambian de petalos cada ocho golpes, eco invertido.
6. Caleidoscopio Cuero  - caleidoscopio de 6 gajos sobre feedback con giro.
7. Vibracion Tensa      - ondas estacionarias (lissajous vibrante) con estelas de zoom.
8. Remolino Carmesi     - campo de dos vortices que enroscan chispas.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Country")
GENERO = "Country"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.88, kt=0.78, refr=0.18, umbral=1.22):
    """Bloque per_frame comun (country: caidas medias, tempo moderado).
    q1/q2/q3 graves/medios/agudos con caida, q6 cuenta, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Deja dt y sent
    (balanceo two-step suavizado: +1/-1 alternando en cada golpe) y q17 = balanceo continuo."""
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
    objetivo = if(cuenta % 2, 1, -1);
    sent = sent + (objetivo - sent)*min(0.12*dt, 1);
    bal = bal + 0.02*dt;
    bal = bal - int(bal/6.2832)*6.2832;
    q17 = 0.6*sin(bal) + 0.4*sent;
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
def vaiven_espejado():
    p = nuevo("Vaiven Espejado")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.005 + 0.04*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor; q5 = q17;
    zoom = 1.01 + 0.05*q1; rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*8 + q5*2)*sx2;
    dy = -0.004 - 0.006*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q5);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*4 + q5);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + (u*{ex}*q18*s + 0.08*q5)*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb};
    a = 0.9;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="0.95", g="0.7", bb="0.12")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.3", g="0.5", bb="0.95")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.85, 0.82) - 0.025;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.35, 0.2, 0.08) + GetBlur2(m)*float3(0.1, 0.05, 0.02);
""" + final(1.25) + "\n}"
    return p


def tunel_de_dos_pasos():
    p = nuevo("Tunel de Dos Pasos")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q10 = q17;
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.12*q1 - 0.025*rad;
    rot = (0.08 + 0.08*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.25, 0.9); g = if(k % 2, 0.4, 0.62); b = if(k % 2, 0.85, 0.1);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 0.9; g = 0.2; b = 0.12; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.93, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.08, 0.06);
    c += float3(0.02, 0.01, 0.005);
""" + final(1.3, 0.5) + "\n}"
    return p


def plasma_mostaza():
    p = nuevo("Plasma Mostaza")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb; q10 = q17;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.42*sin(t*2 + q4) + 0.05*q10)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 0.5; g = 0.3; b = 0.15; a = 0.25 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*float3(0.95, 0.88, 0.8) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.x += q10*0.15;
    float r = length(d);
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 - q4*0.8) + sin(r*14.0 - q5*2.0)
            + sin((d.x - d.y)*5.0 + q4*1.3);
    float fino = pow(abs(sin(v*2.0)), 10.0);
    float suave = 0.5 + 0.5*sin(v*1.1 + q4*0.5);
    float3 pal = lerp(float3(0.35, 0.18, 0.07), float3(0.95, 0.72, 0.12), suave);
    float3 c = pal*(0.12 + 0.8*fino*(0.7 + 0.6*q3 + 0.4*q1));
    c += tex2D(sampler_main, uv).xyz*float3(0.9, 0.7, 0.5) + GetBlur1(uv)*float3(0.3, 0.2, 0.1);
""" + final(1.2) + "\n}"
    return p


def moire_denim():
    p = nuevo("Moire Denim")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.1*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa; q10 = q17;
    q11 = 0.15 + 0.05*q2;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.95; g = 0.7; b = 0.15; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(q10*q11 + 0.2, 0.05*q10);
    float2 c2 = float2(-q10*q11 - 0.2, -0.05*q10);
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float a1 = sin(r1*60.0 - q4*2.0);
    float a2 = sin(r2*60.0 - q4*2.0);
    float m = a1*a2;
    float g = pow(abs(m), 3.0);
    float3 den = float3(0.15, 0.3, 0.65);
    float3 roj = float3(0.75, 0.12, 0.08);
    float3 c = lerp(den, roj, step(0.0, m))*(0.15 + 0.7*g*(0.7 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
""" + final(1.3) + "\n}"
    return p


def espirografo_twang():
    p = nuevo("Espirografo Twang")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa; q11 = q17;
    zoom = 1.0 + 0.04*q1;
    rot = 0.012*q17 + 0.015*q2*sent;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.05*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + (0.1*q11 + px*sc*1.6*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="0.95", g="0.7", b="0.12")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.85", g="0.15", b="0.1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.86) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.03, 0.05, 0.12);
    c += float3(0.01, 0.01, 0.02);
""" + final(1.1) + "\n}"
    return p


def caleidoscopio_cuero():
    p = nuevo("Caleidoscopio Cuero")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt + 0.004*q17*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.015 + 0.04*q1;
    rot = 0.01*q17;
    """
    p.pixel = "dx = 0.004*sin(y*10 + q4*3); dy = 0.004*cos(x*10 - q4*2);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.08*sin(t*5 + q4*4) + 0.06*q1 + value1*0.05;
    x = 0.5 + 0.12*q19 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.6 + 0.3*q3; g = 0.35; b = 0.15; a = 0.8;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    r = 1; g = 0.8; b = 0.3; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.94, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float s = 1.0472;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.3, 0.2, 0.1);
    c = float3(c.r, c.g*0.85, c.b*0.6) + float3(0.04, 0.025, 0.01);
    c += float3(0.05, 0.1, 0.25)*GetBlur2(uv).x;
""" + final(1.4) + "\n}"
    return p


def vibracion_tensa():
    p = nuevo("Vibracion Tensa")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.03 + 0.1*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa; q10 = q17;
    zoom = 1.02 + 0.05*q1;
    rot = 0.006*q17;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*4 + q4);"
    cuerda = """
    u = sample*2 - 1;
    mo = sin(sample*3.1416*{n})*sin(q4*{w});
    x = 0.5 + u*0.48*q18*q19;
    y = 0.5 + ({y0} + mo*(0.06 + 0.12*q1) + value1*0.04*(0.4 + q3) + 0.03*q10)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.85;
    """
    for n, w, y0, col in (("2", "1.3", "-0.18", ("0.95", "0.7", "0.12")),
                          ("3", "1.7", "0.0", ("0.85", "0.15", "0.1")),
                          ("5", "2.3", "0.18", ("0.25", "0.45", "0.9"))):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2,
                          por_punto=cuerda.format(n=n, w=w, y0=y0, r=col[0], g=col[1], b=col[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.88) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.12, 0.07, 0.03);
    c += float3(0.025, 0.015, 0.008);
""" + final(1.3) + "\n}"
    return p


def remolino_carmesi():
    p = nuevo("Remolino Carmesi")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + (0.2 + 0.05*q17)*q8;  q11 = 0.5 + 0.08*sin(orb)*q9;
    q12 = 0.5 - (0.2 - 0.05*q17)*q8;  q13 = 0.5 - 0.08*sin(orb)*q9;
    q16 = 0.004 + 0.005*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 3, 0.9, 0.3); g = if(k % 3, 0.15, 0.45) + 0.3*q3; b = if(k % 3, 0.1, 0.85);
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.06, 0.025, 0.015);
""" + final(1.5) + "\n}"
    return p


PRESETS = [vaiven_espejado, tunel_de_dos_pasos, plasma_mostaza, moire_denim,
           espirografo_twang, caleidoscopio_cuero, vibracion_tensa, remolino_carmesi]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
