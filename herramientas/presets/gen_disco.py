"""Genera los presets projectK de Disco (disco, funk de pista, nu-disco).

Uso: python gen_disco.py   -> regenera todo en presets_projectK/Disco

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (dorado, plata, rosa, azul), en el movimiento (giro constante
y elegante, barridos largos como cuerdas) y en el ritmo: cuatro al piso (q6 cuenta golpes de
bajo; q11 = golpe dentro del compas de 4), hi-hat abierto en contratiempo (agudos, q3) y
destellos finos de espejo.
- graves (q1, q7) -> pulso de escala/zoom y brillo;
- medios (q2)     -> giro y forma;
- agudos (q3)     -> chispas y destellos finos.

Las 8 tecnicas:
1. Facetas Giratorias   - caleidoscopio polar cuantizado en facetas con destellos (comp).
2. Tunel de Cuatro      - tunel de feedback con anillos que nacen en cada golpe.
3. Barrido de Cuerdas   - lissajous largos que barren la pantalla con estelas.
4. Moire Dorado         - plasma/moire de dos rejillas senoidales que giran.
5. Simetria de Plata    - feedback en espejo de 8 ejes (caleidoscopio warp).
6. Interferencia Rosa   - interferencia de ondas circulares de dos focos que orbitan.
7. Remolino Brillante   - campo de remolinos que arrastra chispas (per_pixel).
8. Espirografo Nocturno - hipotrocoides que cambian de petalos cada compas, con eco.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va con R*q19;
q18 estira en x para llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Disco")
GENERO = "Disco"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.80, refr=0.22, umbral=1.2):
    """Bloque per_frame comun. q1 graves, q2 medios, q3 agudos (con caida), q6 cuenta de
    golpes, q7 envolvente del golpe, q11 posicion en el compas (0..3), q8/q9/q19/q18 aspecto."""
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
    q11 = cuenta % 4;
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
def facetas_giratorias():
    """Caleidoscopio polar: la pantalla se parte en facetas (anillos x sectores) que giran;
    cada faceta toma un tono de la paleta y destella con los agudos."""
    p = nuevo("Facetas Giratorias")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    ch = ch + (0.3 + 2.0*q3)*dt;
    {acota("ch", 1000)}
    q5 = ch;
    zoom = 1.01 + 0.04*q1; rot = 0.01;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*q1 + value1*0.06;
    x = 0.5 + rr*cos(t*3 + q4)*cos(t)*q19*2*q18;
    y = 0.5 + rr*cos(t*3 + q4)*sin(t)*q19*2;
    r = 0.9; g = 0.85; b = 1; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.97) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float sec = floor(a*2.546 + 16.0);
    float ani = floor(r*14.0);
    float id = sec*7.13 + ani*3.71;
    float f = frac(sin(id)*43.7);
    float3 tono = lerp(lerp(float3(1.0, 0.75, 0.25), float3(0.8, 0.85, 0.95), step(0.33, f)),
                       lerp(float3(1.0, 0.35, 0.7), float3(0.25, 0.45, 1.0), step(0.8, f)), step(0.6, f));
    float borde = smoothstep(0.0, 0.08, frac(a*2.546))*smoothstep(0.0, 0.1, frac(r*14.0));
    float chispa = pow(saturate(sin(id*1.7 + q5)), 24.0)*(0.4 + q3);
    float base = 0.12 + 0.18*sin(id + q4*3.0) + 0.15*q7;
    float3 c = tono*(base + chispa)*borde*saturate(1.3 - r);
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.2, 0.15, 0.25);
""" + final(1.3) + "\n}"
    return p


def tunel_de_cuatro():
    """Tunel de feedback: cada golpe del cuatro al piso lanza un anillo de color distinto
    (dorado, plata, rosa, azul) que viaja hacia afuera girando."""
    p = nuevo("Tunel de Cuatro")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q12 = if(equal(q11,0), 1, if(equal(q11,1), 0.85, if(equal(q11,2), 1, 0.3)));
    q13 = if(equal(q11,0), 0.75, if(equal(q11,1), 0.88, if(equal(q11,2), 0.35, 0.5)));
    q14 = if(equal(q11,0), 0.2, if(equal(q11,1), 0.95, if(equal(q11,2), 0.7, 1)));
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.06*q1 - 0.03*rad;
    rot = (0.03 + 0.06*q2)*(1 - rad);
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.05*q7 + value1*0.02 + 0.01*sin(t*8 + q4*4);
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = q12; g = q13; b = q14; a = 0.35 + 0.65*q7;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832*7;
    rr = 0.1 + sample*0.35;
    x = 0.5 + rr*cos(t - q4*2)*q19*q18;
    y = 0.5 + rr*sin(t - q4*2)*q19;
    r = 1; g = 0.95; b = 1; a = q3*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.15, 0.25);
    c += float3(0.01, 0.005, 0.02);
""" + final(1.3) + "\n}"
    return p


def barrido_de_cuerdas():
    """Lissajous largos y finos que barren la pantalla como secciones de cuerdas; las estelas
    se desplazan en diagonal y los medios cambian la fase."""
    p = nuevo("Barrido de Cuerdas")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ba = ba + (0.006 + 0.04*q2)*dt;
    {acota("ba", DOSPI*20)}
    q4 = ba;
    q5 = sin(time*0.13);
    zoom = 1.005 + 0.03*q1; rot = 0.004*q5;
    """
    p.pixel = """
    dx = 0.004*sin(y*6 + q4);
    dy = -0.003 - 0.004*q1;
    """
    curva = """
    t = sample*6.2832;
    x = 0.5 + 0.45*sin(t*{a} + q4*{s})*q18*q19*1.2;
    y = 0.5 + (0.38*sin(t*{b} + q4*0.7) + value1*0.04)*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.55 + 0.3*q1;
    """
    for a, b, s, r, g, bb in (("3", "2", "1", "1", "0.75", "0.2"),
                              ("5", "4", "-0.8", "1", "0.35", "0.75"),
                              ("2", "5", "0.6", "0.3", "0.5", "1")):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                          por_punto=curva.format(a=a, b=b, s=s, r=r, g=g, bb=bb)))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.1, 0.08, 0.15);
    c += float3(0.6, 0.7, 0.9)*pow(saturate(GetBlur1(uv).x), 3.0)*q3*0.5;
""" + final(1.3) + "\n}"
    return p


def moire_dorado():
    """Moire: dos rejillas finas de lineas senoidales que giran en sentidos opuestos; donde se
    cruzan aparecen franjas lentas doradas y azules. El bajo abre la rejilla."""
    p = nuevo("Moire Dorado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.002 + 0.01*q2)*dt;
    {acota("ga", DOSPI*10)}
    q4 = ga;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.08*q1 + value1*0.05;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.5; b = 0.8; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q4); float sa = sin(q4);
    float2 p1 = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float2 p2 = float2(d.x*ca + d.y*sa, -d.x*sa + d.y*ca);
    float k = 60.0 - 12.0*q1;
    float l1 = 0.5 + 0.5*sin(p1.x*k + q4*5.0);
    float l2 = 0.5 + 0.5*sin(p2.x*k - q4*4.0 + length(d)*6.0);
    float m = l1*l2;
    float f = 0.5 + 0.5*sin((l1 - l2)*3.0 + q4*2.0);
    float3 col = lerp(float3(0.15, 0.3, 0.9), float3(1.0, 0.72, 0.2), f);
    float3 c = col*m*(0.35 + 0.3*q7) + float3(0.9, 0.9, 1.0)*pow(m, 12.0)*(0.15 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz*0.7 + col*0.03;
""" + final(1.5) + "\n}"
    return p


def simetria_de_plata():
    """Caleidoscopio de feedback: el warp dobla la imagen previa en 8 ejes y la gira; curvas
    plateadas y rosas alimentan la simetria."""
    p = nuevo("Simetria de Plata")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = 0.985 - 0.03*q1;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.3*sin(t*2 + q4*3) + 0.1*sin(t*7))*q19*q18;
    y = 0.5 + (0.3*cos(t*3 - q4*2) + value1*0.05)*q19;
    r = 0.85; g = 0.9; b = 1; a = 0.7;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.15 + 0.2*sample + value2*0.03;
    x = 0.5 + rr*cos(t*5 - q4*4)*q19;
    y = 0.5 + rr*sin(t*5 - q4*4)*q19;
    r = 1; g = 0.35; b = 0.75; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d)*q5;
    float a = atan2(d.y, d.x) + 0.01 + 0.02*q2;
    float s = 0.7854;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 u = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*float3(0.965, 0.955, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.25, 0.35);
    c += float3(0.01, 0.01, 0.025);
""" + final(1.4) + "\n}"
    return p


def interferencia_rosa():
    """Interferencia de dos focos de ondas circulares que orbitan; las franjas rosa y azul se
    empujan con el bajo y brillan en las crestas con los agudos."""
    p = nuevo("Interferencia Rosa")
    p.base.update(decay=0.88, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    on = on + (0.05 + 0.25*q1)*dt;
    {acota("on", DOSPI*20)}
    q4 = orb; q5 = on;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.9; g = 0.92; b = 1; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 f1 = float2(cos(q4), sin(q4*1.3))*0.35;
    float2 f2 = -f1;
    float w1 = sin(length(d - f1)*40.0 - q5*2.0);
    float w2 = sin(length(d - f2)*40.0 - q5*2.0);
    float v = w1 + w2;
    float cresta = pow(saturate(v*0.5), 6.0);
    float lado = 0.5 + 0.5*sin(v*1.5 + q4);
    float3 col = lerp(float3(1.0, 0.3, 0.65), float3(0.2, 0.4, 1.0), lado);
    float3 c = col*(0.12 + 0.5*abs(v)*0.5*(0.6 + 0.4*q7)) + float3(1.0, 0.85, 0.5)*cresta*(0.2 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def remolino_brillante():
    """Campo de remolinos (per_pixel) que arrastra chispas plateadas y doradas; el bajo acelera
    el flujo y cada compas de cuatro invierte suavemente el giro."""
    p = nuevo("Remolino Brillante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = if(below(q6 % 8, 3.5), 1, -1);
    sent = sent + (obj - sent)*min(0.05*dt, 1);
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl; q10 = sent;
    q5 = 0.004 + 0.006*q1;
    zoom = 1.0;
    """
    p.pixel = """
    dx = q5*(sin(y*8 + q4) + 0.6*cos(rad*12 - q4*2));
    dy = q5*(cos(x*7 - q4) + 0.6*sin(ang*3 + q4));
    rot = 0.015*sin(rad*5 - q4)*q10*(0.6 + q2);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(4);
    r = if(below(k, 2), 1, 0.6); g = if(below(k, 2), 0.75, 0.75); b = if(below(k, 1), 0.25, 1);
    a = 0.35 + 0.45*min(q1 + q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.98, 0.99) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.33, 0.34));
    float3 tinte = lerp(float3(0.3, 0.35, 0.9), float3(1.0, 0.45, 0.75), saturate(l*2.0));
    c = c*0.9 + tinte*l + GetBlur1(uv)*float3(0.45, 0.4, 0.6) + float3(0.01, 0.01, 0.03);
""" + final(1.9) + "\n}"
    return p


def espirografo_nocturno():
    """Espirografo: hipotrocoides dorado y azul que cambian de numero de petalos cada compas,
    con eco de video espejado y estelas que giran con los medios."""
    p = nuevo("Espirografo Nocturno")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.035*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.2*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18*1.3;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0.33", s="1", r="1", g="0.75", b="0.2")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="1.5", s="-1", r="0.3", g="0.5", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.985) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.08, 0.04, 0.1);
    c += float3(0.01, 0.005, 0.02);
""" + final(1.2) + "\n}"
    return p


PRESETS = [facetas_giratorias, tunel_de_cuatro, barrido_de_cuerdas, moire_dorado,
           simetria_de_plata, interferencia_rosa, remolino_brillante, espirografo_nocturno]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
