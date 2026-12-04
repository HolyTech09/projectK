"""Genera los presets projectK de Bhangra.

Uso: python gen_bhangra.py   -> regenera todo en presets_projectK/Bhangra

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
Paleta: amarillo, naranja, verde, azul. Movimiento: saltos de energia del dhol.
- graves (q1) -> pulso de escala/zoom y brillo;  medios (q2) -> giro/forma;  agudos (q3) -> chispa.
- q6 cuenta golpes; el patron chaal (ciclo de 4: acento fuerte en 1 y 3, salto en 4) da 'sal'
  (impulso de salto que decae) y 'acen' (peso del golpe actual).

Tecnicas (una por preset):
1. Caleidoscopio Chaal   - simetria caleidoscopica de 6 gajos en el comp sobre curvas lissajous.
2. Tunel de Dhol         - tunel de feedback con zoom radial y rayos que saltan con el chaal.
3. Plasma Solar          - plasma de interferencia senoidal con bandas finas.
4. Espirografo Saltarin  - hipotrocoides cuyo numero de lazos salta cada cuatro golpes.
5. Moire Vibrante        - anillos concentricos de dos centros que interfieren (moire).
6. Corriente Verde       - campo de flujo que arrastra chispas y forma venas de luz.
7. Estela Giratoria      - feedback con eco de video invertido y estelas que rotan a saltos.
8. Remolino Doble        - dos vortices opuestos que enroscan la luz en espirales.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bhangra")
GENERO = "Bhangra"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.74, refr=0.14, umbral=1.22):
    """Bloque per_frame comun: q1 graves, q2 medios, q3 agudos, q6 cuenta, q7 ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables dt, golpe."""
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


def chaal():
    """Patron chaal del dhol (ciclo de 4): acento fuerte en 0 y 2, debil en 1, salto en 3.
    Deja 'acen' (peso del golpe) y 'sal' (impulso de salto con caida)."""
    return """
    fase4 = cuenta % 4;
    acen = if(equal(fase4, 0), 1, if(equal(fase4, 2), 0.8, if(equal(fase4, 3), 1.2, 0.45)));
    sal = if(golpe, acen, sal*pow(0.86, dt));
    q20 = sal;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q20*0.3, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def caleidoscopio_chaal():
    p = nuevo("Caleidoscopio Chaal")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    gi = gi + (0.005 + 0.04*q2 + 0.05*q20)*dt;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.01 + 0.02*q3)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa;
    zoom = 1.01 + 0.05*q1;
    rot = 0.01 + 0.03*q20;
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.4*q1 + 0.05*value1;
    x = 0.5 + 0.38*sin(t*{a} + q5)*s*q19*q18;
    y = 0.5 + 0.38*sin(t*{b} - q5*0.7)*s*q19;
    r = {r}; g = {g}; b = {bb} + 0.3*q3; a = 0.85;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="3", b="2", r="1", g="0.85", bb="0.1")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="5", b="4", r="0.1", g="0.9", bb="0.4")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.93) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    a = abs(frac(a/seg + 0.5) - 0.5)*seg;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.2, 0.3, 0.35);
    c += float3(0.0, 0.02, 0.04);
""" + final(1.3) + "\n}"
    return p


def tunel_de_dhol():
    p = nuevo("Tunel de Dhol")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt + 0.3*golpe*acen;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.08*q1 + 0.05*q20 - 0.03*rad;
    rot = (0.05 + 0.08*q2)*(1.1 - rad);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.1); g = if(k % 2, 0.75, 0.5); b = if(k % 2, 0.05, 1);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 0.2; g = 1; b = 0.3; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.97) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.1, 0.05);
    c += float3(0.0, 0.006, 0.02);
""" + final(1.3) + "\n}"
    return p


def plasma_solar():
    p = nuevo("Plasma Solar")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1 + 0.1*q20)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 0.2; g = 0.9; b = 0.4; a = 0.25 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*8.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(r*14.0 - q5*2.0)
            + sin((d.x - d.y)*7.0 + q4*1.2);
    float fino = pow(abs(sin(v*2.0)), 10.0);
    float suave = 0.5 + 0.5*sin(v*1.2 + q4*0.4);
    float3 pal = lerp(float3(0.05, 0.25, 0.8), float3(1.0, 0.75, 0.0), suave);
    float3 c = pal*(0.12 + 0.8*fino*(0.7 + 0.6*q3 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.3, 0.1);
""" + final(1.2) + "\n}"
    return p


def espirografo_saltarin():
    p = nuevo("Espirografo Saltarin")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    k = int(cuenta/4) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt + 0.2*golpe*acen;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1 + 0.03*q20;
    rot = 0.01 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="0.5", r="1", g="0.6", b="0.05")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-1", dk="1.25", r="0.15", g="0.5", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.94) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*0.08;
    c += float3(0.0, 0.01, 0.02);
""" + final(1.15) + "\n}"
    return p


def moire_vibrante():
    p = nuevo("Moire Vibrante")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    orb = orb + (0.006 + 0.03*q2)*dt;
    {acota("orb", DOSPI)}
    fb = fb + (0.03 + 0.15*q1 + 0.15*q20)*dt;
    {acota("fb", DOSPI*20)}
    q4 = orb; q5 = fb;
    q10 = 0.25*cos(orb); q11 = 0.15*sin(orb*1.3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.4; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a1 = sin(r1*(60.0 + 12.0*q1) - q5);
    float a2 = sin(r2*(60.0 + 12.0*q1) + q5*0.8);
    float m = a1*a2;
    float f = smoothstep(0.2, 0.9, m);
    float g = smoothstep(0.2, 0.9, -m);
    float3 c = float3(1.0, 0.55, 0.0)*f*(0.45 + 0.4*q1) + float3(0.05, 0.6, 0.35)*g*(0.35 + 0.4*q2);
    c += float3(0.1, 0.3, 1.0)*0.12*(1.0 - smoothstep(0.0, 0.8, length(d)));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.1) + "\n}"
    return p


def corriente_verde():
    p = nuevo("Corriente Verde")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.04*q20)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.006*q3 + 0.004*q1 + 0.004*q20;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.5 + q4;
    b1 = y*4.0 - q4*0.8 + 0.9*sin(x*3 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.5*cos(y*10 + q4*1.5));
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*8 - q4*1.2));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.4 + 0.5*q3; g = 1; b = 0.3;
    a = 0.4 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.985, 0.97) - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.3, 0.5, 0.2));
    l = pow(saturate(l*1.5), 1.5)*1.6;
    float3 col = float3(saturate(l*3.0 - 1.2), saturate(l*3.2), saturate(l*2.0 - 0.3)*0.4);
    c = col + GetBlur1(uv)*float3(0.05, 0.2, 0.3) + float3(0.0, 0.01, 0.03);
""" + final(1.6) + "\n}"
    return p


def estela_giratoria():
    p = nuevo("Estela Giratoria")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + chaal() + f"""
    fa = fa + (0.015 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.99 + 0.05*q1;
    rot = 0.015 + 0.04*q2 + 0.12*q20;
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.1*sin(t*4 + q4) + value1*0.12 + 0.06*q1;
    x = 0.5 + rr*cos(t + q4*0.5)*q19;
    y = 0.5 + rr*sin(t + q4*0.5)*q19;
    r = 1; g = 0.55 + 0.35*sin(t*2 + q4); b = 0.05; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.32 + value2*0.08;
    x = 0.5 + rr*cos(t*3 - q4)*q19*q18;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 0.1; g = 0.45; b = 1; a = 0.35 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.98) - 0.009;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.15, 0.2, 0.25);
    c += float3(0.0, 0.01, 0.025);
""" + final(1.4, 0.6) + "\n}"
    return p


def remolino_doble():
    p = nuevo("Remolino Doble")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + chaal() + f"""
    orb = orb + (0.004 + 0.02*q2 + 0.03*q20)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.22*cos(orb)*q8;  q11 = 0.5 + 0.22*sin(orb)*q9;
    q12 = 0.5 - 0.22*cos(orb)*q8;  q13 = 0.5 - 0.22*sin(orb)*q9;
    q16 = 0.004 + 0.006*q1 + 0.004*q20;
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
    r = if(k % 2, 1, 0.1); g = if(k % 2, 0.6, 0.8); b = if(k % 2, 0.0, 0.5) + 0.3*q3;
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.965, 0.975) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.0, 0.015, 0.05);
""" + final(1.6, 0.6) + "\n}"
    return p


PRESETS = [caleidoscopio_chaal, tunel_de_dhol, plasma_solar, espirografo_saltarin,
           moire_vibrante, corriente_verde, estela_giratoria, remolino_doble]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
