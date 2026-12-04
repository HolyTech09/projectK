"""Genera los presets projectK de Industrial (industrial, EBM, noise, rhythmic noise).

Uso: python gen_industrial.py   -> regenera todo en presets_projectK/Industrial

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (oxido, gris metal, naranja chispa, negro), en el movimiento
mecanico (giros a pasos fijos que saltan con cada golpe y frenan en seco, repeticion maquinal)
y en la distorsion (posterizado, cuantizado, rejillas). Sincronia:
- graves (q1) -> pulso de escala/zoom y brillo; q7 envolvente del golpe; q10 angulo a pasos;
- medios (q2) -> giro y forma; agudos (q3) -> chispas y detalle fino.

Las 8 tecnicas:
1. Caleidoscopio Dentado   - simetria angular de 8 sectores sobre feedback, giro a pasos.
2. Tunel de Pistones       - tunel de zoom por pixel con rayos radiales que golpea a pasos.
3. Rejilla Moire           - moire de dos rejillas finas giradas que se deslizan.
4. Espirografo Mecanico    - hipotrocoides con estelas, numero de lazos cambia por golpes.
5. Plasma Oxidado          - plasma senoidal posterizado (distorsion por cuantizado).
6. Remolino de Chispas     - campo de vortice que enrosca chispas naranjas en feedback.
7. Interferencia de Prensa - anillos de dos focos que se aprietan con el bajo.
8. Recursion Remachada     - fractal por recursion (cuatro copias en cuadro) en el warp.

Aspecto: igual que gen_salsa (shaders con (uv-0.5)/aspect.yx, olas con q19, q18 ancho).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Industrial")
GENERO = "Industrial"
DOSPI = 6.2832


def ritmo(kb=0.78, km=0.85, kt=0.70, refr=0.14, umbral=1.22):
    """Bloque per_frame comun. q1 graves, q2 medios, q3 agudos (con caida normalizada por fps),
    q6 contador de golpes, q7 envolvente del golpe, q8/q9/q19 aspecto, q18 factor de ancho.
    q10 angulo mecanico: salta un paso fijo con cada golpe y frena en seco."""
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
    obj = obj + golpe*0.3927 + 0.0008*dt;
    obj = obj - int(obj/62.832)*62.832;
    pas = if(above(abs(obj - pas), 3), obj, pas + (obj - pas)*min(0.3*dt, 1));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = pas;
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


# rampa industrial por intensidad: negro -> oxido -> naranja chispa -> gris claro
RAMPA = """
    float3 ox = float3(0.55, 0.2, 0.06);
    float3 ch = float3(1.0, 0.55, 0.12);
    float3 gm = float3(0.62, 0.65, 0.7);
    float3 col = lerp(ox*l*2.0, lerp(ox, ch, saturate(l*2.0 - 0.5)), step(0.5, l));
    col = lerp(col, gm, saturate(l*3.0 - 2.2));
"""


def caleidoscopio_dentado():
    p = nuevo("Caleidoscopio Dentado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.02 + 0.06*q1;
    rot = 0;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.1*sin(t*4 + q4) + 0.06*value1 + 0.05*q1;
    x = 0.5 + rr*cos(t*3 - q4)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    r = 1; g = 0.5 + 0.3*q3; b = 0.12; a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.85) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q10;
    float s = 0.7854;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.18, 0.08);
    c += float3(0.03, 0.03, 0.035)*(1.0 - r);
""" + final(1.4) + "\n}"
    return p


def tunel_de_pistones():
    p = nuevo("Tunel de Pistones")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q11 = 0.04 + 0.1*q7;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.02 + q11 - 0.03*rad;
    rot = 0.02*sin(q10*2);
    """
    p.olas.append(Ola(samples=640, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q10;
    rr = 0.03 + u*0.5/q19;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.6, 1); g = if(k % 2, 0.62, 0.45); b = if(k % 2, 0.68, 0.1);
    a = (0.3 + 0.7*min(q1 + q7, 1))*(1 - u*0.6)*below(u, 0.97);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.04*q1 + 0.02*value1;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.6; b = 0.2; a = 0.5 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.88, 0.86) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.02;
    float a = atan2(d.y, d.x);
    float z = 0.4/r + q4*3.0 + q10*2.0;
    float an = sin(z*3.14159);
    float l = pow(abs(an), 6.0)*(0.15 + 0.85*min(q1 + q7*0.6, 1.0))*saturate(r*2.5);
    l += pow(abs(sin(a*8.0 + q10*2.0)), 30.0)*0.25*saturate(r*3.0);
""" + RAMPA + """
    float3 c = col + tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.3, 0.15, 0.08);
""" + final(1.4, 0.3) + "\n}"
    return p


def rejilla_moire():
    p = nuevo("Rejilla Moire")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.012*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    q11 = 0.05 + 0.04*sin(q4) + 0.03*q7;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    x = sample;
    y = 0.5 + value1*0.2*(0.6 + q1);
    r = 1; g = 0.55; b = 0.15; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a1 = q10*0.25;
    float a2 = a1 + q11;
    float g1 = sin((d.x*cos(a1) + d.y*sin(a1))*120.0 + q5);
    float g2 = sin((d.x*cos(a2) + d.y*sin(a2))*120.0 - q5*0.5);
    float m = saturate(g1*g2*0.5 + 0.5);
    float env = 0.5 + 0.5*sin(length(d)*6.0 - q5*0.3);
    float l = m*(0.35 + 0.35*env + 0.2*q1);
""" + RAMPA + """
    float3 c = col + tex2D(sampler_main, uv).xyz*float3(1.0, 0.7, 0.4);
""" + final(1.3) + "\n}"
    return p


def espirografo_mecanico():
    p = nuevo("Espirografo Mecanico")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    ob = if(equal(k, 0), 3, if(equal(k, 1), 5, 7));
    nk = nk + (ob - nk)*min(0.25*dt, 1);
    q11 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.99 + 0.04*q1;
    rot = 0.01*sin(q10*4);
    """
    hipo = """
    t = sample*6.2832*{v};
    kk = q11 + {dk};
    px = cos(t) + {d}*cos(t*kk + q4*{s} + q10);
    py = sin(t) - {d}*sin(t*kk + q4*{s} + q10);
    sc = (0.32 + 0.06*q1 + 0.02*value1)/(1 + {d});
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g} + 0.2*q3; b = {b}; a = 0.7;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="1", dk="0", d="0.9", s="1",
                                            r="1", g="0.5", b="0.12")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="2", dk="0.5", d="0.6", s="-0.7",
                                            r="0.6", g="0.63", b="0.7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.9, 0.86) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur2(uv)*float3(0.2, 0.08, 0.03);
    c += float3(0.02, 0.015, 0.012);
""" + final(1.3) + "\n}"
    return p


def plasma_oxidado():
    p = nuevo("Plasma Oxidado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q11 = 4 + int(3*min(q7, 1));
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.6; b = 0.2; a = q3*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(length(d)*11.0 - q5)
            + sin((d.x - d.y)*4.0 + q4*1.4 + q10);
    float l = 0.5 + 0.125*v;
    l = floor(l*q11)/q11;
    l = l*(0.75 + 0.35*q1);
""" + RAMPA + """
    float3 c = col + tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def remolino_de_chispas():
    p = nuevo("Remolino de Chispas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q11 = 0.06 + 0.08*q1 + 0.04*q2;
    zoom = 1.0;
    """
    p.pixel = """
    rot = q11*(1.1 - rad)*sign(sin(q10*2) + 0.01);
    zoom = 1.006 + 0.03*q1 - 0.01*rad;
    dx = 0.004*sin(y*9 + q4);
    dy = 0.004*cos(x*7 - q4);
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*10);
    u = sample*10 - k;
    an = k*0.6283 + q4*3;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.45 + 0.3*q3; b = 0.1; a = (0.35 + 0.5*min(q1 + q3, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.94, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.5, 0.35, 0.15))*1.3);
""" + RAMPA + """
    c = col + GetBlur1(uv)*float3(0.25, 0.12, 0.05) + float3(0.025, 0.025, 0.03);
""" + final(1.4) + "\n}"
    return p


def interferencia_de_prensa():
    p = nuevo("Interferencia de Prensa")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.1*q1)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.004 + 0.02*q2)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    q11 = 0.35 - 0.2*min(q7, 1);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*1.8;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.7; g = 0.72; b = 0.78; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 f = float2(cos(q5), sin(q5)*0.5)*q11;
    float r1 = length(d - f);
    float r2 = length(d + f);
    float w = sin(r1*45.0 - q4) + sin(r2*45.0 - q4);
    float l = saturate(0.25 + 0.3*w)*(0.7 + 0.4*q1);
    l += pow(abs(sin(w*3.0)), 12.0)*0.3*q3;
""" + RAMPA + """
    float3 c = col + tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def recursion_remachada():
    p = nuevo("Recursion Remachada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q4 = q10*0.5 + 0.2*sin(time*0.13);
    q5 = 1.85 - 0.2*q1;
    q11 = 0.22 + 0.03*sin(time*0.2) + 0.02*q2;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*4)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*4)*sin(t)*q19*2;
    r = 1; g = 0.55 + 0.3*q3; b = 0.15; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 r = float2(p.x*ca - p.y*sa, p.x*sa + p.y*ca);
    float2 u1 = 0.5 + (r - float2(q11, q11))*q5;
    float2 u2 = 0.5 + (r - float2(-q11, q11))*q5;
    float2 u3 = 0.5 + (r - float2(q11, -q11))*q5;
    float2 u4 = 0.5 + (r - float2(-q11, -q11))*q5;
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.8, 0.6);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.85, 0.88, 0.92));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.6, 0.35));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.9, 0.9, 0.9));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.4, 0.15, 0.05);
    c += float3(0.03, 0.02, 0.015);
""" + final(1.6) + "\n}"
    return p


PRESETS = [caleidoscopio_dentado, tunel_de_pistones, rejilla_moire, espirografo_mecanico,
           plasma_oxidado, remolino_de_chispas, interferencia_de_prensa, recursion_remachada]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
