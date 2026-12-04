"""Genera los presets projectK de Tango (tango, milonga, vals criollo, tango nuevo).

Uso: python gen_tango.py   -> regenera todo en presets_projectK/Tango

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, espirografos, recursion). Nada figurativo: ni objetos, ni personas, ni texto.
El genero se nota solo en:
- la paleta: negro profundo, rojo intenso y blanco hueso (nunca blanco puro de pantalla);
- el caracter del movimiento: dramatico, staccato marcato. Los giros van por saltos: cada golpe
  marcado suma un paso al angulo objetivo y el angulo real lo alcanza rapido y se DETIENE en
  seco (q10). Cada cuatro golpes puede cambiar el sentido (q14). Si la musica calla, cada dos
  segundos hay un paso fantasma: la imagen hace pausas, no se congela para siempre;
- el bandoneon: los medios inflan un "fuelle" (q12, -1..1 por su amplitud) que estira la imagen
  en un eje y la comprime en el otro, como el fuelle que abre y cierra.

Sincronia comun (ver ritmo()):
  q1 graves (pulso de zoom/escala/brillo), q2 medios (fuelle, forma), q3 agudos (chispa fina),
  q6 cuenta de golpes (0..239), q7 envolvente del golpe, q13 envolvente staccato (caida muy
  corta: acentos secos), q10 angulo marcato, q11 velocidad del giro (0 cuando esta detenido),
  q12 fuelle, q14 sentido (+1/-1), q15 viaje (avanza solo en los acentos y luego se para).
  q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho (igual que en Salsa).

Las 8 tecnicas (cada una con un aspecto distinto):
  1. Ocho Cortado          - lissajous en ocho, reflejado en cuatro cuadrantes; la estela se
                             arrastra solo mientras dura el giro marcato y luego se queda quieta.
  2. Tunel de Fuelle       - tunel procedural (1/r, angulo) en el comp, damero rojo/hueso que
                             avanza a tirones y se ensancha/aplasta con el fuelle.
  3. Caleidoscopio Quebrado - feedback con remolino, doblado en 6 pliegues espejo que giran por
                             saltos secos.
  4. Moire de Pausas       - interferencia de anillos finos de dos fuentes que saltan de lugar en
                             cada acento.
  5. Recursion Carmesi     - cuadrados de borde hueso anidados al infinito por zoom hacia dentro
                             mas giro escalonado (espiral de escalones).
  6. Espirografo Tajante   - hipotrocoide que se dibuja en stop-motion: la fase solo avanza en los
                             golpes; numero de lazos cambia cada 8 golpes.
  7. Vetas de Bandoneon    - campo de flujo con cizalla horizontal y estiramiento sx/sy del fuelle;
                             el realce contra el blur deja vetas largas que se abren y cierran.
  8. Abrazo Recursivo      - fractal IFS de dos copias espejo en el warp; el angulo de las copias
                             es el angulo marcato, asi el fractal cambia de forma a saltos.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Tango")
GENERO = "Tango"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.88, kt=0.72, refr=0.24, umbral=1.22, paso=0.55, sigue=0.30):
    """Bloque per_frame comun del tango.

    Envolventes con caida normalizada por fps (dt = 60/fps). El marcato: en cada golpe (o paso
    fantasma tras 2 s sin golpes) el objetivo 'obj' salta 'paso' radianes en el sentido actual;
    'ang' lo persigue con rapidez 'sigue' y se detiene. Variables: dt, golpe, tg, cuenta.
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
    fantasma = above(time, tg + 2.0);
    golpe = bor(golpe, fantasma);
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    cambio = golpe*equal(cuenta % 4, 0)*above(rand(100), 45);
    sentido = if(equal(sentido, 0), 1, sentido);
    sentido = if(cambio, -sentido, sentido);
    obj = obj + golpe*{paso}*sentido*(1 + 0.5*vb);
    da = obj - ang;
    ang = ang + da*min({sigue}*dt, 1);
    ang = if(below(abs(obj - ang), 0.004), obj, ang);
    w = int(obj/62.832)*62.832;
    obj = obj - w; ang = ang - w;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    st = if(golpe, 1, st*pow(0.62, dt));
    via = via + golpe*(0.6 + 0.6*vb);
    vv = vv + (via - vv)*min(0.35*dt, 1);
    w2 = int(via/40)*40;
    via = via - w2; vv = vv - w2;
    fp = fp + (0.012 + 0.06*vm)*dt;
    fp = fp - int(fp/62.832)*62.832;
    amp = amp + (min(0.25 + 0.55*vm + 0.3*max(mid_att - 0.9, 0), 0.8) - amp)*min(0.05*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = ang; q11 = min(abs(obj - ang)*2, 1);
    q12 = sin(fp)*amp;
    q13 = st; q14 = sentido; q15 = vv;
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


# Rampa de tango por intensidad l (0..1): negro -> rojo intenso -> blanco hueso.
RAMPA = "float3(saturate(l*2.0), saturate(l*2.0 - 1.0)*0.88, saturate(l*2.0 - 1.0)*0.76)"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def ocho_cortado():
    """Dos curvas en ocho (lissajous 1:2) reflejadas en cuatro cuadrantes. El feedback solo
    arrastra (gira y se abre) mientras el giro marcato esta en curso; al detenerse, la estela
    se queda quieta y se apaga hacia rojo oscuro."""
    p = nuevo("Ocho Cortado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.006 + 0.05*q1 + 0.03*q11;
    rot = 0.09*q11*q14;
    q4 = q10*0.5;
    """
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.3*q1 + 0.1*q13;
    px = sin(t + q4)*{ex}*(1 + 0.35*q12);
    py = sin(t*2 + q4*{k})*{ey}*(1 - 0.3*q12) + value1*0.04;
    an = q10*{k};
    x = 0.5 + (px*cos(an) - py*sin(an))*s*q19*q18;
    y = 0.5 + (px*sin(an) + py*cos(an))*s*q19;
    r = {r}; g = {g} + 0.2*q3; b = {b} + 0.15*q3;
    a = 0.55 + 0.45*q13;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=curva.format(ex="0.42", ey="0.26", k="1", r="1", g="0.05", b="0.04")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(ex="0.30", ey="0.34", k="-1.5", r="0.95", g="0.86", b="0.72")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.86, 0.82) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 m = float2(1.0 - uv.x, uv.y);
    float2 n = float2(uv.x, 1.0 - uv.y);
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, m).xyz);
    c = max(c, tex2D(sampler_main, n).xyz*0.8);
    c += GetBlur1(uv)*float3(0.35, 0.03, 0.03);
""" + final(1.3) + "\n}"
    return p


def tunel_de_fuelle():
    """Tunel infinito procedural: damero de anillos y rayos en rojo con aristas hueso. El viaje
    avanza a tirones (q15), el giro es el marcato y el fuelle estira la boca del tunel."""
    p = nuevo("Tunel de Fuelle")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.04*q1 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19*(1 + 0.4*q12);
    y = 0.5 + rr*sin(t)*q19*(1 - 0.3*q12);
    r = 0.95; g = 0.85; b = 0.7; a = 0.3 + 0.6*q3;
    """))
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5;
    d.x *= asp;
    d.x *= 1.0 - 0.35*q12;
    d.y *= 1.0 + 0.35*q12;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x) + q10;
    float z = 0.22/r + q15*0.5;
    float s = sin(z*12.566)*sin(a*7.0 + z*2.2);
    float rojo = smoothstep(0.0, 0.08, s);
    float arista = pow(saturate(1.0 - abs(s)*6.0), 3.0);
    float lejos = saturate(r*3.0 - 0.06);
    float3 c = float3(0.75, 0.02, 0.03)*rojo*(0.55 + 0.6*q1);
    c += float3(0.95, 0.85, 0.7)*arista*(0.35 + 0.5*q13 + 0.4*q3);
    c *= lejos;
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.3) + "\n}"
    return p


def caleidoscopio_quebrado():
    """Feedback liquido torcido por un remolino per_pixel, doblado en 6 pliegues espejo; el
    caleidoscopio entero gira por saltos secos (angulo marcato) y se detiene."""
    p = nuevo("Caleidoscopio Quebrado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    fl = fl + (0.01 + 0.03*q2)*dt;
    fl = fl - int(fl/62.832)*62.832;
    q4 = fl;
    zoom = 1.02 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.05*sin(rad*8 - q4*2)*(0.5 + q2) + 0.04*q11*q14;
    zoom = zoom + 0.03*sin(rad*12 - q4*3)*(0.3 + q1);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*sin(t*3 + q4) + value1*0.06*(0.5 + q1);
    x = 0.5 + 0.1 + rr*cos(t*2 + q4)*q19*1.2;
    y = 0.5 + 0.04 + rr*sin(t + q4)*q19;
    k = sin(t*3 + q4);
    r = 1; g = 0.08 + 0.75*above(k, 0.6); b = 0.06 + 0.62*above(k, 0.6);
    a = 0.75;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.965, 0.9, 0.9) - 0.006);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5;
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q10*0.5;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.35, 0.05, 0.05);
""" + final(1.4) + "\n}"
    return p


def moire_de_pausas():
    """Moire: anillos muy finos de dos fuentes interfieren. Las fuentes saltan a un lugar nuevo
    en cada acento y se quedan ahi; el fuelle cambia la separacion de los anillos."""
    p = nuevo("Moire de Pausas")
    p.base.update(decay=0.7, wave_alpha=0.0)
    p.frame = ritmo() + """
    nx1 = if(golpe, 0.25*(rand(100)*0.02 - 1), nx1);
    ny1 = if(golpe, 0.18*(rand(100)*0.02 - 1), ny1);
    nx2 = if(golpe, -nx1*0.8 + 0.1*(rand(100)*0.02 - 1), nx2);
    ny2 = if(golpe, -ny1*0.8, ny2);
    k = min(0.4*dt, 1);
    px1 = px1 + (nx1 - px1)*k; py1 = py1 + (ny1 - py1)*k;
    px2 = px2 + (nx2 - px2)*k; py2 = py2 + (ny2 - py2)*k;
    q4 = px1; q5 = py1; q16 = px2; q17 = py2;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5;
    d.x *= asp;
    float r1 = length(d - float2(q4, q5));
    float r2 = length(d - float2(q16, q17));
    float f = 70.0*(1.0 + 0.25*q12);
    float v = sin(r1*f - q15*2.0)*sin(r2*f + q15*2.0 + q10);
    float rojo = smoothstep(-0.35, 0.45, v);
    float hueso = pow(saturate(v), 6.0);
    float vela = 0.55 + 0.45*sin(r1*6.0 - r2*5.0 + q10);
    float3 c = float3(0.95, 0.04, 0.05)*rojo*vela*(0.85 + 0.6*q1) + float3(0.03, 0.0, 0.004);
    c += float3(0.9, 0.8, 0.65)*hueso*(0.25 + 0.6*q13 + 0.4*q3);
    c += tex2D(sampler_main, uv).xyz*0.4;
""" + final(1.3) + "\n}"
    return p


def recursion_carmesi():
    """Cuadrados de borde hueso y relleno rojo translucido; el feedback hace zoom hacia dentro y
    gira solo durante el paso marcato, asi la recursion forma una espiral de escalones."""
    p = nuevo("Recursion Carmesi")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 0.972 - 0.025*q1;
    rot = 0.12*q11*q14 + 0.004*q14;
    """
    p.figuras.append(Figura(lados=4, rad=0.4, aditiva=False, borde_grueso=True, por_cuadro="""
    rad = 0.85 + 0.1*q1 + 0.05*q12;
    ang = q10*0.25 + 0.7854;
    x = 0.5; y = 0.5;
    r = 0.75 + 0.25*q13; g = 0.0; b = 0.02; a = 0.12 + 0.15*q13;
    r2 = 0.3; g2 = 0.0; b2 = 0.01; a2 = 0.0;
    border_r = 0.95; border_g = 0.86; border_b = 0.72; border_a = 0.5 + 0.5*q13;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832*5;
    rr = 0.36 + value1*0.04;
    x = 0.5 + rr*cos(t + q10)*q19*q18;
    y = 0.5 + rr*sin(t + q10)*q19;
    r = 1; g = 0.9; b = 0.75; a = min(q3*1.2, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.995, 0.93, 0.92) - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*float3(0.45, 0.03, 0.03) + float3(0.03, 0.0, 0.0);
""" + final(1.8) + "\n}"
    return p


def espirografo_tajante():
    """Hipotrocoide dibujado en stop-motion: su fase solo avanza en los acentos (q15) y gira con
    el marcato; el numero de lazos cambia cada 8 golpes. Estela corta que se vuelve roja."""
    p = nuevo("Espirografo Tajante")
    p.base.update(decay=0.9, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + """
    k = int(cuenta/8) % 4;
    objk = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (objk - nk)*min(0.25*dt, 1);
    nk = if(equal(nk, 0), 3, nk);
    q4 = nk;
    zoom = 1.0 + 0.03*q1;
    rot = 0.03*q11*q14;
    """
    hipo = """
    t = sample*6.2832*{v};
    kk = q4 + {dk};
    dd = 0.9 + 0.3*q12 + 0.2*q3;
    fa = q15*{s};
    px = cos(t) + dd*cos(t*kk + fa);
    py = sin(t) - dd*sin(t*kk + fa);
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    an = q10*{s};
    x = 0.5 + (px*cos(an) - py*sin(an))*sc*q19*1.5*q18;
    y = 0.5 + (px*sin(an) + py*cos(an))*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.5*q13;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="2", dk="0.0", s="1", r="1", g="0.04", b="0.05")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="2", dk="0.5", s="-0.7", r="0.92", g="0.82", b="0.68")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.8, 0.78) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.03, 0.03) + GetBlur3(uv)*0.06;
""" + final(1.2) + "\n}"
    return p


def vetas_de_bandoneon():
    """Campo de flujo de cizalla horizontal con estiramiento del fuelle (sx/sy): el realce contra
    el blur talla vetas largas que se abren y se cierran; el sentido de la cizalla se invierte
    con el marcato. Rampa negro -> rojo -> hueso por intensidad."""
    p = nuevo("Vetas de Bandoneon")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    fl = fl + (0.006 + 0.02*q2)*dt;
    fl = fl - int(fl/62.832)*62.832;
    q4 = fl;
    q5 = 1 + 2.5*q11 + 1.5*q1;
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    dx = (0.006*sin(y*10 + q4*1.5) + 0.003*sin(y*23 - q4*2))*q14*q5;
    dy = 0.0025*sin(x*7 - q4)*(0.4 + q2);
    sx = 1 - 0.02*q12;
    sy = 1 + 0.02*q12;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = 0.5 + (sample - 0.5)*0.9 + value1*0.03;
    r = 1; g = 0.15 + 0.5*q3; b = 0.1 + 0.45*q3;
    a = 0.4 + 0.6*min(q1 + q13*0.5, 1);
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    x = sample;
    y = 0.5 + value1*0.12*(1 + q12) + 0.08*sin(sample*12 + q4*3);
    r = 0.9; g = 0.8; b = 0.66; a = 0.25 + 0.5*q13;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur2(uv))*0.05;
    c = saturate(c);
    ret = c*0.97 - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.5, 0.3, 0.2))*2.2);
    c = """ + RAMPA + """ + GetBlur1(uv)*float3(0.25, 0.02, 0.02);
""" + final(1.4) + "\n}"
    return p


def abrazo_recursivo():
    """Fractal IFS de dos copias espejo en el warp: cada cuadro la pantalla se vuelve dos copias
    suyas reducidas y giradas +/- el angulo marcato. El fractal cambia de forma a saltos y se
    queda quieto en las pausas; el bajo abre la escala."""
    p = nuevo("Abrazo Recursivo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = 0.6 + q10*0.35;
    q5 = 1.38 - 0.12*q1 + 0.08*q12;
    q16 = 0.26 + 0.03*q12;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.11 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*3)*cos(t)*q19*1.8;
    y = 0.5 + rr*cos(t*3)*sin(t)*q19;
    r = 0.95; g = 0.85 + 0.1*q3; b = 0.7; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q16, 0.0))*q5;
    float2 d2 = (p + float2(q16, 0.0))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(-d2.x*ca + d2.y*sa, d2.x*sa + d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.55, 0.5);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.92, 0.85));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*1.3 + GetBlur2(uv)*float3(0.9, 0.06, 0.06);
    c = float3(c.r, c.g*0.75, c.b*0.65) + float3(0.05, 0.0, 0.004);
""" + final(2.2) + "\n}"
    return p


PRESETS = [ocho_cortado, tunel_de_fuelle, caleidoscopio_quebrado, moire_de_pausas,
           recursion_carmesi, espirografo_tajante, vetas_de_bandoneon, abrazo_recursivo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
