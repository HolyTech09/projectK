"""Genera los presets projectK de Boogaloo (boogaloo latino, latin soul, shing-a-ling de los 60).

Uso: python gen_boogaloo.py   -> regenera todo en presets_projectK/Boogaloo

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta retro sesentera: mostaza, naranja, cafe y verde olivo (nada de neon frio);
- el caracter del movimiento: groove jugueton y rebote alegre (saltitos que suben y caen);
- la respuesta al ritmo: las palmas en 2 y 4. q6 cuenta golpes de bajo y con k%2 se separan
  los golpes "de palma" (pares): ahi cambia el lado, el sentido o el color.

Sincronia comun (ver ritmo()):
  q1 graves (pulso, escala, zoom, brillo), q2 medios (giro, forma), q3 agudos (chispas finas),
  q6 cuenta de golpes, q7 envolvente del ultimo golpe, q20 envolvente de palma (solo en los
  golpes pares), q21 lado (-1/+1 suavizado, alterna en cada golpe: el vaiven del 1-2-3-4),
  q22 rebote (salto parabolico 0->1->0 despues de cada golpe).
  Caidas normalizadas por fps (pow(k, dt)); fases con velocidad base para seguir vivos en calma.

Las 8 tecnicas:
  1. Rebote de Mostaza   - lissajous finos con espejo de 4 pliegues; la estela sube y rebota.
  2. Tunel de Ambar      - tunel procedural (1/r, angulo) con damero torcido; el giro alterna
                           de lado en cada palma.
  3. Plasma Sesentero    - plasma de senos posterizado en bandas retro (op-art), fase con el bajo.
  4. Caleido Jugueton    - feedback liquido (remolino per_pixel) doblado en 6 pliegues espejo.
  5. Moire de Palmas     - dos fuentes de anillos que se cruzan; los centros saltan de lado en
                           cada palma y el bajo abre los anillos.
  6. Espirografo Alegre  - dos hipotrocoides no enteros; cambian de petalos cada 4 golpes y
                           saltan con el rebote.
  7. Recursion Ocre      - poligonos de contorno fino anidados al infinito por zoom+giro de
                           feedback con deriva de tono; el giro cambia de sentido en las palmas.
  8. Chispas de Olivo    - campo de flujo que junta chispas en venas; la palma invierte el flujo.

Aspecto: en shaders se usa asp = texsize.x/texsize.y; en olas un circulo de radio R va con R*q19
en los dos ejes (q18 estira en x para el formato ancho); en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Boogaloo")
GENERO = "Boogaloo"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.75, refr=0.15, umbral=1.22):
    """Bloque per_frame comun. Ver docstring del modulo para el significado de las q."""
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
    par = equal(cuenta % 2, 0);
    vp = if(golpe*par, 1, vp*pow(0.84, dt));
    lado = lado + ((par*2 - 1) - lado)*min(0.22*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q20 = vp; q21 = lado; q22 = 4*vg*(1 - vg);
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


# rampa retro por intensidad: cafe -> naranja -> mostaza (en GLSL/HLSL, sobre 'l')
RAMPA = """    float3 col = lerp(float3(0.22, 0.10, 0.03), float3(1.0, 0.42, 0.05), saturate(l*2.0));
    col = lerp(col, float3(0.95, 0.76, 0.16), saturate(l*2.0 - 1.0));"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def rebote_de_mostaza():
    """Dos lissajous finos (mostaza y naranja) que se retuercen con los medios; el comp los
    refleja en 4 pliegues y el feedback los deja subir en estela con cada rebote."""
    p = nuevo("Rebote de Mostaza")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.005 + 0.02*q3)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.012 + 0.04*q1;
    rot = 0.006*q21;
    """
    p.pixel = """
    dy = -0.003 - 0.012*q22*(1 - rad);
    dx = 0.004*sin(y*8 + q5*2);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t - q5);
    w = sin(t*{b} - q4*0.8) + 0.25*sin(t*5 + q5);
    s = 0.8 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*0.42*q18*s*q19;
    y = 0.5 + (w*0.28*s + 0.06*q22)*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", r="1", g="0.72", bb="0.12")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="5", r="1", g="0.38", bb="0.05")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.86, 0.7) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float2 m2 = 1.0 - m;
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, m).xyz);
    c = max(c, tex2D(sampler_main, float2(m.x, m2.y)).xyz);
    c = max(c, tex2D(sampler_main, float2(m2.x, m.y)).xyz);
    c += GetBlur1(m)*float3(0.35, 0.22, 0.05) + float3(0.03, 0.025, 0.005);
""" + final(1.3) + "\n}"
    return p


def tunel_de_ambar():
    """Tunel infinito procedural: damero de bandas mostaza / olivo / cafe que corre hacia
    adentro empujado por el bajo; la torsion cambia de lado en cada palma."""
    p = nuevo("Tunel de Ambar")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.012 + 0.06*q1 + 0.02*q2)*dt;
    {acota("av", 20)}
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = av; q5 = gi;
    q10 = q21*(0.6 + 0.6*q20);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.02*q1 + value1*0.03;
    x = 0.5 + rr*cos(t + q5*2)*q19;
    y = 0.5 + rr*sin(t + q5*2)*q19;
    r = 1; g = 0.8; b = 0.3; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.97).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5;
    d.x *= asp;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.35/r + q4;
    float s = a*1.2732 + q10*z*0.6 + q5;
    float ch = sin(z*6.2832)*sin(s*3.1416);
    float banda = smoothstep(-0.15, 0.15, ch);
    float filo = 1.0 - smoothstep(0.0, 0.2, abs(ch));
    float3 col = lerp(float3(0.40, 0.46, 0.10), float3(0.95, 0.70, 0.12), banda);
    col = lerp(col, float3(0.30, 0.14, 0.04), 0.5 + 0.5*sin(z*1.3 + q5));
    col += float3(1.0, 0.45, 0.05)*filo*(0.4 + 0.8*q1);
    float niebla = saturate(r*2.6)*saturate(1.4 - r*0.4);
    float3 c = col*niebla*(0.55 + 0.35*q1) + tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2) + "\n}"
    return p


def plasma_sesentero():
    """Plasma de senos posterizado en cinco bandas de color retro (op-art de los 60); el bajo
    adelanta la fase, los medios doblan las ondas y los agudos encienden los bordes."""
    p = nuevo("Plasma Sesentero")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.004 + 0.05*q1)*dt;
    {acota("fb", 40)}
    q4 = fa; q5 = fb;
    q10 = 0.08*q22;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5;
    d.x *= asp;
    d.y -= q10;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7)
            + sin(length(d + float2(0.3*sin(q4*0.5), 0.2*cos(q4*0.4)))*9.0 - q4)
            + sin((d.x - d.y)*4.0 + q4*1.3);
    float f = frac(v*0.35 + q5*0.25);
    float k = floor(f*5.0);
    float3 col = float3(0.30, 0.15, 0.05);
    col = lerp(col, float3(1.0, 0.45, 0.06), step(0.5, k));
    col = lerp(col, float3(0.92, 0.72, 0.14), step(1.5, k));
    col = lerp(col, float3(0.42, 0.48, 0.12), step(2.5, k));
    col = lerp(col, float3(0.62, 0.32, 0.08), step(3.5, k));
    float borde = 1.0 - smoothstep(0.0, 0.06, abs(frac(f*5.0) - 0.5) - 0.44);
    col *= 0.75 + 0.3*min(q1, 1.0);
    col += float3(1.0, 0.85, 0.45)*borde*(0.1 + 0.5*q3);
    float3 c = col*0.8 + tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.3) + "\n}"
    return p


def caleido_jugueton():
    """Feedback liquido: un remolino per_pixel tuerce dos trazos de espectro; el comp lo dobla
    en 6 pliegues espejo; el sentido del remolino sigue el vaiven de las palmas."""
    p = nuevo("Caleido Jugueton")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    gi = gi + (0.002 + 0.01*q2)*dt*q21;
    {acota("gi", DOSPI)}
    q4 = fa; q5 = gi;
    q10 = 0.08*sin(fa*0.31); q11 = 0.06*cos(fa*0.27);
    zoom = 1.02 + 0.09*q1;
    q12 = 1.0 - 0.25*q1;
    """
    p.pixel = """
    rot = (0.06*sin(rad*8 - q4*1.7) + 0.05*q2*cos(ang*3 + q4))*q21;
    zoom = zoom + 0.04*sin(rad*12 - q4*3)*(0.4 + q1);
    dx = 0.005*sin(y*10 + q4);
    dy = 0.005*cos(x*9 - q4);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + rr*cos(t + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    r = 1; g = 0.5 + 0.3*sin(t*2); b = 0.08; a = 0.85;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.24 + 0.05*value1)*cos(t*3 - q4)*sin(t + q4*0.2)*q19;
    y = 0.5 + (0.16 + 0.05*value1)*sin(t*2 + q4*0.7)*q19;
    r = 0.55; g = 0.62; b = 0.12; a = 0.4 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.97, 0.94, 0.86) - 0.006);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q10, q11);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r*q12;
    p.x /= asp;
    float2 u = 0.5 + p + float2(q10, q11)*0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.3, 0.18, 0.04);
    c *= 0.6 + 0.9*min(q1, 1.0);
    c += float3(0.02, 0.016, 0.003);
""" + final(1.4, 0.4) + "\n}"
    return p


def moire_de_palmas():
    """Interferencia de dos fuentes de anillos finos: los centros saltan de un lado al otro en
    cada palma (2 y 4), el bajo abre los anillos y los medios los hacen girar en espiral."""
    p = nuevo("Moire de Palmas")
    p.base.update(decay=0.88, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.12*q1 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.004 + 0.02*q2)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    q10 = 0.22*q21 + 0.05*sin(fb*1.3);
    q11 = 0.08*sin(fb) + 0.05*q22;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.99).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5;
    d.x *= asp;
    float2 a1 = d - float2(q10, q11);
    float2 a2 = d + float2(q10, q11);
    float r1 = length(a1);
    float r2 = length(a2);
    float s1 = sin(r1*60.0 - q4*2.0 + atan2(a1.y, a1.x)*3.0);
    float s2 = sin(r2*60.0 - q4*2.0 - atan2(a2.y, a2.x)*3.0);
    float m = s1*s2;
    float suave = 0.5 + 0.5*m;
    float grueso = 0.5 + 0.5*sin((r1 - r2)*12.0 + q5*3.0);
    float3 col = lerp(float3(0.40, 0.46, 0.10), float3(1.0, 0.45, 0.05), grueso);
    col = lerp(col*0.25, col, suave);
    col += float3(0.95, 0.78, 0.2)*pow(suave, 8.0)*(0.3 + 0.7*q3);
    float vin = saturate(1.3 - length(d)*0.9);
    float3 c = col*vin*(0.6 + 0.3*q1 + 0.3*q20) + tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.1) + "\n}"
    return p


def espirografo_alegre():
    """Dos hipotrocoides abiertos (mostaza y olivo) que cambian de numero de petalos cada cuatro
    golpes, saltan con el rebote y dejan estela con eco de video espejado."""
    p = nuevo("Espirografo Alegre")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.08*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt*q21;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va = va + (0.004 + 0.01*q2)*dt;
    {acota("va", DOSPI*10)}
    q12 = va;
    zoom = 1.0 + 0.035*q1;
    rot = 0.01*q21;
    """
    p.pixel = "zoom = zoom - 0.02*rad; dy = -0.006*q22;"
    hipo = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) - dd*cos(t*kk + q4*{s})*0.6;
    py = sin(t) - dd*sin(t*kk - q4*{s})*0.6;
    sc = (0.30 + 0.05*q1 + 0.02*value1)/(1 + dd*0.6);
    ccx = 0.18*sin(q12*{fx});
    ccy = 0.05*cos(q12*1.3) + 0.08*q22;
    x = 0.5 + (ccx + px*sc*1.4*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="0.5", fx="1",
                                            r="1", g="0.72", b="0.15")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-1", dk="1.25", fx="-1.3",
                                            r="0.6", g="0.7", b="0.15")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.78) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.16, 0.04) + GetBlur3(uv)*0.06;
    c += float3(0.025, 0.015, 0.004);
""" + final(1.2) + "\n}"
    return p


def recursion_ocre():
    """Dos poligonos de contorno fino; el feedback (zoom > 1 con giro) los repite anidados al
    infinito hacia afuera, y el warp corre el tono de naranja a olivo a cafe en cada capa. El
    giro cambia de sentido en cada palma y el bajo separa las capas."""
    p = nuevo("Recursion Ocre")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    zoom = 1.06 + 0.05*q1;
    rot = (0.02 + 0.03*q2)*q21;
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = int(cuenta/2) % 3;
    q11 = equal(frame % 4, 0);
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*4 + q4)*q20;"
    p.figuras.append(Figura(lados=4, rad=0.12, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    sides = 4 + q10;
    x = 0.5; y = 0.5;
    rad = 0.12 + 0.05*q1 + 0.03*q22;
    ang = q4;
    border_r = 1; border_g = 0.55 + 0.25*q20; border_b = 0.08;
    border_a = 0.95*q11;
    """))
    p.figuras.append(Figura(lados=3, rad=0.07, a=0.0, a2=0.0, borde_a=0.8, borde_grueso=False,
                            por_cuadro="""
    sides = 3 + (q10 + 1) % 3;
    x = 0.5; y = 0.5;
    rad = 0.07 + 0.03*q3;
    ang = -q4*1.5;
    border_r = 0.65; border_g = 0.72; border_b = 0.15;
    border_a = (0.5 + 0.5*q3)*q11;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 h = float3(c.r*0.9 + c.g*0.1, c.g*0.85 + c.b*0.1 + c.r*0.06, c.b*0.7);
    ret = h*0.985 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.2, 0.05);
    c += float3(0.03, 0.02, 0.005);
""" + final(1.3) + "\n}"
    return p


def chispas_de_olivo():
    """Venas de luz: un campo de flujo arrastra chispas finas y las junta en filamentos; en cada
    palma el flujo se invierte de lado y el rebote empuja todo hacia arriba."""
    p = nuevo("Chispas de Olivo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.03*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.006*q3 + 0.004*q1;
    q10 = q21;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.7 + 0.9*sin(x*2.2 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.6*cos(y*9 + q4*1.5)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*8 - q4*1.2)) - 0.004*q22;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.8 + 0.2*q3; g = 0.85; b = 0.2;
    a = 0.6 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.45; b = 0.05;
    a = 0.2 + 0.6*q20;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.986, 0.98, 0.955) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(c0, float3(0.45, 0.45, 0.1))*1.5), 1.4)*1.3;
    float o = saturate(c0.g - c0.r*0.6)*2.0;
""" + RAMPA + """
    col = lerp(col, float3(0.45, 0.55, 0.12)*(0.5 + l), saturate(o));
    float3 c = col*saturate(l*3.0) + GetBlur1(uv)*float3(0.25, 0.16, 0.04) + float3(0.012, 0.01, 0.002);
""" + final(1.6) + "\n}"
    return p


PRESETS = [rebote_de_mostaza, tunel_de_ambar, plasma_sesentero, caleido_jugueton,
           moire_de_palmas, espirografo_alegre, recursion_ocre, chispas_de_olivo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
