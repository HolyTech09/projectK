"""Genera los presets projectK de Bolero (bolero, trova romantica, balada de trio, filin).

Uso: python gen_bolero.py   -> regenera todo en presets_projectK/Bolero

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
instrumentos, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: burdeos profundo, ambar de vela y sepia rosado (nunca blanco puro);
- el movimiento: lento y nostalgico; curvas que se acercan, se abrazan y se disuelven dejando
  estelas largas que viran hacia el burdeos al apagarse;
- el ritmo: cada golpe de bajo es una respiracion suave (escala y brillo) con caida muy larga;
  los medios (guitarra requinto, voz) mueven el giro y la forma; los agudos (maracas, guiro)
  dejan solo un brillo fino.

Las 8 tecnicas:
  1. Abrazo de Estelas      - dos lazos que orbitan uno alrededor del otro, se acercan hasta
                              cruzarse y se separan; feedback con zoom y giro lento.
  2. Vetas de Ambar         - campo de flujo per_pixel que arrastra tres curvas finas; la luz
                              se junta en vetas entrelazadas (rampa burdeos -> ambar -> rosa).
  3. Espiral Nostalgica     - espiral logaritmica procedural en el comp sobre estelas que el
                              feedback se traga girando hacia el centro.
  4. Caleido de Vela        - feedback liquido (remolino per_pixel) doblado en 7 pliegues espejo
                              con centro que deambula.
  5. Moire Sepia            - interferencia de dos fuentes de anillos que orbitan despacio.
  6. Lazos Lentos           - espirografo (hipotrocoide de razon no entera) que cambia de forma
                              sin cerrarse, con estelas largas.
  7. Eco Interminable       - poligonos de contorno fino repetidos al infinito por zoom + giro
                              del feedback (tunel recursivo), con deriva de tono hacia el burdeos.
  8. Pliegues de Terciopelo - curvas de nivel de un plasma deformado dibujadas en el warp; el
                              feedback las arrastra y cada linea deja su estela.

Sincronia (ver ritmo()): q1 graves (respiracion, caida larga), q2 medios, q3 agudos, q6 cuenta
de golpes, q7 envolvente del ultimo golpe, q8/q9 aspecto de figuras, q19 aspecto de olas,
q18 factor de ancho. Caidas normalizadas por fps (pow(k, dt) con dt = 60/fps).

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas
un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bolero")
GENERO = "Bolero"
DOSPI = 6.2832


def ritmo(kb=0.91, km=0.94, kt=0.84, refr=0.25, umbral=1.2):
    """Bloque per_frame comun (bolero: ataques suaves pero claros, caidas muy largas).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho, q20 respiracion corta (solo para el brillo de los
    presets cuyo feedback es muy largo). Variables: dt, golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.0, 1.1));
    vm = max(vm*pow({km}, dt), min(em*2.0, 1.1));
    vt = max(vt*pow({kt}, dt), min(et*2.0, 1.1));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    vr = max(vr*pow(0.8, dt), min(eb*2.0, 1.1));
    q1 = vb; q2 = vm; q3 = vt; q20 = vr;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.3, rapido=False):
    """Cierre del comp: respiracion de brillo con los graves y mapeo suave que no quema.
    rapido=True agrega la respiracion corta (q20) para presets de feedback muy largo."""
    base = 1.0 - pulso*0.5
    extra = "    c *= 0.7 + 0.6*min(q20, 1.0);" + chr(10) if rapido else ""
    return extra + f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.4*q7, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def abrazo_de_estelas():
    """Dos lazos (ambar y burdeos rosado) que orbitan uno alrededor del otro; la distancia entre
    ellos respira lento, se cruzan y se separan. El feedback abre las estelas hacia afuera."""
    p = nuevo("Abrazo de Estelas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI*10)}
    fo = fo + (0.003 + 0.008*q3)*dt;
    {acota("fo", DOSPI*10)}
    q4 = orb; q5 = fo;
    q10 = 0.03 + 0.11*(0.5 + 0.5*sin(time*0.09));
    zoom = 1.006 + 0.035*q1;
    rot = 0.004*sin(time*0.07) + 0.01*q2;
    """
    p.pixel = """
    rot = rot + 0.006*sin(rad*5 - time*0.4);
    dy = dy - 0.0015*(1 + q1);
    """
    lazo = """
    t = sample*6.2832;
    an = q4 + {ph};
    ccx = q10*cos(an)*1.6;
    ccy = q10*sin(an);
    rr = (0.13 + 0.03*sin(t*{k} + q5*{s}) + 0.05*q1 + value1*0.02);
    x = 0.5 + (ccx + rr*cos(t)*1.25*q18)*q19*1.4;
    y = 0.5 + (ccy + rr*sin(t))*q19*1.4;
    r = {r}; g = {g} + 0.15*q3; b = {b};
    a = 0.55 + 0.3*min(q1, 1);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=lazo.format(ph="0", k="3", s="1", r="1", g="0.62", b="0.22")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=lazo.format(ph="3.1416", k="2", s="-1", r="0.9", g="0.3", b="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.955, 0.95) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.45, 0.2, 0.18) + GetBlur2(uv)*float3(0.2, 0.05, 0.06);
    c += float3(0.03, 0.005, 0.01);
""" + final(1.3) + "\n}"
    return p


def vetas_de_ambar():
    """Campo de flujo lento con zonas que convergen: tres curvas finas que vagan se arrastran y
    la luz se concentra en vetas entrelazadas que se disuelven."""
    p = nuevo("Vetas de Ambar")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.015*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.006 + 0.008*q1 + 0.003*q2;
    zoom = 1.0 + 0.012*q1;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*3.5 - q4*0.6 + 0.8*sin(x*2.2 + q4*0.5);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*8 + q4*1.3));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*7 - q4));
    """
    for i in range(3):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3, por_punto=f"""
    t = sample*6.2832;
    x = 0.5 + (0.45*sin(t*{1 + i} + q4*{0.7 + 0.3*i:.1f} + {2.1*i:.1f}) + 0.02*value1)*q19*q18*1.5;
    y = 0.5 + (0.42*sin(t*{2 + i} - q4*{0.5 + 0.2*i:.1f} + {1.3*i:.1f}) + 0.02*value2)*q19*1.5;
    r = 1; g = {0.55 + 0.1*i:.2f} + 0.2*q3; b = {0.25 + 0.1*i:.2f};
    a = 0.1 + 0.25*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.955, 0.95) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.5, 0.35, 0.15))*1.5);
    float3 col = lerp(float3(0.5, 0.04, 0.12), float3(1.0, 0.6, 0.22), saturate(l*1.8));
    col = lerp(col, float3(1.0, 0.82, 0.75), saturate(l*2.0 - 1.2));
    c = col*l*1.6 + GetBlur1(uv)*float3(0.7, 0.2, 0.15) + GetBlur2(uv)*float3(0.3, 0.05, 0.06);
""" + final(1.5, 0.4, rapido=True) + "\n}"
    return p


def espiral_nostalgica():
    """Espiral logaritmica de bandas suaves (burdeos y ambar) dibujada en el comp; encima, trazos
    que el feedback se traga girando hacia el centro. El bajo empuja las bandas hacia afuera."""
    p = nuevo("Espiral Nostalgica")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.006 + 0.04*q1 + 0.01*q2)*dt;
    {acota("ph", DOSPI*10)}
    gi = gi + (0.002 + 0.01*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = ph; q5 = gi;
    q10 = 0.06*sin(time*0.05); q11 = 0.04*cos(time*0.07);
    """
    p.pixel = """
    zoom = 0.985 - 0.02*q1 + 0.01*rad;
    rot = 0.03 + 0.03*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.38 + 0.04*sin(t*4 + q5*3) + value1*0.04;
    x = 0.5 + rr*cos(t + q5)*q19*1.6*q18;
    y = 0.5 + rr*sin(t + q5)*q19;
    r = 1; g = 0.55 + 0.25*q3; b = 0.35; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.93) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.002;
    float a = atan2(d.y, d.x);
    float v = sin(log(r)*5.0 - a*2.0 + q4*2.0);
    float w = sin(log(r)*3.0 + a*3.0 - q5*2.0);
    float suave = 0.5 + 0.5*v;
    float fino = pow(abs(sin((v + w)*1.6)), 12.0);
    float3 pal = lerp(float3(0.4, 0.02, 0.08), float3(1.0, 0.55, 0.2), suave*suave);
    float3 c = pal*(0.18 + 0.25*suave)*saturate(r*3.0) + float3(0.95, 0.7, 0.6)*fino*(0.12 + 0.3*q3)*saturate(r*4.0);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.12, 0.1);
""" + final(1.3) + "\n}"
    return p


def caleido_de_vela():
    """Feedback liquido: un remolino per_pixel tuerce un trazo de espectro; el comp lo dobla en
    7 pliegues espejo con centro que deambula despacio."""
    p = nuevo("Caleido de Vela")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = 0.16*sin(time*0.05); q11 = 0.09*cos(time*0.037);
    q12 = time*0.02 - int(time*0.02/6.2832)*6.2832;
    zoom = 1.015 + 0.06*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*5 - q4*3) + 0.05*q2*cos(ang*3 + q4) + 0.02*sin(x*6 + q4);
    zoom = zoom + 0.03*sin(rad*8 - q4*4)*(0.4 + q1);
    dx = 0.006*sin(y*9 + q4*2); dy = 0.006*cos(x*7 - q4*1.5);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.07*q1 + 0.08*value1*(0.5 + q1) + 0.08*sin(t*3 + q4*2);
    x = 0.5 + 0.12*sin(q4*0.7) + rr*cos(t + q4)*q19*1.8*q18;
    y = 0.5 + 0.08*cos(q4*0.5) + rr*sin(t*2 + q4)*q19*1.5;
    r = 1; g = 0.35 + 0.3*sample + 0.2*q3; b = 0.25 + 0.15*(1 - sample);
    a = 0.6 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.06;
    ret = saturate(c*float3(0.965, 0.93, 0.935) - 0.004);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q12;
    float seg = 0.8976;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p*aspect.yx + float2(q10, q11)*0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.35, 0.15, 0.12);
    c += float3(0.03, 0.004, 0.01);
""" + final(1.4, 0.4, rapido=True) + "\n}"
    return p


def moire_sepia():
    """Interferencia de dos fuentes de anillos que orbitan una alrededor de la otra; el producto
    forma un moire suave sepia rosado con crestas ambar. El bajo comprime la longitud de onda."""
    p = nuevo("Moire Sepia")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.012*q2)*dt;
    {acota("orb", DOSPI*10)}
    ph = ph + (0.01 + 0.06*q1)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    dd = 0.18 + 0.1*sin(time*0.06);
    q10 = dd*cos(orb)*1.4; q11 = dd*sin(orb)*0.8;
    q12 = 30 + 8*q1;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4*0.3)*q19*1.7;
    y = 0.5 + (0.3*sin(t*3 - q4*0.2) + value1*0.05)*q19;
    r = 1; g = 0.65; b = 0.4; a = 0.15 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float d1 = length(d - float2(q10, q11));
    float d2 = length(d + float2(q10, q11));
    float v = sin(d1*q12 - q4)*sin(d2*q12 - q4*0.8);
    float suave = 0.5 + 0.5*v;
    float fino = pow(saturate(v), 8.0);
    float3 pal = lerp(float3(0.35, 0.03, 0.08), float3(0.85, 0.52, 0.45), suave);
    float3 c = pal*(0.15 + 0.4*suave*suave) + float3(1.0, 0.6, 0.2)*fino*(0.3 + 0.4*q3);
    c *= 1.0 - 0.5*saturate(length(d)*0.9 - 0.3);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def lazos_lentos():
    """Espirografo: hipotrocoide de razon no entera que cambia de forma muy despacio y nunca se
    cierra; con el brazo mas largo que el radio cruza el centro. Estelas largas que se tuercen."""
    p = nuevo("Lazos Lentos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = 3.3 + 1.2*sin(time*0.03);
    q11 = 1.1 + 0.2*sin(time*0.05);
    zoom = 1.0 + 0.03*q1;
    rot = 0.006*sin(time*0.1) + 0.012*q2;
    """
    p.pixel = "rot = rot + 0.02*sin(rad*6 - time*0.5); zoom = zoom + 0.008*rad; dx = 0.003*sin(y*6 + time*0.3);"
    for i, (r, g, b) in enumerate(((1.0, 0.6, 0.22), (0.85, 0.25, 0.35))):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{3 + i*2} + q4*{0.5 + i*0.3};
    k = q10 + {i*0.45};
    d = (k - 1)*q11;
    s = (0.26 + 0.04*q1)*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + px*(1 + 0.1*value1)*q19*1.5*q18 + {0.22 - i*0.44}*sin(q4*0.4 + {i})*q19*q18;
    y = 0.5 + py*(1 + 0.1*value1)*q19*1.5 + {0.08 - i*0.16}*cos(q4*0.3)*q19;
    r = {r}; g = {g} + 0.15*q3; b = {b};
    a = 0.14 + 0.2*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.945, 0.945) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.12, 0.1);
    c += float3(0.025, 0.004, 0.008);
""" + final(1.3) + "\n}"
    return p


def eco_interminable():
    """Dos poligonos de contorno fino que giran en sentidos opuestos; el feedback con zoom y giro
    los repite hacia afuera al infinito (se dibujan uno de cada cuatro cuadros, asi quedan copias
    separadas) y el warp los vira a burdeos mientras se alejan."""
    p = nuevo("Eco Interminable")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.03 + 0.04*q1;
    rot = 0.02*sin(time*0.06) + 0.03*q2;
    cx = 0.5 + 0.04*sin(time*0.05); cy = 0.5 + 0.03*cos(time*0.04);
    """
    p.figuras.append(Figura(lados=5, rad=0.2, a=0.0, a2=0.0, borde_a=0.9, aditiva=True,
                            borde_r=1.0, borde_g=0.62, borde_b=0.25, por_cuadro="""
    sides = 4 + int(q6/8) % 3;
    rad = 0.22 + 0.07*q1;
    ang = q4*0.5;
    border_g = 0.55 + 0.2*q3;
    border_a = (0.65 + 0.3*min(q1, 1))*below(frame % 4, 0.5);
    """))
    p.figuras.append(Figura(lados=3, rad=0.1, a=0.0, a2=0.0, borde_a=0.7, aditiva=True,
                            borde_r=0.9, borde_g=0.35, borde_b=0.45, por_cuadro="""
    sides = 3 + int(q6/8) % 2;
    rad = 0.13 + 0.04*q1;
    ang = -q4*0.8;
    border_a = (0.5 + 0.3*q3)*equal(frame % 4, 2);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.96, 0.955) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.15, 0.13);
    c += float3(0.03, 0.004, 0.01);
""" + final(1.3) + "\n}"
    return p


def pliegues_de_terciopelo():
    """Curvas de nivel finas de un plasma deformado, dibujadas en el warp: el feedback (giro
    per_pixel ondulado) las arrastra y cada linea deja una estela que se funde en burdeos."""
    p = nuevo("Pliegues de Terciopelo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    f = f + (0.004 + 0.02*q1 + 0.008*q2)*dt;
    {acota("f", DOSPI*10)}
    q4 = f;
    q10 = 2.6 + 0.8*min(q1, 1);
    zoom = 1.006 + 0.025*q1;
    """
    p.pixel = """
    rot = 0.015*sin(rad*5 - time*0.5) + 0.015*q2*sin(ang*2 + time*0.3);
    zoom = zoom + 0.006*sin(ang*3 + time*0.4);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*float3(0.95, 0.9, 0.91) - 0.005;
    float2 p = (uv - 0.5)/aspect.yx*2.5;
    float2 w = p + 0.6*float2(sin(p.y*1.3 + q4), cos(p.x*1.1 - q4*0.8));
    float v = sin(w.x*1.5 + q4*0.7) + sin(w.y*1.8 - q4*0.5) + sin(length(w)*2.2 - q4);
    float k = v*q10;
    float lin = pow(abs(sin(k)), 24.0);
    float s = 0.5 + 0.5*sin(v*1.3 + q4*0.4);
    float3 pal = lerp(float3(0.7, 0.1, 0.2), float3(1.0, 0.62, 0.3), s);
    float3 col = pal*lin*(0.4 + 0.45*min(q1, 1.0)) + float3(0.9, 0.6, 0.55)*lin*q3*0.3;
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.12, 0.1);
    c += float3(0.03, 0.004, 0.01);
""" + final(1.3) + "\n}"
    return p


PRESETS = [abrazo_de_estelas, vetas_de_ambar, espiral_nostalgica, caleido_de_vela,
           moire_sepia, lazos_lentos, eco_interminable, pliegues_de_terciopelo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
