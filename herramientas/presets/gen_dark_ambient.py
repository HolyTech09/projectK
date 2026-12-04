"""Genera los presets projectK de Dark Ambient.

Uso: python gen_dark_ambient.py   -> regenera todo en presets_projectK/Dark Ambient

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (negro, verde abismo, rojo muy oscuro), en el movimiento
(lento, inquietante, sombras que se arrastran) y en la respuesta al ritmo (caidas largas):
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> destellos finos.

Las 8 tecnicas:
1. Niebla Abisal        - plasma de dominio deformado (ruido de humo) con rampa verde/rojo.
2. Espiral Hundida      - tunel en espiral que se traga la imagen hacia el centro.
3. Simetria Sombria     - caleidoscopio de 4 espejos sobre curvas de lissajous con estelas.
4. Moire Latente        - interferencia de anillos concentricos de dos centros que vagan.
5. Espirografo Espectral- hipotrocoides lentos con feedback que se desvanece.
6. Recursion Profunda   - fractal por funciones iteradas (dos copias giradas en el warp).
7. Vortices Gemelos     - campo de flujo de dos vortices que enroscan chispas.
8. Ecos Concentricos    - poligonos con instancias y feedback de zoom hacia afuera (ecos).

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en los dos ejes; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Dark Ambient")
GENERO = "Dark Ambient"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.9, kt=0.82, refr=0.25, umbral=1.18):
    """Bloque per_frame comun (caidas largas). q1 graves, q2 medios, q3 agudos, q6 cuenta de
    golpes, q7 envolvente del golpe, q8/q9 aspecto de figuras, q19 de olas, q18 ancho."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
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


def final(ganancia=1.4, pulso=0.35):
    """Pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.3*q7, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def niebla_abisal():
    """Plasma de dominio deformado: humo verde que se arrastra con vetas rojo sangre."""
    p = nuevo("Niebla Abisal")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.012*q2)*dt;
    {acota("fl", DOSPI*20)}
    q4 = fl;
    q5 = 0.4 + 0.6*min(q1, 1);
    zoom = 1.0 + 0.015*q1; rot = 0.002*sin(time*0.1);
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d + 0.25*float2(sin(d.y*3.0 + q4), cos(d.x*2.5 - q4*0.8));
    w += 0.15*float2(sin(w.y*5.0 - q4*1.3), sin(w.x*4.0 + q4*0.7));
    float v = sin(w.x*4.0 + q4) + sin(w.y*3.5 - q4*0.6) + sin(length(w)*7.0 - q4*1.5);
    float n = 0.5 + 0.5*sin(v*1.4);
    float veta = pow(abs(sin(v*3.0 + q4)), 14.0);
    float3 c = float3(0.02, 0.35, 0.18)*n*n*(0.8 + q5);
    c += float3(0.5, 0.02, 0.03)*veta*(0.4 + 0.8*q1);
    c += tex2D(sampler_main, uv).xyz*0.3;
    float2 nz = uv*texsize.xy*texsize_noise_lq.zw*0.7;
    c += float3(0.1, 0.4, 0.25)*step(0.985, tex2D(sampler_noise_lq, nz + rand_frame.xy).x)*q3;
""" + final(1.3) + "\n}"
    return p


def espiral_hundida():
    """Tunel en espiral que se traga la imagen hacia el centro; brazos verdes y rojos oscuros."""
    p = nuevo("Espiral Hundida")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.975 - 0.04*q1 + 0.02*rad;
    rot = (0.03 + 0.05*q2)*(1.1 - rad);
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    an = k*1.2566 - q4;
    rr = 0.5/q19 - u*0.2 + value1*0.02;
    x = 0.5 + rr*cos(an + u*1.5)*q19;
    y = 0.5 + rr*sin(an + u*1.5)*q19;
    r = if(k % 2, 0.45, 0.05); g = if(k % 2, 0.03, 0.5); b = if(k % 2, 0.04, 0.25);
    a = 0.6 + 0.4*q1;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.3; g = 0.9; b = 0.6; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.985, 0.98) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.4, 0.35);
    float2 d = (uv - 0.5)/aspect.yx;
    c *= saturate(length(d)*3.0);
    c += float3(0.02, 0.05, 0.035);
""" + final(1.5) + "\n}"
    return p


def simetria_sombria():
    """Caleidoscopio de 4 espejos sobre curvas de lissajous lentas con estelas que se hunden."""
    p = nuevo("Simetria Sombria")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 0.99 - 0.03*q1; rot = 0.004 + 0.01*q2;
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.4*q1;
    x = 0.5 + 0.35*sin(t*{a} + q4)*s*q19*q18;
    y = 0.5 + 0.35*sin(t*{b} - q4*0.7 + value1*0.3)*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.8;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", r="0.1", g="0.7", bb="0.4")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="5", b="4", r="0.7", g="0.05", bb="0.08")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.975, 0.965) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 - abs(uv - 0.5);
    float2 m2 = 0.5 + abs(uv - 0.5);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur2(m)*float3(0.15, 0.35, 0.25);
""" + final(1.4) + "\n}"
    return p


def moire_latente():
    """Interferencia de anillos de dos centros que vagan; el bajo empuja las ondas."""
    p = nuevo("Moire Latente")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.015*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.35*sin(q4), 0.2*cos(q4*1.3));
    float2 c2 = float2(-0.35*sin(q4*0.8), -0.2*sin(q4*1.1));
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float v = sin(r1*60.0 - q5*3.0)*sin(r2*60.0 - q5*3.0);
    float l = saturate(v)*0.8 + 0.22;
    float som = smoothstep(0.9, 0.1, min(r1, r2));
    float3 c = lerp(float3(0.3, 0.01, 0.02), float3(0.04, 0.55, 0.3), saturate(-v*0.5 + 0.5))*l;
    c *= 0.65 + 0.35*som;
    c += float3(0.2, 0.5, 0.4)*pow(saturate(v), 12.0)*q3;
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.4) + "\n}"
    return p


def espirografo_espectral():
    """Hipotrocoides lentos con feedback que se desvanece en verde y rojo profundo."""
    p = nuevo("Espirografo Espectral")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.02*q1; rot = -0.003;
    """
    p.pixel = "zoom = zoom - 0.01*rad;"
    hipo = """
    t = sample*6.2832*3;
    R = 1; rr = {k}; dd = 0.6 + 0.3*sin(q4*0.5) + 0.2*q3;
    px = (R - rr)*cos(t + q4) + dd*cos((R - rr)/rr*t - q4*{s});
    py = (R - rr)*sin(t + q4) - dd*sin((R - rr)/rr*t - q4*{s});
    sc = (0.3 + 0.08*q1)/(R - rr + dd);
    x = 0.5 + px*sc*q19*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.3*q1;
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(k="0.3333", s="1", r="0.05", g="0.6", b="0.35")))
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(k="0.2", s="-1.3", r="0.55", g="0.02", b="0.05")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.975, 0.975) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.05, 0.12, 0.09);
""" + final(1.5) + "\n}"
    return p


def recursion_profunda():
    """Fractal por funciones iteradas: dos copias giradas de la pantalla, que se abren con el bajo."""
    p = nuevo("Recursion Profunda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + 0.002*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.4*sin(time*0.07);
    q5 = 1.65 - 0.15*q1;
    q10 = 0.2*cos(orb); q11 = 0.2*sin(orb);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 0.4; g = 0.9; b = 0.6 + 0.3*q3; a = 1;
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
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.6, 0.95, 0.85);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.95, 0.5, 0.5));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*1.0 + GetBlur2(uv)*float3(0.5, 0.25, 0.2) + GetBlur3(uv)*float3(0.2, 0.35, 0.25);
    c = float3(c.r*0.7, c.g*0.85, c.b*0.6) + float3(0.07, 0.04, 0.02);
""" + final(1.6) + "\n}"
    return p


def vortices_gemelos():
    """Dos vortices que orbitan lento y enroscan chispas verdes y rojas en espirales."""
    p = nuevo("Vortices Gemelos")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.012*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;  q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;  q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.003 + 0.004*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*7);
    u = sample*7 - k;
    an = k*0.8976 + q4*1.5;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.55, 0.05); g = if(k % 2, 0.04, 0.6); b = if(k % 2, 0.05, 0.35);
    a = (0.4 + 0.6*min(q1 + q7*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.98, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.4, 0.35);
    float2 nz = uv*texsize.xy*texsize_noise_lq.zw*0.6;
    c += float3(0.2, 0.6, 0.45)*step(0.99, tex2D(sampler_noise_lq, nz + rand_frame.xy).x)*q3;
""" + final(1.5) + "\n}"
    return p


def ecos_concentricos():
    """Poligonos huecos (instancias) que laten con el bajo; el feedback los empuja hacia afuera
    girando, dejando ecos concentricos que se apagan en rojo oscuro."""
    p = nuevo("Ecos Concentricos")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.025 + 0.04*q1; rot = 0.006 + 0.02*q2;
    """
    p.pixel = "rot = rot*(0.4 + rad);"
    p.figuras.append(Figura(lados=5, instancias=3, aditiva=True, borde_grueso=True, rad=0.12,
                            a=0.0, borde_a=0.9, por_cuadro="""
    k = instance;
    sides = 3 + k*2;
    rad = (0.06 + k*0.05)*(1 + 0.6*q1);
    ang = q4*(1 + k)*if(k % 2, -1, 1);
    x = 0.5; y = 0.5;
    border_r = if(k % 2, 0.6, 0.05);
    border_g = if(k % 2, 0.04, 0.65);
    border_b = if(k % 2, 0.06, 0.4);
    border_a = 0.5 + 0.5*min(q1 + q7*0.3, 1);
    a = 0; a2 = 0;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.05*value1;
    x = 0.5 + rr*cos(t*7 + q4)*q19*q18;
    y = 0.5 + rr*sin(t*5 - q4)*q19;
    r = 0.4; g = 0.9; b = 0.7; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.955, 0.955) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.25, 0.2, 0.2);
""" + final(1.4) + "\n}"
    return p


PRESETS = [niebla_abisal, espiral_hundida, simetria_sombria, moire_latente,
           espirografo_espectral, recursion_profunda, vortices_gemelos, ecos_concentricos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
