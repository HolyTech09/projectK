"""Genera los presets projectK de Drum and Bass (jungle, liquid, neurofunk).

Uso: python gen_drum_and_bass.py   -> regenera todo en presets_projectK/Drum and Bass

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, recursion, flujos). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: cian, verde lima, blanco y mucho negro de fondo;
- el caracter del movimiento: VELOCIDAD (zoom/desplazamiento rapido que deja rayas de
  movimiento) y una ondulacion lenta y grave (el bajo "reese" que se tuerce);
- la respuesta al ritmo: 174 BPM, caidas muy cortas; los golpes de la caja de los breaks
  (medios con transitorio) dan sacudidas de fase y cambios de configuracion.

Sincronia comun (ver ritmo()):
- q1 graves (pulso/zoom/brillo), q2 medios (giro/forma), q3 agudos (destellos finos);
- q6 contador de golpes de bajo, q7 envolvente del ultimo golpe;
- q10 contador de golpes de caja (medios), q11 envolvente de la caja;
- q20 ondulacion reese: seno lento cuya velocidad y amplitud siguen al grave sostenido;
- q22 velocidad: acumulador que corre siempre y se dispara con el bajo (acotado);
- q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho (como en gen_salsa).
Todas las caidas van normalizadas por fps (dt = 60/fps).

Los 8 presets, cada uno con una tecnica distinta:
  1. Hiperespacio Cian     - estrellas sembradas al azar que un zoom de feedback muy rapido
                             estira en rayas radiales; anillos que nacen en cada golpe.
  2. Ondulacion Reese      - tres trazos horizontales que ondulan con el reese; el feedback
                             los barre de lado y deja rayas de movimiento horizontales.
  3. Tunel Cuadrado        - tunel procedural de anillos cuadrados dibujado en el warp; el zoom
                             del feedback lo convierte en estela de velocidad.
  4. Fractal de Breaks     - sistema de funciones iteradas (4 copias giradas en el warp); cada
                             golpe de caja cambia la torsion del atractor.
  5. Moire de Rejillas     - interferencia de dos rejillas de lineas que giran y se deslizan.
  6. Corriente Liquida     - campo de flujo que arrastra chispas; realce contra blur y rampa
                             negro -> verde azulado -> cian -> lima por intensidad.
  7. Caleido Amen          - feedback con remolino doblado en 6-8 pliegues espejo; los breaks
                             cambian el numero de pliegues.
  8. Espirografo Reese     - hipotrocoides cuyo numero de lazos ondula con el reese y con eco
                             de video en espejo.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Drum and Bass")
GENERO = "Drum and Bass"
DOSPI = 6.2832


def ritmo(kb=0.72, km=0.76, kt=0.66, refr=0.11, umbral=1.2):
    """Bloque per_frame comun (174 BPM: caidas muy cortas, refractario corto)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    caja = above(mid, max(1.2, mid_att*1.25))*above(time, tc + 0.16);
    tc = if(caja, time, tc);
    ccaja = ccaja + caja;
    ccaja = ccaja - int(ccaja/240)*240;
    vc = if(caja, 1, vc*pow({km}, dt));
    lfo = lfo + (1.2 + 2.5*min(max(bass_att - 0.7, 0), 1))*dt/60;
    lfo = lfo - int(lfo/62.832)*62.832;
    vel = vel + (0.4 + 2.5*vb + 0.6*min(bass_att, 1.5))*dt/60;
    vel = vel - int(vel/40)*40;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = ccaja; q11 = vc;
    q20 = sin(lfo)*(0.5 + 0.5*min(bass_att, 1.2));
    q21 = lfo;
    q22 = vel;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.3):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def hiperespacio():
    """Puntos sembrados al azar cerca del centro; un zoom de feedback muy rapido (que acelera
    hacia los bordes) los estira en rayas radiales. Cada golpe siembra un anillo que viaja hacia
    afuera. El punto de fuga ondula con el reese."""
    p = nuevo("Hiperespacio Cian")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    cx = 0.5 + 0.08*q20*q8; cy = 0.5 + 0.05*cos(q21*0.7)*q9;
    q12 = cx; q13 = cy;
    """
    p.pixel = """
    zoom = 1.035 + 0.09*q1 + 0.05*rad;
    rot = 0.01*q20 + 0.02*q2*sin(ang*2 + time);
    """
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    an = rand(6283)*0.001;
    rr = 0.03 + sqr(rand(1000)*0.001)*0.45;
    x = q12 + rr*cos(an)*q19*1.6;
    y = q13 + rr*sin(an)*q19;
    k = rand(3);
    r = if(equal(k,2), 0.55, 0.05); g = 1; b = if(equal(k,1), 0.15, 1);
    a = 0.5 + 0.5*min(q1 + q3, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.03 + 0.03*q7 + value1*0.01;
    x = q12 + rr*cos(t)*q19;
    y = q13 + rr*sin(t)*q19;
    r = 0.4; g = 1; b = 0.1; a = 0.15 + 0.85*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.84, 0.9, 0.9) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = uv - float2(q12, 1.0 - q13);
    float3 c = tex2D(sampler_main, uv).xyz*1.2;
    c += tex2D(sampler_main, uv - d*0.04).xyz*0.8;
    c += tex2D(sampler_main, uv - d*0.08).xyz*0.65;
    c += tex2D(sampler_main, uv - d*0.12).xyz*0.5;
    c += tex2D(sampler_main, uv - d*0.17).xyz*0.35;
    c += tex2D(sampler_main, uv - d*0.23).xyz*0.2;
    c += GetBlur1(uv)*float3(0.05, 0.2, 0.25);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def ondulacion_reese():
    """Tres trazos horizontales a todo el ancho que ondulan como el bajo reese (dos senos
    desafinados que baten); el feedback los barre de lado a gran velocidad y con un leve
    estiramiento vertical: quedan rayas de movimiento horizontales."""
    p = nuevo("Ondulacion Reese")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    q12 = sign(sin(q10*1.5708) + 0.01);
    """
    p.pixel = """
    dx = -(0.006 + 0.03*q1 + 0.01*q11)*q12;
    sy = 1.0 + 0.01*sin(x*6 + q21);
    dy = 0.003*sin(x*9 - q21*2)*(0.3 + q2);
    """
    for i, (yy, r, g, b) in enumerate(((0.32, 0.0, 1.0, 1.0), (0.5, 0.55, 1.0, 0.05),
                                         (0.68, 0.85, 1.0, 1.0))):
        p.olas.append(Ola(samples=400, aditiva=True, grueso=(i != 2), smoothing=0.0, por_punto=f"""
    u = sample;
    f1 = sin(u*{9 + i*3} + q21*{2 + i});
    f2 = sin(u*{9.6 + i*3} - q21*{1.6 + i*0.5});
    bat = (f1 + f2)*0.5;
    amp = (0.05 + 0.09*abs(q20) + 0.05*q1)*q19;
    x = u;
    y = {yy} + (bat*amp + value1*0.03*q3)*q9 + 0.04*sin(q21*0.5 + {i})*q9;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.5*min(q1 + 0.3*q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.965, 0.965) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.4, 0.45);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def tunel_cuadrado():
    """Tunel procedural de anillos cuadrados (1/max(|x|,|y|)) dibujado en el shader warp sobre
    la imagen previa: como el feedback hace zoom hacia afuera, cada anillo deja una estela de
    velocidad. El viaje lo empuja el bajo, el giro los medios, y los rieles diagonales se
    encienden con los agudos."""
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sign(sin(q10*0.785) + 0.01);
    {acota("gi", DOSPI)}
    q12 = cos(gi); q13 = sin(gi);
    q14 = 0.06*q20;
    zoom = 1.03 + 0.05*q1;
    rot = 0.01*q20;
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*float3(0.85, 0.9, 0.9) - 0.01;
    float asp = texsize.x/texsize.y;
    float2 d = (uv_orig - 0.5 - float2(q14, 0.0))*float2(asp, 1.0);
    d = float2(d.x*q12 - d.y*q13, d.x*q13 + d.y*q12);
    float m = max(abs(d.x), abs(d.y)) + 0.001;
    float z = 0.18/m + q22*2.0;
    float anillo = pow(abs(sin(z*3.14159)), 30.0);
    float diag = abs(abs(d.x) - abs(d.y))/m;
    float riel = (1.0 - smoothstep(0.0, 0.05, diag))*(0.2 + 0.8*q3);
    float niebla = smoothstep(0.03, 0.25, m);
    float sel = step(0.5, frac(z*0.5));
    float3 col = lerp(float3(0.0, 1.0, 0.95), float3(0.5, 1.0, 0.05), sel);
    float3 nuevo = (col*anillo*(0.35 + 0.6*q1) + float3(0.8, 1.0, 1.0)*riel*0.4)*niebla;
    ret = max(viejo, nuevo);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.45, 0.45);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def fractal_breaks():
    """Recursion (IFS en el warp): cada cuadro la pantalla se vuelve cuatro copias suyas a la
    mitad, giradas y desplazadas a las esquinas de un rombo; el atractor resultante se tuerce
    con los medios y cada golpe de caja salta su torsion. El bajo abre la escala."""
    p = nuevo("Fractal de Breaks")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = (q10 % 4)*0.4 - 0.6;
    tor = tor + (obj - tor)*min(0.25*dt, 1);
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q12 = tor + 0.25*sin(gi);
    q13 = 2.05 - 0.3*q1;
    dd = 0.22 + 0.03*q20;
    q14 = dd*cos(gi); q15 = dd*sin(gi);
    q16 = cos(q12); q17 = sin(q12);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.07 + 0.04*q1 + value1*0.03 + 0.015*sin(t*3 + q21*3);
    x = 0.5 + rr*cos(t)*q19*2;
    y = 0.5 + rr*sin(t)*q19*2;
    r = 0.6 + 0.4*q3; g = 1; b = 0.8; a = 0.7;
    """))
    p.warp = """shader_body
{
    float2 p = uv_orig - 0.5;
    float ca = q16;
    float sa = q17;
    float2 d1 = (p - float2(q14, q15))*q13;
    float2 d2 = (p + float2(q14, q15))*q13;
    float2 d3 = (p - float2(-q15, q14))*q13;
    float2 d4 = (p + float2(-q15, q14))*q13;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(-d4.x*sa + d4.y*ca, -d4.x*ca - d4.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.2, 1.0, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.7, 1.0, 0.25));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.9, 1.0, 1.0));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.3, 1.0, 0.7));
    ret = c*0.985 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.5, 0.9, 0.9) + GetBlur2(uv)*float3(0.05, 0.3, 0.3);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_rejillas():
    """Interferencia de dos rejillas de lineas finas con frecuencias casi iguales: al girar
    una contra otra aparecen grandes franjas de moire que corren. El bajo comprime la rejilla,
    los medios giran, la caja salta la fase y los agudos encienden la linea fina blanca."""
    p = nuevo("Moire de Rejillas")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    a1 = gi + 0.25*q20; a2 = -gi*0.7 + 0.5;
    q12 = cos(a1); q13 = sin(a1);
    q14 = cos(a2); q15 = sin(a2);
    q16 = 60 + 18*q1;
    ph = ph + 1.5*q11;
    {acota("ph", DOSPI*10)}
    q17 = q22*6 + ph;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float f = q16*clamp(texsize.y/600.0, 0.5, 1.0);
    float g1 = sin(dot(p, float2(q12, q13))*f + q17);
    float g2 = sin(dot(p, float2(q14, q15))*f*1.04 - q17*0.8);
    float lento = 0.5 + 0.5*g1*g2;
    float fino = pow(abs(g1*g2), 6.0);
    float m = smoothstep(0.35, 0.95, lento);
    float r = length(p);
    float3 cian = float3(0.0, 0.9, 1.0);
    float3 lima = float3(0.55, 1.0, 0.05);
    float3 col = lerp(cian, lima, 0.5 + 0.5*sin(r*4.0 - q17*0.3 + q20));
    float3 c = col*m*(0.35 + 0.55*min(q1, 1.0)) + float3(0.9, 1.0, 1.0)*fino*(0.12 + 0.5*q3);
    ret = saturate(c);
}"""
    return p


# --------------------------------------------------------------------------- 6
def corriente_liquida():
    """Liquid DnB: un campo de flujo con zonas que convergen (senos cruzados que ondulan con el
    reese) arrastra chispas al azar; un realce contra el blur forma vetas que se ramifican. El
    color sale solo de la intensidad: negro -> verde azulado -> cian -> lima -> blanco."""
    p = nuevo("Corriente Liquida")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2 + 0.02*q1)*dt;
    {acota("fl", DOSPI*10)}
    q12 = fl;
    q13 = 0.005 + 0.008*q1 + 0.003*q11;
    q14 = 1 + 0.6*q20;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0*q14 + q12;
    b1 = y*4.0 - q12*0.8 + 0.8*sin(x*3 + q12*0.5);
    dx = q13*(sin(a1)*cos(b1) + 0.6*cos(y*10 + q12*1.5));
    dy = q13*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q12));
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.5; g = 1; b = 0.8;
    a = 0.35 + 0.5*min(q1 + q3*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.08) + (c - GetBlur2(uv))*0.03;
    ret = saturate(c)*0.982 - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz;
    float l = dot(c0, float3(0.33, 0.34, 0.33));
    l = pow(saturate(l*1.6), 1.3)*1.6;
    float3 col = float3(saturate(l*2.5 - 1.3), saturate(l*3.0), saturate(l*3.0 - 0.4)*0.9);
    col.b *= 1.0 - saturate(l*2.0 - 1.4)*0.7;
    float3 c = col + GetBlur1(uv)*float3(0.05, 0.35, 0.35);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def caleido_amen():
    """Feedback con remolino per_pixel que tuerce un trazo de espectro; el comp lo dobla en
    pliegues espejo (6 u 8: cambia cada 8 golpes de caja). El centro de los pliegues ondula con
    el reese, el bajo hace zoom y los medios giran todo el caleidoscopio."""
    p = nuevo("Caleido Amen")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q12 = gi;
    q13 = 6 + 2*(int(q10/8) % 2);
    q14 = 0.06*q20; q15 = 0.04*sin(q21*0.6);
    zoom = 1.025 + 0.06*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*10 - time*2.2) + 0.05*q2*cos(ang*3 + time);
    zoom = zoom + 0.04*sin(rad*12 - q22*6)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.26 + 0.08*value1*(0.5 + q1) + 0.07*sin(t*3 + q12*2);
    x = 0.5 + rr*cos(t + q12)*q19*1.5;
    y = 0.5 + rr*sin(t*2 + q12)*q19;
    k = int(sample*3) % 3;
    r = if(equal(k,1), 0.55, 0.1); g = 1; b = if(equal(k,1), 0.05, 1);
    a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.955, 0.955) - 0.006;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q14, q15);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q12*0.2;
    float seg = 6.28318/q13;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.15, 0.4, 0.4);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def espirografo_reese():
    """Dos hipotrocoides de razon no entera; el numero de lazos ondula con el reese (q20), el
    bajo los agranda y los medios tuercen la fase. El feedback gira y se aleja, con eco de video
    en espejo vertical: encaje de lineas finas cian y lima."""
    p = nuevo("Espirografo Reese")
    p.base.update(decay=1.0, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=2)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q12 = fa;
    q13 = 3.6 + 0.9*q20;
    zoom = 1.01 + 0.04*q1;
    rot = 0.006*q20 + 0.02*q2;
    """
    p.pixel = "rot = rot + 0.02*sin(rad*6 - time*1.5)*(0.4 + q2);"
    for i in range(2):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{7 + i*4} + q12*{0.4 + i*0.3};
    k = q13 + {i*0.7};
    d = (k - 1)*1.2;
    s = (0.42 + 0.08*q1)*{1.0 - i*0.12}*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + px*(1 + 0.1*value1)*q19*1.5*q18;
    y = 0.5 + py*(1 + 0.1*value1)*q19;
    r = {('0.05', '0.55')[i]} + 0.4*q3; g = 1; b = {('1', '0.05')[i]} + 0.3*q3;
    a = 0.22 + 0.35*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.86, 0.9, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.4, 0.4);
""" + final(1.4) + "\n}"
    return p


PRESETS = [hiperespacio, ondulacion_reese, tunel_cuadrado, fractal_breaks,
           moire_rejillas, corriente_liquida, caleido_amen, espirografo_reese]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
