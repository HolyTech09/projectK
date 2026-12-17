"""Genera los presets projectK de Swing (big band, swing de los 30-40).

Uso: python gen_swing.py   -> regenera todo en presets_projectK/Swing

Estilo: ABSTRACTO y PSICODELICO. Paleta dorado, rojo terciopelo y negro. El genero se nota en el
caracter del movimiento: pulso largo-corto (q10 alterna 1 / 0.5 en golpes pares e impares, el
"swing") y bloques que se mueven en unison (como una seccion de metales).
- graves (q1) -> escala/zoom/brillo; medios (q2) -> giro/forma; agudos (q3) -> destello fino.

Tecnicas (una por preset):
 1. Bloques de Laton      - curvas de Lissajous paralelas desplazadas en bloque, con estela.
 2. Tunel de Terciopelo   - tunel polar en el shader de composicion (anillos y rayos).
 3. Moire Largo Corto     - interferencia de dos familias de anillos concentricos.
 4. Caleidoscopio Swing   - espejo angular de 8 gajos sobre feedback con giro.
 5. Espirografo de Oro    - hipotrocoides que cambian de lobulos cada cuatro golpes.
 6. Plasma Velado         - plasma de senos cruzados con rampa rojo-dorado.
 7. Anillos en Unison     - figuras poligonales en anillo con feedback de zoom (recursion).
 8. Remolino Oscilante    - campo de vortices que arrastra chispas en espirales.

Aspecto: shaders con (uv - 0.5)/aspect.yx; olas con q19; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Swing")
GENERO = "Swing"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.16, umbral=1.22):
    """Bloque per_frame comun. q1/q2/q3 graves/medios/agudos con caida, q6 contador de golpes,
    q7 envolvente del golpe, q10 empuje swing (1 largo / 0.5 corto, suavizado), q8/q9/q19/q18
    aspecto. Variables: dt, golpe, sw."""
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
    objsw = if(cuenta % 2, 0.5, 1);
    sw = sw + (objsw - sw)*min(0.2*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = sw;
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


WARP_BASE = """shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3({r}, {g}, {b}) - {k};
}}"""


# ---------------------------------------------------------------------------
def bloques_de_laton():
    p = nuevo("Bloques de Laton")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt*q10;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.01 + 0.04*q1;
    rot = 0.004*sin(time*0.3);
    """
    p.pixel = "dy = -0.003 - 0.004*q1*cos((x - 0.5)*6);"
    curva = """
    k = int(sample*5);
    u = sample*5 - k;
    t = u*6.2832;
    s = 0.8 + 0.3*q1;
    off = (k - 2)*0.06;
    x = 0.5 + (0.4*sin(t*2 + q4) )*q19*q18*s;
    y = 0.5 + (0.3*sin(t*3 - q4*{f}) + off + value1*0.03)*q19*s;
    r = 1; g = {g} + 0.2*q3; b = {b};
    a = 0.8*below(u, 0.985)*above(u, 0.01);
    """
    p.olas.append(Ola(samples=640, grueso=False, smoothing=0.0,
                      por_punto=curva.format(f="0.7", g="0.72", b="0.18")))
    p.olas.append(Ola(samples=640, grueso=False, smoothing=0.0,
                      por_punto=curva.format(f="-1.1", g="0.05", b="0.12")))
    p.warp = WARP_BASE.format(r=0.97, g=0.86, b=0.8, k=0.008)
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.15, 0.05);
""" + final(1.3) + "\n}"
    return p


def tunel_de_terciopelo():
    p = nuevo("Tunel de Terciopelo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.02 + 0.12*q1)*dt*q10;
    {acota("av", DOSPI*20)}
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = av; q5 = gi;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q3 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19; y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.8; b = 0.3; a = 0.3 + 0.6*q3;
    """))
    p.warp = WARP_BASE.format(r=0.95, g=0.85, b=0.85, k=0.01)
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.02;
    float a = atan2(d.y, d.x);
    float z = 0.35/r + q4;
    float anillo = pow(abs(sin(z*3.1416)), 12.0);
    float rayo = pow(abs(sin(a*6.0 + q5*2.0 + 1.0/r*0.3)), 16.0);
    float prof = saturate(r*2.2);
    float3 c = float3(0.7, 0.03, 0.1)*(0.15 + 0.5*anillo)*prof;
    c += float3(1.0, 0.72, 0.2)*rayo*anillo*prof*(0.8 + 0.6*q2);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.4) + "\n}"
    return p


def moire_largo_corto():
    p = nuevo("Moire Largo Corto")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.03 + 0.15*q1)*dt*q10;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.85; b = 0.5; a = 0.6*q3;
    """))
    p.warp = WARP_BASE.format(r=0.9, g=0.85, b=0.8, k=0.02)
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(0.18*cos(q4), 0.12*sin(q4*1.3));
    float r1 = length(d - o);
    float r2 = length(d + o);
    float m = sin(r1*70.0 - q5*2.0)*sin(r2*70.0 + q5*1.5);
    float l = saturate(m*1.5);
    float l2 = saturate(-m*1.5);
    float3 c = float3(1.0, 0.7, 0.18)*l*(0.35 + 0.35*q1) + float3(0.6, 0.02, 0.1)*l2*0.6;
    c *= saturate(1.3 - length(d)*1.2);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def caleidoscopio_swing():
    p = nuevo("Caleidoscopio Swing")
    p.base.update(decay=0.965, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.03*q2)*dt*q10;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.olas.append(Ola(samples=300, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.26 + 0.16*sin(t*3 + q4*3) + value1*0.08 + 0.07*q1;
    x = 0.5 + rr*cos(t)*q19; y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.25 + 0.5*sin(t*3)*sin(t*3); b = 0.12; a = 0.95;
    """))
    p.warp = WARP_BASE.format(r=0.96, g=0.88, b=0.84, k=0.007)
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float g = 0.7854;
    a = abs(a - g*floor(a/g) - g*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.8, 0.3, 0.1) + GetBlur2(m)*float3(0.5, 0.08, 0.1);
""" + final(1.3, 0.7) + "\n}"
    return p


def espirografo_de_oro():
    p = nuevo("Espirografo de Oro")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k, 0), 3, if(equal(k, 1), 5, 7));
    nk = nk + (obj - nk)*min(0.08*dt, 1);
    q11 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q11 + {dk};
    px = cos(t) + 0.7*cos(t*kk + q4*{s});
    py = sin(t) - 0.7*sin(t*kk + q4*{s});
    sc = (0.24 + 0.05*q1 + 0.02*value1);
    x = 0.5 + px*sc*q19*{ex}; y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q3;
    """
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0", s="1", ex="1.4", r="1", g="0.75", b="0.2")))
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0.5", s="-1", ex="1.0", r="0.85", g="0.04", b="0.12")))
    p.warp = WARP_BASE.format(r=0.975, g=0.9, b=0.88, k=0.006)
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.12, 0.02, 0.02);
""" + final(1.2) + "\n}"
    return p


def plasma_velado():
    p = nuevo("Plasma Velado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.1*q1)*dt*q10;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*q18;
    y = 0.5 + (0.3*sin(t*2 - q4) + value1*0.06)*q19;
    r = 1; g = 0.8; b = 0.35; a = 0.2 + 0.5*q3;
    """))
    p.warp = WARP_BASE.format(r=0.94, g=0.86, b=0.86, k=0.01)
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q5) + sin((d.x - d.y)*4.0 + q4*0.7)
            + sin(length(d)*10.0 - q5*1.5);
    float s = 0.5 + 0.5*sin(v*1.4);
    float cresta = pow(abs(sin(v*3.0)), 14.0);
    float3 pal = lerp(float3(0.35, 0.0, 0.06), float3(0.75, 0.05, 0.12), s);
    float3 c = pal*(0.25 + 0.35*s) + float3(1.0, 0.75, 0.25)*cresta*(0.5 + 0.5*q1 + 0.4*q3);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def anillos_en_unison():
    p = nuevo("Anillos en Unison")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.008 + 0.04*q2)*dt*q10;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.025 + 0.05*q1;
    rot = 0.02*sin(time*0.2) + 0.03*q2;
    """
    p.figuras.append(Figura(lados=4, instancias=8, rad=0.05, borde_a=0.9, a=0.5, a2=0.0,
                            por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    rr = 0.3 + 0.06*q1;
    x = 0.5 + rr*cos(an)*q8; y = 0.5 + rr*sin(an)*q9;
    rad = 0.07 + 0.06*q1*q10;
    ang = an + q4*2;
    r = 1; g = 0.7; b = 0.15; a = 0.9;
    r2 = 0.7; g2 = 0.03; b2 = 0.1; a2 = 0.6;
    border_r = 1; border_g = 0.9; border_b = 0.6; border_a = 0.3 + 0.6*q3;
    """))
    p.figuras.append(Figura(lados=6, rad=0.08, a=0.4, por_cuadro="""
    rad = 0.09 + 0.08*q7;
    ang = -q4*1.5;
    r = 0.7; g = 0.03; b = 0.12; a = 0.5; r2 = 1; g2 = 0.6; b2 = 0.1; a2 = 0.3;
    """))
    p.warp = WARP_BASE.format(r=0.97, g=0.9, b=0.88, k=0.006)
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*float3(0.6, 0.2, 0.1) + GetBlur2(uv)*float3(0.4, 0.05, 0.08);
""" + final(1.6) + "\n}"
    return p


def remolino_oscilante():
    p = nuevo("Remolino Oscilante")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt*q10;
    {acota("orb", DOSPI)}
    q4 = orb;
    q11 = 0.5 + 0.2*cos(orb)*q8;  q12 = 0.5 + 0.2*sin(orb)*q9;
    q13 = 0.5 - 0.2*cos(orb)*q8;  q14 = 0.5 - 0.2*sin(orb)*q9;
    q15 = 0.004 + 0.005*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q11; ay = y - q12; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q13; by = y - q14; d2 = bx*bx + by*by + 0.006;
    dx = q15*(-ay/d1 - by/d2);
    dy = q15*(ax/d1 + bx/d2);
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7; y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.06, 0.72); b = if(k % 2, 0.12, 0.2);
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = WARP_BASE.format(r=0.975, g=0.92, b=0.9, k=0.008)
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
""" + final(1.7, 0.6) + "\n}"
    return p


PRESETS = [bloques_de_laton, tunel_de_terciopelo, moire_largo_corto, caleidoscopio_swing,
           espirografo_de_oro, plasma_velado, anillos_en_unison, remolino_oscilante]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
