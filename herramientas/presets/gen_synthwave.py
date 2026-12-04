"""Genera los presets projectK de Synthwave (synthwave, retrowave, outrun, darksynth, chillwave).

Uso: python gen_synthwave.py   -> regenera todo en presets_projectK/Synthwave

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni cuadriculas de
suelo, ni soles, ni montanas, ni autos, ni palmeras, ni texto. El genero se nota solo en:
- la paleta: magenta, naranja de atardecer, cian y morado sobre negro azulado, con brillo
  difuso (glow) de neon y un leve corrimiento cromatico de cinta vieja;
- el movimiento: deslizamientos largos y suaves (nostalgia luminosa), sin sacudidas;
- el ritmo: el bombo (q1) empuja escala, zoom y brillo; los ARPEGIOS de sintetizador mueven la
  forma: cada golpe de medios/agudos avanza un contador de arpegio de 4 notas (q4) que cambia la
  razon de una curva, el color o el pliegue; los agudos (q3) dan destellos finos.

Las 8 tecnicas (cada una distinta):
  1. Arpegio de Neon        - nudo de lissajous cuya razon de frecuencias salta con el arpegio,
                              en espejo de 4 pliegues con estela de feedback que se abre.
  2. Eco Cuadrado           - tunel procedural de anillos de norma maxima que se enroscan en
                              espiral (cada anillo un tono de la paleta), en el shader comp.
  3. Plasma Crepuscular     - plasma de senos posterizado en bandas (degradado de atardecer) con
                              isolineas finas cian que encienden los agudos.
  4. Caleidoscopio Cromado  - feedback liquido (remolino per_pixel) doblado en 6 pliegues con
                              aberracion cromatica (r, g, b muestreados a radios distintos).
  5. Espirografo Retro      - dos hipotrocoides (cian y magenta) cuyo numero de lazos sigue el
                              arpegio, con eco de video en espejo.
  6. Moire de Memoria       - interferencia de dos familias de anillos finos que se deslizan;
                              el bombo comprime la longitud de onda.
  7. Recursion Luminica     - poligonos de contorno (varias instancias) que el feedback con zoom
                              y giro repite hacia afuera en capas que cambian de tono.
  8. Flujo Nostalgico       - chispas arrastradas por un campo de flujo que converge en vetas;
                              rampa morado -> magenta -> naranja con brillos cian en los agudos.

Sincronia comun (ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada
por fps), q4 nota del arpegio 0..3, q5 fase que avanza con la energia, q6 cuenta de golpes,
q7 envolvente del ultimo golpe de arpegio, q8/q9 aspecto de figuras, q19 aspecto de olas,
q18 factor de ancho. En los shaders el aspecto sale de texsize.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Synthwave")
GENERO = "Synthwave"
DOSPI = 6.2832

# Paleta: 0 magenta, 1 naranja atardecer, 2 cian, 3 morado.
PALETA = [(1.0, 0.1, 0.75), (1.0, 0.45, 0.08), (0.05, 0.9, 1.0), (0.55, 0.15, 1.0)]


def ritmo(kb=0.84, km=0.88, kt=0.78, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (synthwave: 80-118 BPM, caidas medias, arpegios en medios/agudos)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.3));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.3));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.3));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    nota = bor(above(mid, max(1.1, mid_att*1.15)), above(treb, max(1.1, treb_att*1.2)));
    nota = bor(nota*above(time, ta + 0.11), golpe);
    nota = nota*above(time, ta + 0.11);
    ta = if(nota, time, ta);
    arp = arp + nota;
    arp = arp - int(arp/4)*4;
    va = if(nota, 1, va*pow(0.86, dt));
    fase = fase + (0.008 + 0.025*vb + 0.012*vm)*dt;
    fase = fase - int(fase/{DOSPI*20})*{DOSPI*20};
    q1 = vb; q2 = vm; q3 = vt;
    q4 = arp; q5 = fase; q6 = cuenta; q7 = va;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def color(var, indice):
    """Asigna {var}r, {var}g, {var}b = color de la paleta segun un indice 0..3 (expresion)."""
    c = f"({indice})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{PALETA[i][k]}" for i in range(4) if PALETA[i][k]]
        comps.append(" + ".join(partes) if partes else "0")
    return f"{var}r = {comps[0]}; {var}g = {comps[1]}; {var}b = {comps[2]};"


# Paleta como funcion de t (0..1) en HLSL: morado -> magenta -> naranja -> cian.
PAL_HLSL = """    float3 c0 = float3(0.45, 0.1, 0.95);
    float3 c1 = float3(1.0, 0.08, 0.7);
    float3 c2 = float3(1.0, 0.45, 0.08);
    float3 c3 = float3(0.05, 0.85, 1.0);"""


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c += float3(0.008, 0.006, 0.03);
    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def arpegio_de_neon():
    """Nudo de lissajous: su razon (1:2, 2:3, 3:4, 3:5) salta con cada nota del arpegio y se
    desliza hacia ella; dibujado en 4 copias espejo, el feedback lo abre hacia afuera."""
    p = nuevo("Arpegio de Neon")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    fa = equal(q4,0)*1 + equal(q4,1)*2 + equal(q4,2)*3 + equal(q4,3)*3;
    fb = equal(q4,0)*2 + equal(q4,1)*3 + equal(q4,2)*4 + equal(q4,3)*5;
    na = na + (fa - na)*min(0.12*dt, 1);
    nb = nb + (fb - nb)*min(0.12*dt, 1);
    q10 = na; q11 = nb;
    q12 = q4;
    zoom = 1.018 + 0.07*q1;
    rot = 0.01*sin(time*0.17) + 0.015*q2;
    """
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        p.olas.append(Ola(samples=280, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
        t = sample*6.2832;
        s = 0.85 + 0.3*q1;
        px = sin(q10*t + q5*0.6)*0.34*s*q18 + 0.02*value1*q3;
        py = sin(q11*t + q5*0.4 + 0.5*q2)*0.28*s;
        x = 0.5 + {sx}*px*q19;
        y = 0.5 + {sy}*py*q19;
        sel = (q12 + {k} + int(sample*2)) % 4;
        {color("", "sel")}
        a = 0.3 + 0.3*q1 + 0.3*q7;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.96) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*(0.35 + 0.5*q1) + GetBlur2(uv)*float3(0.25, 0.05, 0.3);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def eco_cuadrado():
    """Tunel procedural: profundidad 1/r; en cada profundidad el plano se gira un poco mas, y los
    anillos de norma maxima (cuadrados) se enroscan en espiral. El bombo acelera el viaje."""
    p = nuevo("Eco Cuadrado")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    viaje = viaje + (0.35 + 1.6*q1)/max(fps, 15);
    {acota("viaje", 40)}
    q10 = viaje;
    tw = tw + (0.1 + 0.5*q2)/max(fps, 15);
    {acota("tw", DOSPI*10)}
    q11 = tw;
    q12 = 0.08*sin(time*0.13); q13 = 0.05*cos(time*0.11);
    q14 = time*0.03 - int(time*0.03);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q12, q13);
    d.x *= asp;
    float rr = length(d) + 0.0001;
    float z = 0.2/rr + q10;
    float an = q11 + z*0.25;
    float ca = cos(an);
    float sa = sin(an);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float m = max(abs(e.x), abs(e.y)) + 0.0001;
    float zz = 0.2/m + q10;
    float anillo = pow(abs(sin(zz*6.28318)), 18.0);
    float fino = pow(abs(sin(zz*6.28318 + 1.57)), 60.0);
    float t = frac(zz*0.125 + q14 + q4*0.25);
""" + PAL_HLSL + """
    float3 pal = lerp(lerp(c0, c1, saturate(t*3.0)), lerp(c2, c3, saturate(t*3.0 - 2.0)), saturate(t*3.0 - 1.0));
    float borde = saturate(m*5.0 - 0.1);
    float3 c = pal*anillo*borde*(0.55 + 0.8*q1) + float3(0.9, 0.9, 1.0)*fino*borde*(0.1 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.4;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def plasma_crepuscular():
    """Plasma de senos cruzados posterizado en 6 bandas del degradado de atardecer
    (morado -> magenta -> naranja); los agudos encienden isolineas finas cian."""
    p = nuevo("Plasma Crepuscular")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.02*q1)*dt;
    {acota("fl", DOSPI*20)}
    q10 = fl;
    q11 = 0.15*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*2.2;
    float v = sin(p.x*2.1 + q10) + sin(p.y*2.7 - q10*0.8)
            + sin(length(p - float2(sin(q10*0.3), cos(q10*0.4)))*3.2 - q10*1.3)
            + sin((p.x - p.y)*1.6 + q10*0.6);
    v = v*0.25 + 0.5 + q11;
    float t = floor(frac(v)*6.0)/6.0;
    float lin = pow(abs(sin(v*18.8496)), 40.0);
""" + PAL_HLSL + """
    float3 pal = lerp(lerp(c0, c1, saturate(t*2.0)), c2, saturate(t*2.0 - 1.0));
    float3 c = pal*(0.22 + 0.35*q1) + c3*lin*(0.25 + 0.9*q3);
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def caleidoscopio_cromado():
    """Feedback liquido: un remolino per_pixel tuerce un trazo de espectro; el comp lo dobla en
    6 pliegues y lee r, g, b a radios un poco distintos (aberracion cromatica de cinta)."""
    p = nuevo("Caleidoscopio Cromado")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.025 + 0.05*q1;
    q10 = q5*0.12;
    q11 = 0.08*sin(q5*0.3); q12 = 0.06*cos(q5*0.23);
    q13 = 0.006 + 0.02*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - time*1.2) + 0.06*q2*cos(ang*3 + time*0.7);
    zoom = zoom + 0.04*sin(rad*12 - time*2)*(0.3 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto=f"""
    t = sample*6.2832;
    rr = 0.18 + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q5*2);
    x = 0.5 + rr*cos(t + q5)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    sel = (q4 + int(sample*4)) % 4;
    {color("", "sel")}
    a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.955 - 0.005);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q11, q12);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q10;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 dir = float2(cos(m)/asp, sin(m));
    float2 b = 0.5 + float2(q11, q12)*0.5;
    float cr = tex2D(sampler_main, b + dir*(r + q13)).x;
    float cg = tex2D(sampler_main, b + dir*r).y;
    float cb = tex2D(sampler_main, b + dir*(r - q13)).z;
    float3 c = float3(cr, cg, cb)*(1.0 + 0.4*q1) + GetBlur1(b + dir*r)*(0.25 + 0.5*q1);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def espirografo_retro():
    """Dos hipotrocoides (cian y magenta) cuyo numero de lazos se desliza a la nota del arpegio;
    brazo mayor que el radio para que crucen el centro. Eco de video en espejo horizontal."""
    p = nuevo("Espirografo Retro")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + """
    obj = 3.3 + q4*0.75;
    kk = kk + (obj - kk)*min(0.1*dt, 1);
    q10 = kk;
    q11 = 1.1 + 0.25*sin(time*0.07);
    zoom = 1.0 + 0.045*q1;
    rot = 0.02*sin(time*0.2) + 0.03*q2;
    """
    p.pixel = "rot = rot + 0.025*sin(rad*6 - time)*(0.4 + q2);"
    for i, (r, g, b) in enumerate(((0.05, 0.9, 1.0), (1.0, 0.45, 0.08))):
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
        t = sample*6.2832*{7 + i*3} + q5*{0.3 + i*0.25};
        k = q10 + {i*0.55};
        d = (k - 1)*q11;
        s = (0.3 + 0.07*q1)*k/(k - 1 + d);
        px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
        py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
        x = 0.5 + (px*(1 + 0.12*value1)*1.3 + {0.25 - i*0.5}*(0.7 + 0.3*sin(q5*0.2)))*q19*q18;
        y = 0.5 + py*(1 + 0.12*value1)*q19;
        r = {r}; g = {g} + 0.2*q3; b = {b};
        a = 0.1 + 0.18*q1 + 0.1*q7;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.9, 0.93) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.35, 0.04, 0.3);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def moire_de_memoria():
    """Dos familias de anillos concentricos finos con centros que se deslizan lento; su producto
    hace franjas de moire cian / morado y las crestas comunes se encienden en magenta."""
    p = nuevo("Moire de Memoria")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q10 = 0.3*sin(time*0.11); q11 = 0.15*cos(time*0.14);
    q12 = -0.3*sin(time*0.09 + 1); q13 = 0.15*cos(time*0.12 + 2);
    ph = ph + (0.8 + 4*q1)/max(fps, 15);
    {acota("ph", DOSPI*10)}
    q14 = ph;
    q15 = 70 + 18*q1;
    q16 = time*0.02 - int(time*0.02);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q15*clamp(texsize.y/600.0, 0.5, 1.0);
    float d1 = length(p - float2(q10, q11));
    float d2 = length(p - float2(q12, q13));
    float a1 = 0.5 + 0.5*sin(d1*fq - q14);
    float a2 = 0.5 + 0.5*sin(d2*fq*1.05 - q14*0.9);
    float mo = a1*a2;
    float cresta = pow(mo, 8.0);
    float t = frac(q16 + (d1 - d2)*0.4);
""" + PAL_HLSL + """
    float3 base = lerp(c3, c0, 0.5 + 0.5*sin(t*6.28318));
    float3 c = base*mo*(0.3 + 0.5*q1) + c1*cresta*(0.5 + 0.8*q3 + 0.4*q7);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def recursion_luminica():
    """Anillos de poligonos de contorno (instancias) que giran en sentidos opuestos; el feedback
    con zoom hacia afuera y giro los repite en capas, y el warp corre el tono de cada capa
    (magenta -> naranja -> cian -> morado)."""
    p = nuevo("Recursion Luminica")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.03 + 0.08*q1;
    rot = 0.02*sin(time*0.15) + 0.03*q2;
    """
    p.figuras.append(Figura(lados=4, instancias=6, rad=0.1, a=0.0, a2=0.0, borde_a=1.0,
                            borde_grueso=True, por_cuadro=f"""
    an = instance/num_inst*6.2832 + q5*0.5;
    rr = 0.16 + 0.04*q1;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    sides = 3 + q4;
    rad = 0.05 + 0.03*q1 + 0.01*q7;
    ang = -q5;
    sel = (q4 + instance) % 4;
    {color("border_", "sel")}
    border_a = 0.8;
    """))
    p.figuras.append(Figura(lados=6, rad=0.12, a=0.0, a2=0.0, borde_a=0.8, borde_grueso=False,
                            por_cuadro="""
    rad = 0.07 + 0.05*q3 + 0.03*q1;
    ang = q5*0.8;
    sides = 6;
    border_r = 0.05; border_g = 0.9; border_b = 1;
    border_a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, c.gbr*float3(1.0, 0.7, 1.0), 0.06);
    ret = c*0.955 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*(0.3 + 0.5*q1) + GetBlur2(uv)*float3(0.25, 0.05, 0.35);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def flujo_nostalgico():
    """Chispas repartidas en todo el cuadro que un campo de flujo (senos cruzados) arrastra y
    junta en vetas; la luz acumulada pasa por una rampa morado -> magenta -> naranja, y los
    agudos agregan brillos cian. El bombo acelera el flujo."""
    p = nuevo("Flujo Nostalgico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.02*q2 + 0.02*q1)*dt;
    {acota("fl", DOSPI*10)}
    q10 = fl;
    q11 = 0.004 + 0.02*q1 + 0.003*q2;
    """
    p.pixel = """
    a1 = x*5.0 + q10;
    b1 = y*4.0 - q10*0.6 + 0.8*sin(x*2.0 + q10*0.5);
    dx = q11*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q10*1.5));
    dy = q11*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q10*1.2));
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.6; b = 0.8;
    a = 0.2 + 0.7*min(q1, 1);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0; g = 0; b = 1;
    a = min(q3*1.2 + q7*0.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.988, 0.985, 0.97) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 s = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(s.xy, float2(0.6, 0.4))*2.2);
""" + PAL_HLSL + """
    float3 c = lerp(lerp(c0*0.4, c1, saturate(l*2.5)), c2, saturate(l*2.5 - 1.2));
    c *= saturate(l*4.0);
    c += c3*s.z*0.9 + GetBlur1(uv).z*c3*0.4 + GetBlur1(uv).x*c0*0.5;
""" + final(1.5, 0.8) + "\n}"
    return p


PRESETS = [arpegio_de_neon, eco_cuadrado, plasma_crepuscular, caleidoscopio_cromado,
           espirografo_retro, moire_de_memoria, recursion_luminica, flujo_nostalgico]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
