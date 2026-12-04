"""Genera los presets projectK de Surf Rock (surf instrumental, surf garage, reverb surf).

Uso: python gen_surf_rock.py   -> regenera todo en presets_projectK/Surf Rock

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni olas literales,
ni playas, ni tablas, ni guitarras, ni cielos, ni texto. El genero se nota solo en:
- la paleta: turquesa, coral, blanco espuma y arena sobre un fondo azul petroleo muy oscuro;
- el movimiento: la REVERB DE MUELLE se ve como ecos que tiemblan (un oscilador amortiguado
  q16 que se dispara con cada golpe de bajo y hace vibrar copias, centros y fases a ~7 Hz);
  el PICKING RAPIDO (tremolo de la guitarra) se ve como trazos ondulantes: los medios y agudos
  aceleran una fase fina (q5) que riza las curvas y las isolineas;
- el ritmo: graves (q1) -> escala, zoom y brillo; medios (q2) -> giro y forma; agudos (q3) ->
  destellos finos y rizo del trazo; la bateria surf (rapida, de redoblante) dispara el muelle.

Las 8 tecnicas (cada una distinta):
  1. Eco de Muelle        - dos lissajous finos en espejo vertical; el comp suma cuatro ecos
                            desplazados que tiemblan con el muelle y se aclaran a blanco espuma.
  2. Espiral de Tremolo   - espiral de Arquimedes con rizo de picking que el feedback (zoom y
                            giro) multiplica en capas que se enroscan hacia afuera.
  3. Espuma Fractal       - sistema de funciones iteradas en el warp: cuatro copias giradas de la
                            pantalla forman un atractor que vibra con el muelle.
  4. Moire de Coral       - interferencia de dos familias de anillos finos cuyos centros tiemblan;
                            el bajo comprime la longitud de onda.
  5. Tunel Reverberado    - tunel procedural (1/r, angulo) en el comp, a cuadros arena y
                            turquesa, cuyas paredes se sacuden con el eco del muelle.
  6. Caleido Salino       - feedback liquido (remolino per_pixel) doblado en 6 pliegues con un
                            centro que deambula.
  7. Isolineas de Arena   - plasma con dominio torcido dibujado solo como curvas de nivel; el
                            picking riza las lineas.
  8. Vortice de Espuma    - chispas arrastradas por dos vortices opuestos que tiemblan; rampa
                            petroleo -> turquesa -> espuma con brillos coral.

Sincronia comun (ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada
por fps), q6 cuenta de golpes, q7 envolvente del ultimo golpe, q16 temblor del muelle (con
signo), q17 amplitud del muelle, q5 fase de picking, q8/q9 aspecto de figuras, q19 aspecto de
olas, q18 factor de ancho. En shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Surf Rock")
GENERO = "Surf Rock"
DOSPI = 6.2832


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def ritmo(kb=0.80, km=0.85, kt=0.72, refr=0.12, umbral=1.2, muelle=0.90):
    """Bloque per_frame comun (surf: tempo alto, caidas rapidas) + muelle de reverb.

    q1 graves, q2 medios, q3 agudos (con caida), q6 cuenta de golpes (0..239), q7 envolvente
    del ultimo golpe, q16 temblor del muelle (oscila ~7 Hz y se apaga con caida 'muelle'),
    q17 amplitud del muelle (nunca 0: siempre hay un temblor minimo), q5 fase de picking,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe.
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
    am = if(golpe, 1, am*pow({muelle}, dt));
    fm = fm + 0.75*dt;
    {acota("fm", DOSPI*20)}
    pk = pk + (0.05 + 0.35*vm + 0.6*vt)*dt;
    {acota("pk", DOSPI*20)}
    q1 = vb; q2 = vm; q3 = vt;
    q5 = pk;
    q6 = cuenta; q7 = vg;
    q17 = 0.12 + 0.88*am;
    q16 = q17*sin(fm);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def eco_de_muelle():
    """Dos lissajous finos (turquesa y coral) en espejo vertical; el comp suma cuatro ecos
    desplazados cuyo corrimiento oscila con el muelle (cada eco con su propia fase), de modo que
    cada golpe deja la imagen temblando y repetida, aclarada hacia blanco espuma."""
    p = nuevo("Eco de Muelle")
    p.base.update(decay=0.86, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q20 = 0.035*q17*sin(fm);
    q21 = 0.035*q17*sin(fm - 1.3);
    q22 = 0.035*q17*sin(fm - 2.6);
    q23 = 0.035*q17*sin(fm - 3.9);
    zoom = 1.01 + 0.05*q1;
    rot = 0;
    """
    p.pixel = """
    dy = 0.004*sin(x*12 + q5)*(0.3 + q3);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) + 0.06*(0.3 + q3)*sin(t*40 + q5*3);
    w = cos(t*{b} - q4*0.7)*sin(t + q4*0.3);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="3", b="2", ex="0.7", ey="0.4",
                                             r="0.05", g="0.95", bb="0.85")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="2", b="5", ex="0.55", ey="0.35",
                                             r="1", g="0.45", bb="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.95, 0.95) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz;
    c += tex2D(sampler_main, m + float2(q20, 0.0)).xyz*float3(0.55, 0.65, 0.65);
    c += tex2D(sampler_main, m + float2(q21*2.0, 0.0)).xyz*float3(0.4, 0.45, 0.45);
    c += tex2D(sampler_main, m + float2(q22*3.0, 0.0)).xyz*float3(0.3, 0.3, 0.3);
    c += tex2D(sampler_main, m + float2(q23*4.0, 0.0)).xyz*float3(0.22, 0.22, 0.2);
    c += GetBlur1(m)*float3(0.1, 0.25, 0.25);
    c += float3(0.0, 0.015, 0.02);
""" + final(1.0) + "\n}"
    return p


def espiral_de_tremolo():
    """Espiral de Arquimedes cuyo trazo esta rizado por el picking (rizo fino que acelera con
    medios y agudos); el feedback con zoom y giro la multiplica en capas que se enroscan hacia
    afuera, alternando turquesa y coral."""
    p = nuevo("Espiral de Tremolo")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.02 + 0.08*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = int(cuenta/4) % 2;
    zoom = 1.03 + 0.08*q1;
    rot = 0.015 + 0.04*q2 + 0.03*q16;
    """
    p.pixel = "zoom = zoom - 0.03*rad;"
    p.olas.append(Ola(samples=640, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832*3;
    rr = (0.02 + sample*0.33)*(1 + 0.25*q1);
    rr = rr*(1 + (0.04 + 0.08*q3)*sin(t*14 + q5*4));
    an = t + q4;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(q10, 1, 0.05); g = if(q10, 0.48, 0.9); b = if(q10, 0.38, 0.85);
    a = 0.5 + 0.5*sample;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.05*q3 + value1*0.04;
    x = 0.5 + rr*cos(t*3 - q5)*q19;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    r = 0.95; g = 0.97; b = 0.9; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.96, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.3, 0.3);
    c += float3(0.0, 0.012, 0.018);
""" + final(1.2) + "\n}"
    return p


def espuma_fractal():
    """IFS en el warp: cada cuadro la pantalla se vuelve cuatro copias suyas giradas y a menos
    de la mitad; los centros de las copias tiemblan con el muelle y el giro sigue a los medios.
    El atractor resulta una espuma ramificada blanca y turquesa con vetas arena."""
    p = nuevo("Espuma Fractal")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi + 0.35*sin(time*0.19);
    q11 = 2.05 - 0.25*q1;
    dd = 0.25 + 0.03*q16;
    q12 = dd*cos(gi*0.5);             q13 = dd*sin(gi*0.5);
    q14 = dd*cos(gi*0.5 + 1.5708);    q15 = dd*sin(gi*0.5 + 1.5708);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.09 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*3 + q5)*q19*2;
    y = 0.5 + rr*sin(t*4 - q4)*q19*2;
    r = 0.85 + 0.15*q3; g = 1; b = 0.95; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q12, q13))*q11;
    float2 d2 = (p + float2(q12, q13))*q11;
    float2 d3 = (p - float2(q14, q15))*q11;
    float2 d4 = (p + float2(q14, q15))*q11;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(d4.x*ca - d4.y*sa, -d4.x*sa - d4.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.7, 0.98, 0.95);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.98, 0.9, 0.7));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.6, 0.95, 0.92));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.98, 0.7, 0.62));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*float3(0.4, 0.8, 0.8) + GetBlur2(uv)*float3(0.1, 0.35, 0.35);
    c += float3(0.0, 0.02, 0.03);
""" + final(1.5) + "\n}"
    return p


def moire_de_coral():
    """Moire: dos familias de anillos finos (coral y turquesa) con centros que orbitan y
    tiemblan con el muelle; su producto deja franjas de interferencia que se deslizan. El bajo
    comprime la longitud de onda y enciende el cruce; los agudos dan brillo espuma a las crestas."""
    p = nuevo("Moire de Coral")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.006 + 0.03*q2)*dt;
    {acota("orb", DOSPI*10)}
    fa = fa + (0.03 + 0.12*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 0.32*cos(orb) + 0.03*q16;   q11 = 0.18*sin(orb*1.3);
    q12 = -0.32*cos(orb*0.8);         q13 = 0.18*sin(orb*0.9 + 1) + 0.03*q16;
    q14 = 46.0 + 14.0*q1;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t + q5)*q19*1.5;
    y = 0.5 + rr*sin(t*2 - q5)*q19;
    r = 0.95; g = 0.97; b = 0.9; a = 0.15 + 0.5*q3;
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
    float a1 = 0.5 + 0.5*sin(r1*q14 - q4);
    float a2 = 0.5 + 0.5*sin(r2*q14*1.07 + q4*0.8);
    float cruce = a1*a2;
    float3 c = float3(1.0, 0.42, 0.32)*a1*0.22 + float3(0.0, 0.8, 0.75)*a2*0.22;
    c += float3(0.95, 0.97, 0.9)*pow(cruce, 6.0)*(0.25 + 0.6*q1 + 0.4*q3);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.25, 0.3) + "\n}"
    return p


def tunel_reverberado():
    """Tunel procedural (profundidad 1/r y angulo) en el comp: un tablero arena / turquesa que
    viaja hacia el fondo; el bajo acelera el viaje, los medios tuercen el tunel y el muelle
    sacude las paredes (el angulo vibra mas cerca de la boca)."""
    p = nuevo("Tunel Reverberado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.012 + 0.05*q1)*dt;
    {acota("via", 40)}
    tw = tw + (0.004 + 0.02*q2)*dt;
    {acota("tw", DOSPI*10)}
    q4 = via; q10 = tw;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.95; g = 0.97; b = 0.9; a = 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.25/r;
    a += q10 + z*0.15*sin(q10) + q16*0.12*r;
    float u = z*2.0 + q4;
    float v = a*1.9099;
    float ch = sin(u*3.1416)*sin(v*3.1416*2.0);
    float borde = pow(1.0 - abs(ch), 10.0);
    float lado = step(0.0, ch);
    float3 col = lerp(float3(0.0, 0.62, 0.6), float3(0.9, 0.75, 0.5), lado);
    float niebla = saturate(r*2.4);
    float3 c = col*(0.12 + 0.15*q1)*niebla + float3(1.0, 0.45, 0.35)*borde*niebla*(0.35 + 0.5*q2);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3, 0.3) + "\n}"
    return p


def caleido_salino():
    """Feedback liquido: un remolino per_pixel fuerte arrastra dos trazos finos y el comp dobla
    la imagen en 6 pliegues alrededor de un centro que deambula. El bajo hincha el zoom, los
    medios invierten la torsion y el muelle hace temblar el angulo de los pliegues."""
    p = nuevo("Caleido Salino")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = 0.08*sin(fl*0.7);
    q11 = 0.05*cos(fl*0.5);
    q12 = q16*0.05 + fl*0.2;
    zoom = 1.0 + 0.07*q1;
    """
    p.pixel = """
    rot = 0.03*sin(rad*8 - q4*2)*(0.6 + q2);
    dx = 0.004*sin(y*10 + q4);
    dy = 0.004*cos(x*8 - q4*1.3);
    """
    trazo = """
    t = sample*6.2832;
    rr = 0.1 + 0.2*sample + 0.05*sin(t*7 + q5) + value1*0.05;
    x = 0.5 + rr*cos(t*{k} + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*{k} - q4)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.4*q1;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True,
                      por_punto=trazo.format(k="2", r="0.05", g="0.9", b="0.82")))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False,
                      por_punto=trazo.format(k="3", r="1", g="0.5", b="0.38")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.975, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q12;
    float s = 1.0472;
    a = abs(a - s*floor(a/s + 0.5));
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.15, 0.3, 0.3);
    c += float3(0.0, 0.015, 0.02);
""" + final(1.3) + "\n}"
    return p


def isolineas_de_arena():
    """Plasma con dominio torcido que solo se dibuja como curvas de nivel finas (arena y coral)
    sobre turquesa profundo. El picking agrega un rizo fino a las lineas, el bajo las aprieta y
    las aviva, y el muelle hace temblar el dominio tras cada golpe."""
    p = nuevo("Isolineas de Arena")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.025*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 5.0 + 2.5*q1;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.95; g = 0.97; b = 0.9; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d + 0.25*float2(sin(d.y*3.0 + q4), cos(d.x*2.5 - q4*0.8));
    w += 0.02*q16*float2(sin(d.y*20.0), cos(d.x*20.0));
    float v = sin(w.x*3.0 + q4*0.7) + sin(w.y*4.0 - q4) + sin(length(w)*5.0 - q4*1.2);
    v += (0.03 + 0.06*q3)*sin(d.x*60.0 + d.y*35.0 + q5*4.0);
    float l1 = pow(abs(sin(v*q10)), 0.25);
    float lin = 1.0 - l1;
    float l2 = 1.0 - pow(abs(sin(v*q10*0.5 + 0.8)), 0.15);
    float3 c = float3(0.0, 0.18, 0.2)*(0.6 + 0.4*sin(v*1.3));
    c += float3(0.9, 0.75, 0.5)*lin*(0.6 + 0.6*q1);
    c += float3(1.0, 0.45, 0.35)*l2*(0.4 + 0.5*q2);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.4, 0.3) + "\n}"
    return p


def vortice_de_espuma():
    """Chispas finas repartidas al azar que dos vortices opuestos enroscan en espirales
    enlazadas; los centros tiemblan con el muelle y el bajo los aprieta. La luz acumulada se
    colorea por intensidad: petroleo -> turquesa -> blanco espuma, con brillos coral."""
    p = nuevo("Vortice de Espuma")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + (0.2*cos(orb) + 0.02*q16)*q8;   q11 = 0.5 + 0.18*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;                q13 = 0.5 + (-0.18*sin(orb) + 0.02*q16)*q9;
    q14 = 0.004 + 0.006*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 + by/d2);
    dy = q14*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.025*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.6 + 0.4*q3; g = 1; b = 0.95;
    a = 0.35 + 0.45*min(q1 + q7*0.5, 1);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.25*sample;
    x = 0.5 + rr*cos(t*4 + q5)*q19*1.6;
    y = 0.5 + rr*sin(t*4 + q5)*q19;
    r = 1; g = 0.45; b = 0.35; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.982, 0.982) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 s = tex2D(sampler_main, uv).xyz;
    float l = dot(s, float3(0.3, 0.4, 0.3));
    l = saturate(l*1.4);
    float3 c = float3(0.0, 0.06, 0.08) + float3(0.0, 0.85, 0.8)*saturate(l*2.0)
             + float3(0.9, 0.2, 0.15)*saturate(l*2.5 - 1.2)*0.6;
    c += float3(1.0, 0.45, 0.35)*s.r*(1.0 - s.b)*0.8;
    c += GetBlur1(uv)*float3(0.1, 0.3, 0.3);
""" + final(1.4) + "\n}"
    return p


PRESETS = [eco_de_muelle, espiral_de_tremolo, espuma_fractal, moire_de_coral,
           tunel_reverberado, caleido_salino, isolineas_de_arena, vortice_de_espuma]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
