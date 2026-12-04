"""Genera los presets projectK de Norteno (norteno, nortenas con acordeon y bajo sexto, polka).

Uso: python gen_norteno.py   -> regenera todo en presets_projectK/Norteno

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
caleidoscopio, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos,
ni instrumentos, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: azul mezclilla, ocre, cafe cuero y rojo;
- el caracter del movimiento: la polka en 2/4 da un salto constante (rebote a tempo, q21),
  el acordeon (medios) respira y ondula (fuelle, q22), y el bajo sexto marca el uno-dos
  alternando de lado (q20 = -1/+1 suavizado, cambia en cada golpe de bajo);
- la respuesta al ritmo: graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y
  ondulacion; agudos (q3) -> destellos finos.

Las 8 tecnicas:
  1. Vaiven de Mezclilla     - lissajous en espejo arriba/abajo cuya estela se barre a un lado y
                               al otro con el uno-dos.
  2. Fuelle Respirante       - moire de dos fuentes de anillos plisados (zigzag angular) que se
                               separan y juntan con el fuelle; el bajo empuja las ondas.
  3. Tunel Ocre              - tunel infinito procedural (1/r, angulo) con trama de cuadros que
                               se tuerce; el centro brinca de lado con el bajo sexto.
  4. Caleido de Cuero        - feedback liquido (remolino per_pixel) doblado en 6 pliegues cuyo
                               giro cambia de sentido en cada tiempo.
  5. Cuero Fundido           - campo de flujo que hierve en el warp con rampa de color por
                               intensidad (mezclilla -> cuero -> ocre) e isolineas rojas.
  6. Espirografo Alterno     - dos epitrocoides abiertos (mezclilla y rojo) que se turnan el
                               brillo en el uno y el dos.
  7. Recursion de Dos Tiempos- sistema de funciones iteradas de dos mapas en el warp: atractor
                               que se abre con el bajo y se tuerce hacia el lado del golpe.
  8. Remolino de Chispas     - chispas sembradas en dos vortices (izquierda/derecha); en cada
                               golpe manda el otro vortice.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes y q18 estira en x para llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Norteno")
GENERO = "Norteno"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.88, kt=0.74, refr=0.16, umbral=1.2):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida
    normalizada por fps), q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, tg.
    """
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


def polka():
    """Uno-dos del bajo sexto y rebote de la polka.

    q20 lado (-1 / +1 suavizado, cambia con cada golpe de bajo), q21 salto constante (rebote
    abs(sin) a tempo de polka, siempre vivo aunque no haya bateria), q22 fuelle del acordeon
    (respiracion lenta cuya amplitud crece con los medios)."""
    return f"""
    obj = if(cuenta % 2, 1, -1);
    lado = lado + (obj - lado)*min(0.22*dt, 1);
    bote = bote + (0.095 + 0.03*q1)*dt;
    {acota("bote", DOSPI*10)}
    resp = resp + (0.018 + 0.03*q2)*dt;
    {acota("resp", DOSPI*10)}
    q20 = lado;
    q21 = abs(sin(bote));
    q22 = sin(resp)*(0.5 + 0.5*min(q2 + mid_att*0.3, 1));
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.3*q7, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def vaiven_de_mezclilla():
    """Dos lissajous (mezclilla y ocre) reflejados arriba/abajo; el feedback barre las estelas
    a un lado y al otro con el uno-dos del bajo sexto y las hace ondular con el fuelle."""
    p = nuevo("Vaiven de Mezclilla")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.008 + 0.045*q1 + 0.012*q21;
    """
    p.pixel = """
    dx = 0.007*q20 + 0.004*sin(y*9 + q4*1.3)*(0.5 + q22);
    dy = 0.008*(y - 0.5)*(0.6 + q1);
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.3*q1 + 0.1*q21;
    u = sin(t*{a} + q4) + 0.25*sin(t*{c} - q4*0.5)*q22;
    w = sin(t*{b} - q4*0.7);
    x = 0.5 + u*0.42*q18*s*q19 + 0.06*q20*q19;
    y = 0.5 + (w*0.3*s + value1*0.04)*q19;
    r = {r}; g = {g}; b = {bb};
    a = 0.75 + 0.25*q3;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="5", r="0.3", g="0.5", bb="1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="3", c="7", r="1", g="0.65", bb="0.18")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.85, 0.82) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(uv.x, 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.15, 0.2, 0.4) + GetBlur2(m)*float3(0.12, 0.06, 0.03);
""" + final(1.3) + "\n}"
    return p


def fuelle_respirante():
    """Moire: dos fuentes de anillos plisados (el radio se quiebra en zigzag con el angulo) que
    se separan y se juntan con el fuelle de los medios y el lado del bajo sexto; el bajo empuja
    la fase de las ondas hacia afuera."""
    p = nuevo("Fuelle Respirante")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    ph = ph + (0.03 + 0.2*q1 + 0.05*q21)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    q5 = 0.18 + 0.08*q22;
    q10 = 0.05*q20;
    q11 = 22 + 5*q22;
    hu = hu + 0.002*dt;
    {acota("hu", DOSPI)}
    q12 = hu;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 p1 = d - float2(q5 + q10, 0.0);
    float2 p2 = d + float2(q5 - q10, 0.0);
    float a1 = atan2(p1.y, p1.x);
    float a2 = atan2(p2.y, p2.x);
    float r1 = length(p1)*(1.0 + 0.08*abs(frac(a1*1.9099) - 0.5));
    float r2 = length(p2)*(1.0 + 0.08*abs(frac(a2*1.9099 + 0.5) - 0.5));
    float v = sin(r1*q11 - q4) + sin(r2*q11 - q4*1.1);
    float fino = pow(abs(sin(v*1.5708)), 10.0);
    float suave = saturate(v*0.25 + 0.5);
    float3 mez = float3(0.16, 0.3, 0.62);
    float3 roj = float3(0.8, 0.1, 0.06);
    float3 ocr = float3(0.9, 0.62, 0.18);
    float3 pal = lerp(mez, roj, smoothstep(0.3, 0.8, suave*(0.7 + 0.3*sin(q12 + d.x*2.0))));
    float3 c = pal*(0.12 + 0.75*fino*(0.7 + 0.5*q1)) + ocr*fino*fino*(0.15 + 0.6*q3);
""" + final(1.3) + "\n}"
    return p


def tunel_ocre():
    """Tunel infinito (1/r, angulo) con trama de cuadros finos que se tuerce con los medios; el
    viaje lo empuja el bajo y el centro brinca de lado en el uno-dos."""
    p = nuevo("Tunel Ocre")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    viaje = viaje + (0.006 + 0.035*q1 + 0.006*q21)*dt;
    {acota("viaje", 40)}
    q4 = viaje;
    tw = tw + (0.003 + 0.02*q2)*dt*sign(sin(time*0.07) + 0.01);
    {acota("tw", DOSPI*10)}
    q5 = tw;
    q10 = 0.09*q20;
    q11 = 0.03*q21 - 0.015;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.3;
    float anillo = pow(abs(sin(z*6.2832)), 14.0);
    float rayo = pow(abs(sin(aa*5.0)), 16.0);
    float cruz = pow(abs(sin(z*12.566 + aa*2.0)), 20.0);
    float mezcla = 0.5 + 0.5*sin(z*1.3 + aa);
    float3 pal = lerp(float3(0.5, 0.27, 0.11), float3(0.95, 0.66, 0.2), anillo);
    float3 c = pal*(anillo*0.8 + 0.25*mezcla) + float3(0.2, 0.34, 0.7)*rayo*0.7;
    c += float3(0.9, 0.12, 0.06)*cruz*(0.3 + 0.8*q3);
    c *= saturate(r*3.5 - 0.05);
    c += float3(0.9, 0.5, 0.15)*0.25*q1*saturate(0.12/r - 0.4);
""" + final(1.4) + "\n}"
    return p


def caleido_de_cuero():
    """Feedback liquido (remolino per_pixel fuerte) que tuerce dos trazos de espectro; el comp
    lo dobla en 6 pliegues espejo y el giro del caleidoscopio cambia de sentido en cada tiempo."""
    p = nuevo("Caleido de Cuero")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    gi = gi + (0.004 + 0.012*q2)*dt*q20;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q5 = fa;
    q10 = 0.08*sin(q5*0.3);
    q11 = 0.05*cos(q5*0.23);
    zoom = 1.025 + 0.05*q1 + 0.01*q21;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - q5*2) + 0.06*q22*cos(ang*3 + q5);
    zoom = zoom + 0.04*sin(rad*12 - q5*3)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q5*2);
    x = 0.5 + rr*cos(t + q5)*q19*1.3;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    k = sample*2 - int(sample*2);
    r = 0.95; g = 0.55 + 0.2*k; b = 0.15;
    a = 0.85;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.24 + 0.05*value1)*cos(t*3 - q5)*sin(t + q5*0.2)*q19*1.4;
    y = 0.5 + (0.2 + 0.05*value1)*sin(t*2 + q5*0.7)*q19;
    r = 0.25 + 0.6*q3; g = 0.4; b = 0.95;
    a = 0.4 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.95, 0.93, 0.92) - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + (p + float2(q10, q11)*0.5)*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.35, 0.2, 0.12);
    c = float3(c.r, c.g*0.9, c.b*0.85) + float3(0.03, 0.015, 0.0);
""" + final(1.3) + "\n}"
    return p


def cuero_fundido():
    """Liquido que hierve: un campo de flujo per_pixel arrastra la luz, el warp la realza contra
    el desenfoque y la mete en vetas; el comp pinta por intensidad (mezclilla -> cuero -> ocre)
    con isolineas rojas. El bajo acelera el flujo y el uno-dos invierte su torsion."""
    p = nuevo("Cuero Fundido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.01*q3)*dt;
    {acota("hu", DOSPI)}
    q4 = fl; q5 = hu;
    q11 = 1 + 2*min(q1, 1) + 0.5*q21;
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*6.0 + q4*1.2) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*2 + q4))*q11;
    rot = 0.02*sin(rad*5 - q4)*(0.5 + q2)*q20;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.15*sin(t*2 + q4) + value1*0.1;
    x = 0.5 + rr*cos(t*3 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.7; b = 0.4; a = 0.2 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    c = saturate(c);
    float ola = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.02, 0.016, 0.012)*ola*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.2);
    float3 mez = float3(0.12, 0.24, 0.55);
    float3 cue = float3(0.55, 0.28, 0.11);
    float3 ocr = float3(1.0, 0.7, 0.22);
    float3 col = lerp(mez*l*2.0, cue, saturate(l*2.0 - 0.5));
    col = lerp(col, ocr, saturate(l*2.5 - 1.5));
    float banda = pow(abs(sin(l*9.0 + q5*2.0)), 8.0);
    c = col + float3(0.85, 0.08, 0.05)*banda*l*0.7 + GetBlur2(uv)*float3(0.1, 0.12, 0.2);
""" + final(1.9) + "\n}"
    return p


def espirografo_alterno():
    """Dos epitrocoides abiertos estirados a lo ancho, uno mezclilla y otro rojo; se turnan el
    brillo en el uno y el dos del bajo sexto, y el feedback los gira hacia el lado del golpe."""
    p = nuevo("Espirografo Alterno")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3.3 + 0.8*sin(time*0.05) + 0.3*q22;
    zoom = 1.0 + 0.04*q1 + 0.008*q21;
    rot = 0.012*q20 + 0.01*q2*q20;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 1.1 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + ({ox} + px*sc*1.7*q18)*q19;
    y = 0.5 + py*sc*q19;
    lu = 0.5 + 0.5*{sg}*q20;
    r = {r}; g = {g}; b = {b}; a = 0.15 + 0.6*lu;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", ox="-0.12", sg="1",
                                           r="0.3", g="0.5", b="1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", ox="0.12", sg="-1",
                                           r="1", g="0.18", b="0.1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.86) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.12, 0.07, 0.03);
    c += float3(0.02, 0.012, 0.005);
""" + final(1.2) + "\n}"
    return p


def recursion_de_dos_tiempos():
    """Recursion en el warp: cada cuadro la pantalla se vuelve dos copias suyas (izquierda y
    derecha) giradas en sentidos opuestos, mas una tercera al centro; el atractor se abre con
    el bajo, se tuerce con los medios y se carga hacia el lado del uno-dos."""
    p = nuevo("Recursion de Dos Tiempos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    gi = gi + (0.004 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = 0.6 + 0.35*sin(gi) + 0.15*q20;
    q5 = 1.85 - 0.25*q1 - 0.05*q21;
    q10 = 0.22 + 0.03*q22;
    q11 = 0.04*q20;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.09 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*2;
    y = 0.5 + rr*sin(t*2)*q19*2;
    r = 1; g = 0.7; b = 0.25 + 0.4*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10 + q11, 0.0))*q5;
    float2 d2 = (p + float2(q10 - q11, 0.0))*q5;
    float2 d3 = (p - float2(0.0, 0.18))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(-d3.x, d3.y);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.55, 0.7, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.55, 0.45));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.85, 0.55));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.3, 0.18, 0.1);
    c += float3(0.03, 0.025, 0.04);
""" + final(1.7) + "\n}"
    return p


def remolino_de_chispas():
    """Chispas sembradas en anillos que dos vortices (izquierda y derecha) enroscan; en cada
    golpe de bajo manda el otro vortice (uno-dos) y el bajo los aprieta."""
    p = nuevo("Remolino de Chispas")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + polka() + f"""
    orb = orb + (0.003 + 0.012*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 - 0.22*q8;  q11 = 0.5 + 0.05*sin(orb*2);
    q12 = 0.5 + 0.22*q8;  q13 = 0.5 - 0.05*sin(orb*2);
    q14 = (0.004 + 0.006*q1 + 0.002*q21)*(0.5 - 0.5*q20);
    q15 = (0.004 + 0.006*q1 + 0.002*q21)*(0.5 + 0.5*q20);
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = -q14*ay/d1 + q15*by/d2;
    dy = q14*ax/d1 - q15*bx/d2;
    zoom = 1.004 + 0.03*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    m = k % 4;
    r = if(equal(m,0), 0.3, if(equal(m,1), 1, if(equal(m,2), 0.65, 1)));
    g = if(equal(m,0), 0.5, if(equal(m,1), 0.7, if(equal(m,2), 0.35, 0.15)));
    b = if(equal(m,0), 1, if(equal(m,1), 0.2, if(equal(m,2), 0.15, 0.1)));
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.04, 0.03, 0.05);
""" + final(1.5) + "\n}"
    return p


PRESETS = [vaiven_de_mezclilla, fuelle_respirante, tunel_ocre, caleido_de_cuero,
           cuero_fundido, espirografo_alterno, recursion_de_dos_tiempos, remolino_de_chispas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
