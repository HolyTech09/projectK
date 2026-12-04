"""Genera los presets projectK de Trance (uplifting, progressive, psytrance melodico).

Uso: python gen_trance.py   -> regenera todo en presets_projectK/Trance

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, plasma, moire, recursion, espirografos). Nada figurativo: ni objetos, ni paisajes,
ni cielos, ni texto. El genero se nota solo en:
- la paleta: azul cielo, violeta, rosa y blanco (el blanco solo en nucleos finos, nunca la
  pantalla completa);
- el caracter del movimiento: euforico, tuneles y rayos que se abren y ascienden, giros amplios;
- la respuesta al ritmo: crescendos largos (q10 sube despacio mientras la energia se sostiene y
  baja despacio al quitarse) y tension que se acumula entre golpes (q11 crece desde cada bombo
  hasta el siguiente y se libera en el golpe).

Las 8 tecnicas:
  1. Tunel Ascendente      - tunel procedural (1/r, angulo) en el comp con bandas y rayos en
                             espiral; el viaje acelera con el crescendo y el punto de fuga sube.
  2. Rayos de Euforia      - estallido radial: puntos del espectro en un anillo chico y un zoom
                             de feedback fuerte que los estira en rayos hasta el borde.
  3. Supersierra Espejo    - cuatro dientes de sierra desafinados (como una supersierra) cuyo
                             batido forma un moire de zigzags; el comp lo dobla en 4 espejos.
  4. Plasma Crescendo      - plasma suave de senos en el comp, la frecuencia y el contraste crecen
                             con el crescendo; el bombo late el brillo.
  5. Corriente Ascendente  - flujo de humo de luz: semillas abajo, el feedback las arrastra hacia
                             arriba con remolinos (dx/dy per_pixel) y forma volutas.
  6. Rejilla de Interferencia - dos rejillas de lineas que giran en sentidos opuestos (moire
                             lineal) con chispas finas en los agudos.
  7. Corona Recursiva      - anillo de 12 poligonos (num_inst) con zoom de feedback hacia adentro
                             y giro: recursion en espiral hacia el centro.
  8. Espirografo Euforico  - epitrocoide grande cuya razon cambia con el crescendo, estela larga y
                             simetria de 3 pliegues en el comp.

Sincronia comun (ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por
fps), q6 contador de golpes, q7 envolvente del ultimo golpe, q10 crescendo (0..1, lento),
q11 tension entre golpes (0..1), q12 tono que deriva, q5 fase que avanza con la energia.
Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R usa R*q19 en ambos ejes;
q18 estira en x para llenar el formato ancho; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Trance")
GENERO = "Trance"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.88, kt=0.78, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (trance 128-140 BPM: caidas algo largas, crescendos lentos)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    dg = if(golpe, max(min(time - tgp, 1.0), 0.25), dg);
    tgp = if(golpe, time, tgp);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    ener = (bass_att + mid_att + treb_att)/3;
    lent = lent + (ener - lent)*min(0.006*dt, 1);
    cres = min(max(cres + if(above(ener, 0.95), 0.0016, -0.0024)*dt, 0), 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = cres;
    q11 = min(max((time - tg)/max(dg, 0.25), 0), 1);
    q12 = time*0.02 + cres*0.3;
    q12 = q12 - int(q12);
    fase = fase + (0.01 + 0.03*q1 + 0.015*q2 + 0.01*cres)*dt;
    fase = fase - int(fase/62.832)*62.832;
    q5 = fase;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# paleta trance (HLSL): celeste, violeta, rosa
PAL_HLSL = """    float3 celeste = float3(0.3, 0.72, 1.0);
    float3 violeta = float3(0.55, 0.22, 1.0);
    float3 rosa = float3(1.0, 0.35, 0.78);"""


def pal_ola(t):
    """Color de ola en la gama celeste -> violeta -> rosa segun t (0..1 envuelto)."""
    return f"""
    pt = {t}; pt = pt - int(pt);
    w1 = max(0, 1 - abs(pt*3 - 0.5)*1.2); w2 = max(0, 1 - abs(pt*3 - 1.5)*1.2);
    w3 = max(0, 1 - abs(pt*3 - 2.5)*1.2) + max(0, 1 - abs(pt*3 + 0.5)*1.2);
    r = 0.3*w1 + 0.55*w2 + 1.0*w3;
    g = 0.72*w1 + 0.22*w2 + 0.35*w3;
    b = 1.0*w1 + 1.0*w2 + 0.78*w3;
    """


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def tunel_ascendente():
    """Tunel infinito procedural; el punto de fuga sube y baja despacio, las bandas viajan mas
    rapido con el bombo y el crescendo, los rayos en espiral ganan brillo con la tension."""
    p = nuevo("Tunel Ascendente")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.4 + 1.8*q1 + 1.2*q10)/max(fps, 15);
    {acota("via", 40)}
    q4 = via;
    tw = tw + (0.15 + 0.6*q2)/max(fps, 15);
    {acota("tw", DOSPI*10)}
    q13 = tw;
    q14 = -0.1 - 0.06*sin(time*0.13);
    q15 = 0.08*sin(time*0.21);
    """
    p.comp = """shader_body
{
""" + PAL_HLSL + """
    float2 d = (uv - 0.5)/aspect.yx - float2(q15, q14);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q4;
    float aa = a + q13 + z*0.4;
    float bandas = pow(abs(sin(z*6.2832)), 14.0);
    float rayos = pow(abs(sin(aa*3.0)), 24.0)*(0.35 + 0.65*q11 + 0.5*q10);
    float lum = (bandas*0.9 + rayos*0.8)*saturate(r*3.0 - 0.06);
    float t = frac(z*0.08 + q12);
    float3 pal = lerp(lerp(celeste, violeta, saturate(sin(t*6.2832)*0.5 + 0.5)), rosa,
                      saturate(sin(t*12.566 + 1.0)));
    float3 c = pal*lum*(0.7 + 0.8*q1);
    c += float3(0.9, 0.9, 1.0)*bandas*rayos*0.6;
    c += tex2D(sampler_main, uv).xyz*0.3;
    c += violeta*0.12*saturate(0.12/r - 0.25)*(0.4 + q10);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def rayos_euforia():
    """Estallido radial: puntos del espectro en un anillo chico; el zoom de feedback fuerte los
    estira en rayos que llegan al borde. El bombo acelera el estallido, los medios giran."""
    p = nuevo("Rayos de Euforia")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt*sign(sin(time*0.07) + 0.3);
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.06 + 0.07*q1 + 0.02*q10 - 0.02*rad;
    rot = 0.006*sin(time*0.2) + 0.01*q2;
    """
    p.olas.append(Ola(samples=72, espectro=True, puntos=True, grueso=True, aditiva=True,
                      smoothing=0.0, por_punto="""
    k = sample*72;
    an = k*0.6981 + int(k/9)*0.35 + q4;
    rr = 0.05 + 0.03*sin(k*1.3 + q5) + 0.02*q1;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    """ + pal_ola("sample*3 + q12") + """
    a = 0.25 + 0.5*min(value1, 1) + 0.3*q3;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.035 + 0.02*q1 + 0.01*value1;
    x = 0.5 + rr*cos(t - q4*2)*q19;
    y = 0.5 + rr*sin(t - q4*2)*q19;
    r = 0.6; g = 0.5; b = 1; a = 0.1 + 0.3*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.965, 0.985) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*float3(0.35, 0.3, 0.5)*(0.6 + q1);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def supersierra():
    """Cuatro dientes de sierra a lo ancho, cada uno un poco desafinado: su batido forma un moire
    de zigzags que se desliza. El feedback los empuja hacia afuera y el comp dobla en 4 espejos."""
    p = nuevo("Supersierra Espejo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    de = de + (0.004 + 0.02*q2 + 0.01*q10)*dt;
    {acota("de", DOSPI*10)}
    q4 = de;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.02 + 0.05*q1;
    rot = 0.02*sin(q5*0.3)*(0.5 + q2);
    dy = 0.004*sin(x*8 + q5);
    """
    desafina = (0.0, 0.11, -0.13, 0.23)
    for i, d in enumerate(desafina):
        p.olas.append(Ola(samples=400, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    n = 9 + {d} + 2*q10;
    s = sample*n + q4*{1 + i*0.4:.2f};
    sw = s - int(s);
    amp = (0.06 + 0.06*q1 + 0.02*value1)*q19;
    x = 0.5 + (sample - 0.5)*1.05;
    y = 0.5 + {(i - 1.5)*0.035:.3f}*q19 + (sw - 0.5)*amp*2 + 0.05*sin(sample*6.28 + q5)*q19;
    """ + pal_ola(f"{i*0.25} + q12 + sample*0.5") + """
    a = 0.35 + 0.4*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.9, 0.95) - 0.014;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz;
    float3 c2 = tex2D(sampler_main, float2(m.x*0.8 + 0.1, 1.0 - m.y)).xyz;
    c = max(c, c2*float3(0.7, 0.5, 0.9));
    c += GetBlur1(m)*float3(0.3, 0.25, 0.45);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma_crescendo():
    """Plasma suave de senos superpuestos; el crescendo aumenta la frecuencia y el contraste
    (pasa de nubes de color a vetas finas). El bombo late el brillo; los medios lo tuercen."""
    p = nuevo("Plasma Crescendo")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pf = pf + (0.15 + 0.6*q1 + 0.3*q2)/max(fps, 15);
    {acota("pf", DOSPI*10)}
    q4 = pf;
    q13 = 2.0 + 2.5*q10;
    q14 = 0.4*sin(time*0.11) + 0.5*q2;
    """
    p.comp = """shader_body
{
""" + PAL_HLSL + """
    float2 p = (uv - 0.5)/aspect.yx;
    float cr = cos(q14);
    float sr = sin(q14);
    p = float2(p.x*cr - p.y*sr, p.x*sr + p.y*cr)*q13;
    float v = sin(p.x*2.1 + q4) + sin(p.y*2.7 - q4*0.8)
            + sin((p.x + p.y)*1.6 + q4*0.6) + sin(length(p + float2(sin(q4*0.3), cos(q4*0.2)))*3.0 - q4*1.3);
    float k = 0.5 + 0.5*sin(v*1.4);
    float vena = pow(abs(sin(v*2.5)), 6.0 + 10.0*q10);
    float3 col = lerp(lerp(violeta, celeste, k), rosa, saturate(sin(v*0.9 + q12*6.2832)));
    float3 c = col*(0.18 + 0.25*k) + col*vena*(0.3 + 0.4*q10);
    c += float3(0.9, 0.85, 1.0)*pow(vena, 4.0)*0.3*q3;
""" + final(1.5, 0.35) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def corriente_ascendente():
    """Humo de luz: semillas en la franja baja; el feedback las arrastra hacia arriba con
    remolinos cruzados que forman volutas. El bombo acelera el ascenso y abre los remolinos."""
    p = nuevo("Corriente Ascendente")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.025*q2 + 0.01*q10)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q13 = 1 + 1.5*min(q1, 1) + 0.5*q10;
    """
    p.pixel = """
    dx = (0.004*sin(y*9 + q4*1.4) + 0.003*sin(rad*12 - q4*2))*q13;
    dy = 0.006*q13 + 0.003*cos(x*7 - q4);
    rot = 0.01*sin(x*5 + q4)*(0.4 + q2);
    """
    for i in range(2):
        p.olas.append(Ola(samples=300, puntos=True, grueso=True, aditiva=True, smoothing=0.0,
                          por_punto=f"""
    n = sample*300;
    u = n*0.61803 - int(n*0.61803);
    x = 0.04 + 0.92*sample + 0.02*sin(n*1.7 + q5);
    y = 0.5 + q19*(-0.44 + {i*0.05} + 0.05*u + 0.03*value1*(1 + q1) + 0.02*sin(sample*12 + q4*{3 + i}));
    """ + pal_ola(f"sample*{1.5 + i} + q12 + {i*0.33}") + """
    a = 0.2 + 0.4*q1 + 0.3*q3*u;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.985) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur2(uv)*float3(0.4, 0.35, 0.6);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def rejilla():
    """Moire lineal: dos rejillas de lineas finas que giran en sentidos opuestos; donde se cruzan
    aparecen rombos grandes que se deslizan. El bombo cierra la separacion, los agudos chispean."""
    p = nuevo("Rejilla de Interferencia")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    g1 = g1 + (0.03 + 0.15*q2)/max(fps, 15);
    {acota("g1", DOSPI*10)}
    q4 = g1;
    q13 = 42 + 10*q1 - 6*q10;
    dsl = dsl + (0.5 + 2*q1)/max(fps, 15);
    {acota("dsl", DOSPI*10)}
    q14 = dsl;
    """
    p.comp = """shader_body
{
""" + PAL_HLSL + """
    float2 p = (uv - 0.5)/aspect.yx;
    float a1 = q4*0.4 + 0.3;
    float a2 = -q4*0.33 - 0.2;
    float l1 = dot(p, float2(cos(a1), sin(a1)));
    float l2 = dot(p, float2(cos(a2), sin(a2)));
    float r1 = pow(abs(sin(l1*q13 + q14)), 8.0);
    float r2 = pow(abs(sin(l2*q13*1.04 - q14*0.7)), 8.0);
    float mo = r1*r2;
    float env = saturate(1.2 - length(p)*0.9);
    float t = frac(l1*0.6 + l2*0.4 + q12);
    float3 col = lerp(lerp(celeste, violeta, saturate(sin(t*6.2832)*0.5 + 0.5)), rosa, saturate(sin(t*12.566)));
    float3 c = celeste*r1*0.22 + violeta*r2*0.25 + col*mo*(1.0 + 1.2*q1);
    float2 n = uv*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    float ch = step(0.985, tex2D(sampler_noise_lq, n).x)*mo;
    c += float3(0.9, 0.9, 1.0)*ch*q3*1.5;
    c *= env;
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def corona_recursiva():
    """Doce poligonos de contorno en un anillo (num_inst); el feedback hace zoom hacia adentro y
    gira, asi que cada anillo se repite cada vez mas chico: espiral recursiva al centro."""
    p = nuevo("Corona Recursiva")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gc = gc + (0.004 + 0.02*q2)*dt;
    {acota("gc", DOSPI*10)}
    q4 = gc;
    zoom = 0.94 - 0.03*q1;
    rot = 0.03 + 0.03*q2 + 0.01*q10;
    """
    p.figuras.append(Figura(lados=5, instancias=12, rad=0.05, a=0.0, a2=0.0, borde_a=1.0,
                            borde_grueso=True, aditiva=True, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    rr = 0.42 + 0.04*q1 + 0.03*sin(q5*2 + instance);
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.07 + 0.03*q1 + 0.01*q10;
    sides = 3 + (q6 + instance) % 4;
    ang = -an*2 + q5;
    pt = instance/num_inst*2 + q12; pt = pt - int(pt);
    border_r = 0.3 + 0.7*above(pt, 0.66);
    border_g = 0.72 - 0.5*above(pt, 0.33);
    border_b = 1.0 - 0.2*above(pt, 0.66);
    border_a = 0.6 + 0.4*q7;
    """))
    p.figuras.append(Figura(lados=40, rad=0.3, a=0.0, a2=0.0, borde_a=0.5, borde_grueso=False,
                            aditiva=True, por_cuadro="""
    rad = 0.42 + 0.03*q1;
    border_r = 0.85; border_g = 0.8; border_b = 1; border_a = 0.15 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.985) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*float3(0.5, 0.4, 0.7)*(0.8 + q1);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def espirografo_euforico():
    """Epitrocoide grande de razon no entera: la razon se desliza con el crescendo y la curva se
    redibuja en otra forma; estela larga torcida por el feedback y simetria de 3 pliegues."""
    p = nuevo("Espirografo Euforico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    q13 = 2.35 + 1.4*q10 + 0.3*sin(time*0.05);
    q14 = 0.9 + 0.3*sin(time*0.09);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.008 + 0.03*q1;
    rot = 0.02*sin(rad*6 - time*0.8)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto="""
    t = sample*6.2832*9 + q5*0.4;
    k = q13;
    d = q14;
    px = (k + 1)*cos(t) - d*cos((k + 1)*t);
    py = (k + 1)*sin(t) - d*sin((k + 1)*t);
    s = (0.11 + 0.025*q1)/(k + 1 + d)*(1 + 0.1*value1)*3.2;
    x = 0.5 + px*s*q19;
    y = 0.5 + py*s*q19;
    """ + pal_ola("sample*2 + q12") + """
    a = 0.25 + 0.35*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.92, 0.96) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5*0.05;
    float seg = 2.0944;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, u).xyz*0.8);
    c += GetBlur1(uv)*float3(0.3, 0.25, 0.45)*(0.6 + q1);
""" + final(1.35) + "\n}"
    return p


PRESETS = [tunel_ascendente, rayos_euforia, supersierra, plasma_crescendo,
           corriente_ascendente, rejilla, corona_recursiva, espirografo_euforico]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    prefijo = f"projectK - {GENERO} - "
    for f in os.listdir(CARPETA):
        if f.startswith(prefijo) and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for hacer in PRESETS:
        print(hacer().guardar(CARPETA))


if __name__ == "__main__":
    main()
