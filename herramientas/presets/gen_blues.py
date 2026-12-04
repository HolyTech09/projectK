"""Genera los presets projectK de Blues.

Uso: python gen_blues.py   -> regenera todo en presets_projectK/Blues

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetria, espirales, plasma, moire).
El genero se nota en la paleta (azul indigo, ambar, humo gris), en el movimiento (lamento lento,
curvas que se doblan como un bend) y en la respuesta al ritmo:
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y doblez (bend) de las curvas;
- agudos (q3) -> destellos finos; q6 cuenta golpes, q20 = compas 0..11 de la forma de 12 compases,
  q21 = grado suavizado (I=0, IV=1, V=2), q7 = envolvente del golpe con shuffle (largo-corto).

Tecnicas:
1. Humo Indigo        - humo por feedback: flujo turbulento que sube desde una onda ambar.
2. Lamento en Espiral - tunel espiral con brazos que se doblan con los medios.
3. Espejo Doblado     - caleidoscopio de 6 gajos en el comp sobre un lissajous con estela.
4. Moire de Doce      - moire de dos familias de anillos cuyos centros siguen los 12 compases.
5. Espirografo Lento  - hipotrocoides cuyo numero de lazos sigue el grado (I, IV, V).
6. Plasma Ambar       - plasma de interferencia senoidal indigo/ambar con feedback de zoom.
7. Rueda de Compases  - doce poligonos en anillo (uno por compas) con estelas giratorias.
8. Tunel de Humo      - tunel polar infinito con anillos que avanzan con el bajo.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Blues")
GENERO = "Blues"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.90, kt=0.80, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (blues: caidas lentas). Ver docstring del modulo para las q."""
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
    sw = if(cuenta % 2, 0.55, 1.0);
    vg = if(golpe, sw, vg*pow({kb}, dt));
    compas = int(cuenta/4) % 12;
    grado = if(equal(compas,1) + equal(compas,4) + equal(compas,5) + equal(compas,9), 1,
               if(equal(compas,8) + equal(compas,11), 2, 0));
    gs = gs + (grado - gs)*min(0.04*dt, 1);
    bend = bend + (vm - bend)*min(0.06*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q20 = compas; q21 = gs; q22 = bend;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.24):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q7*0.3, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def humo_indigo():
    p = nuevo("Humo Indigo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.006*sin(y*10 + q4*2) + 0.004*sin(x*7 - q4)*(1 + 2*q22);
    dy = -0.006 - 0.008*q1 + 0.003*cos(x*9 + q4*1.5);
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    x = 0.05 + sample*0.9;
    y = 0.28 + value1*(0.15 + 0.15*q1) + 0.05*sin(sample*9 + q4*3)*(1 + 3*q22);
    r = 1; g = 0.6 + 0.2*q3; b = 0.2; a = 0.5 + 0.4*q1;
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = 0.2 + rand(1000)*0.0006;
    r = 0.5; g = 0.55; b = 1; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float2 n = uv*0.7 + float2(time*0.01, -time*0.02);
    float2 o = (tex2D(sampler_noise_lq, n).xy - 0.5)*0.006;
    float3 c = tex2D(sampler_main, uv + o).xyz*0.6 + GetBlur1(uv + o)*0.4;
    ret = c*float3(0.975, 0.965, 0.985) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2)));
    float3 humo = lerp(float3(0.10, 0.08, 0.35), float3(0.55, 0.55, 0.62), saturate(l*1.6));
    c = humo*saturate(l*3.0) + float3(1.0, 0.55, 0.12)*saturate(l*2.0 - 0.9);
    c += float3(0.02, 0.015, 0.06);
""" + final(1.3) + "\n}"
    return p


def lamento_en_espiral():
    p = nuevo("Lamento en Espiral")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.025*rad;
    rot = (0.05 + 0.12*q22)*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    an = k*1.2566 + q4 + u*(1 + 4*q22);
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.25, 1); g = if(k % 2, 0.2, 0.6); b = if(k % 2, 1, 0.15);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t)*q19; y = 0.5 + rr*sin(t)*q19;
    r = 0.8; g = 0.8; b = 1; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.985) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.08, 0.06, 0.2);
    c += float3(0.01, 0.008, 0.03);
""" + final(1.3) + "\n}"
    return p


def espejo_doblado():
    p = nuevo("Espejo Doblado")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    gi = gi + (0.002 + 0.01*q22)*dt;
    {acota("gi", DOSPI)}
    q4 = fa; q5 = gi;
    zoom = 1.01 + 0.04*q1; rot = 0.004 + 0.02*q22;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.06*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*3 + q4)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q4*0.7 + q22*2)*q19;
    r = 1; g = 0.6 + 0.2*sin(t + q4); b = 0.2 + 0.6*q3; a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.99) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = 1.0472;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.15, 0.12, 0.45);
    c += float3(0.015, 0.01, 0.045);
""" + final(1.4) + "\n}"
    return p


def moire_de_doce():
    p = nuevo("Moire de Doce")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    an = q20*0.5236 + fa;
    q10 = 0.22*cos(an); q11 = 0.15*sin(an*1.3);
    q12 = -0.22*cos(an*0.8 + q21); q13 = -0.15*sin(an + q22*2);
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.03*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    x = sample; y = 0.5 + value1*0.2;
    r = 1; g = 0.6; b = 0.2; a = 0.2 + 0.5*q3;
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
    float r2 = length(d - float2(q12, q13));
    float m1 = 0.5 + 0.5*sin(r1*70.0 - q5);
    float m2 = 0.5 + 0.5*sin(r2*70.0 + q5*0.7);
    float mo = m1*m2;
    float lento = 0.5 + 0.5*sin((r1 - r2)*8.0 + q4);
    float3 c = lerp(float3(0.12, 0.08, 0.45), float3(0.9, 0.5, 0.12), lento)*mo*(0.8 + 0.4*q1) + float3(0.04, 0.03, 0.1);
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.8, 0.6);
""" + final(1.3) + "\n}"
    return p


def espirografo_lento():
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3 + q21*1.5;
    zoom = 1.0 + 0.04*q1;
    rot = 0.004 + 0.015*q22;
    """
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.3*sin(q4*0.4) + 0.3*q22;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.3*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="0.25", r="1", g="0.62", b="0.15")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-0.7", dk="1.5", r="0.3", g="0.3", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.05, 0.05, 0.15);
    c += float3(0.01, 0.008, 0.03);
""" + final(1.2) + "\n}"
    return p


def plasma_ambar():
    p = nuevo("Plasma Ambar")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*3 - q4 + q22*3) + value1*0.08)*q19;
    r = 0.9; g = 0.85; b = 1; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*float3(0.93, 0.9, 0.96) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7 + q22*3.0) + sin(r*12.0 - q5*1.5)
            + sin((d.x - d.y)*4.0 + q4*1.2);
    float suave = 0.5 + 0.5*sin(v*1.2);
    float fino = pow(abs(sin(v*2.0)), 12.0);
    float3 pal = lerp(float3(0.10, 0.06, 0.40), float3(1.0, 0.55, 0.10), suave*suave);
    float3 c = pal*(0.25 + 0.25*q1) + float3(1.0, 0.8, 0.5)*fino*(0.15 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def rueda_de_compases():
    p = nuevo("Rueda de Compases")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.015 + 0.04*q1;
    rot = 0.01 + 0.03*q22;
    """
    p.figuras.append(Figura(lados=5, instancias=12, aditiva=True, rad=0.06, a=0.8, a2=0.2,
                            borde_a=0.6, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    act = equal(instance, q20);
    x = 0.5 + 0.30*cos(an)*q8*1.4;
    y = 0.5 + 0.30*sin(an)*q9;
    rad = 0.07 + 0.03*q1 + 0.04*act*(0.5 + q7);
    ang = an*2 + q22*3;
    sides = 3 + q21 + 2;
    r = 0.3 + 0.7*act; g = 0.25 + 0.35*act; b = 1 - 0.8*act;
    r2 = 0.1; g2 = 0.1; b2 = 0.4;
    border_r = 1; border_g = 0.7; border_b = 0.3; border_a = 0.3 + 0.6*q3;
    """))
    p.pixel = "zoom = zoom - 0.03*rad;"
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.99) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.25, 0.6) + GetBlur2(uv)*float3(0.2, 0.15, 0.5);
    c += float3(0.012, 0.01, 0.04);
""" + final(1.3) + "\n}"
    return p


def tunel_de_humo():
    p = nuevo("Tunel de Humo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.006 + 0.04*q1)*dt;
    {acota("av", 20)}
    gi = gi + (0.002 + 0.015*q22)*dt;
    {acota("gi", DOSPI)}
    q4 = av; q5 = gi;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + rand(100)*0.004;
    x = 0.5 + rr*cos(t*7)*q19; y = 0.5 + rr*sin(t*7)*q19;
    r = 1; g = 0.8; b = 0.5; a = q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.96).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.02;
    float a = atan2(d.y, d.x);
    float z = 0.25/r + q4;
    float tw = a*2.0 + z*0.6 + q5*3.0;
    float anillo = pow(abs(sin(z*3.1416)), 6.0);
    float veta = 0.5 + 0.5*sin(tw*3.0 + sin(z*2.0));
    float prof = saturate(r*2.2);
    float3 c = lerp(float3(0.10, 0.07, 0.38), float3(0.5, 0.5, 0.58), veta*0.6)*prof*0.6;
    c += float3(1.0, 0.55, 0.12)*anillo*prof*(0.25 + 0.6*q1);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


PRESETS = [humo_indigo, lamento_en_espiral, espejo_doblado, moire_de_doce,
           espirografo_lento, plasma_ambar, rueda_de_compases, tunel_de_humo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
