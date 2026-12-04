"""Genera los presets projectK de Downtempo (downtempo, trip-hop, chillout, lounge, chillhop).

Uso: python gen_downtempo.py   -> regenera todo en presets_projectK/Downtempo

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: cafe tostado de fondo, ambar calido, verde salvia y azul polvo (tonos apagados,
  nunca neon);
- el caracter del movimiento: relajado (~90 BPM), ondas lentas y organicas, sin cortes;
- la respuesta al ritmo: pulso suave del bombo con caidas largas (nada de destellos blancos),
  los medios van tinendo de salvia a azul polvo y los agudos encienden brillos finos ambar.

Las 8 tecnicas:
  1. Marea de Ambar         - plasma con dominio deformado (comp): bandas anchas cafe/ambar.
  2. Vetas de Salvia        - curvas de nivel de un campo dibujadas en el warp, arrastradas por el feedback.
  3. Espiral Tibia          - espiral logaritmica procedural de brazos suaves (comp) con feedback.
  4. Caleido Polvoso        - feedback liquido (remolino per_pixel) doblado en 6 pliegues espejo.
  5. Interferencia Lenta    - moire de tres fuentes de anillos que deambulan.
  6. Espirografo Sonoliento - dos hipotrocoides de razon no entera con estelas largas que giran.
  7. Recursion Tostada      - fractal por sistema de funciones iteradas en el warp (3 copias).
  8. Simetria Organica      - curvas de espectro en espejo de 4 (Rorschach) con estelas que se abren.

Sincronia comun (ver ritmo()):
  q1 graves (envolvente con caida larga normalizada por fps) -> pulso de zoom/escala/brillo;
  q2 medios -> giro/forma; q3 agudos -> brillo fino; q4 cuenta de golpes (0..239);
  q6 envolvente del ultimo golpe; q7 tinte 0..1 (0 salvia, 1 azul polvo) que avanza con los
  medios; q5 fase lenta que acelera un poco con la energia; q10 = q5 envuelto para shaders.
Aspecto (como en gen_salsa): q8/q9 para figuras, q19 para olas (circulos con R*q19 en los dos
ejes), q18 factor de ancho. En shaders el aspecto sale de texsize.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Downtempo")
GENERO = "Downtempo"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.94, kt=0.84, refr=0.40, umbral=1.15):
    """Bloque per_frame comun: caidas largas y refractario largo (~90 BPM, respuesta suave)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.0, 1.1));
    vm = max(vm*pow({km}, dt), min(em*2.0, 1.1));
    vt = max(vt*pow({kt}, dt), min(et*2.0, 1.1));
    golpe = above(bass, max(1.12, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = min(1, vb*0.7 + vg*0.45); q2 = vm; q3 = vt;
    q4 = cuenta; q6 = vg;
    tin = tin + (0.0012 + 0.010*vm + 0.003*min(max(mid_att - 0.8, 0), 1))*dt;
    tin = tin - int(tin/{DOSPI})*{DOSPI};
    q7 = 0.5 + 0.5*sin(tin);
    fase = fase + (0.003 + 0.007*q1 + 0.004*q2)*dt;
    fase = fase - int(fase/{DOSPI*20})*{DOSPI*20};
    q5 = fase; q10 = fase;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


# Paleta en HLSL: cafe, ambar, salvia, azul polvo; tinte = salvia -> azul polvo segun q7.
PAL = """
    float3 cafe = float3(0.26, 0.14, 0.06);
    float3 ambar = float3(1.00, 0.58, 0.16);
    float3 salv = float3(0.50, 0.66, 0.42);
    float3 polvo = float3(0.42, 0.55, 0.72);
    float3 tinte = lerp(salv, polvo, q7);
"""


def tono(var, mezcla):
    """Color de ola: ambar (0) -> salvia (0.5) -> azul polvo (1) segun la expresion mezcla."""
    return (f"mz = {mezcla}; m1 = min(mz*2, 1); m2 = max(mz*2 - 1, 0);"
            f" {var}r = 1.0 - 0.50*m1 - 0.08*m2; {var}g = 0.58 + 0.08*m1 - 0.11*m2;"
            f" {var}b = 0.16 + 0.26*m1 + 0.30*m2;")


def final(ganancia=1.4, pulso=0.4):
    """Cierre del comp: pulso suave de brillo con los graves y mapeo que no quema."""
    base = 1.0 - pulso*0.4
    return f"""    c *= {base:.3f} + {pulso:.3f}*q1;
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def marea_de_ambar():
    """Plasma con dominio deformado: bandas anchas que ondulan despacio entre cafe y ambar con
    vetas finas; los medios deforman el dominio y el bombo abre la escala y el brillo."""
    p = nuevo("Marea de Ambar")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = 2.6 - 0.45*q1;
    q12 = 0.6 + 0.8*q2;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q11;
    float2 w = p + 0.8*float2(sin(p.y*1.2 + q10*0.8), cos(p.x*1.0 - q10*0.6))*q12;
    w += 0.5*float2(sin(w.y*1.9 - q10*0.4), cos(w.x*1.5 + q10*0.5));
    float v = sin(w.x*1.5 + q10*0.6) + sin(w.y*1.9 - q10*0.4) + sin(length(w)*1.6 - q10*0.7);
    float bandas = 0.5 + 0.5*sin(v*2.2);
    float vena = pow(abs(sin(v*4.4 + 0.6)), 14.0);
    float t = 0.5 + 0.5*sin(v*0.8 + q10*0.3);
    float3 col = lerp(cafe, ambar, bandas*0.85) + tinte*vena*(0.25 + 0.5*q3);
    col = lerp(col, col*tinte*1.6, t*0.35);
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float3 c = col*(0.6 + 0.6*q1) + viejo*0.2;
""" + final(1.2, 0.45) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def vetas_de_salvia():
    """Curvas de nivel de un campo que hierve despacio, dibujadas en el shader WARP: el feedback
    (remolino per_pixel lento) arrastra cada linea y deja vetas torcidas salvia / azul polvo con
    filos ambar. El bombo avanza el campo y aprieta las lineas; los agudos encienden los filos."""
    p = nuevo("Vetas de Salvia")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.12 + 0.9*q1 + 0.25*q2)/max(fps, 15);
    fl = fl - int(fl/{DOSPI*10})*{DOSPI*10};
    q11 = fl;
    q12 = 4.0 + 1.2*q1;
    zoom = 1.008 + 0.02*q1;
    """
    p.pixel = """
    rot = 0.02*sin(rad*5 - time*0.5) + 0.015*q2*sin(ang*2 + time*0.3);
    dx = 0.003*sin(y*6 + time*0.4);
    dy = 0.003*cos(x*5 - time*0.35);
    """
    p.warp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float3 viejo = tex2D(sampler_main, uv).xyz*float3(0.84, 0.86, 0.86) - 0.008;
    float esc = clamp(texsize.y/600.0, 0.45, 1.0);
    float2 p = (uv - 0.5)*float2(asp, 1.0)*2.6;
    float v = sin(p.x*1.4 + q11) + sin(p.y*1.8 - q11*0.6)
            + sin((p.x - p.y)*1.1 + q11*0.4) + sin(length(p - float2(sin(q11*0.2), cos(q11*0.3)))*2.2 - q11*0.8);
    float k = v*q12*esc;
    float lin = pow(abs(sin(k)), 48.0);
    float filo = pow(abs(sin(k*0.5 + 0.7)), 60.0);
    float t = 0.5 + 0.5*sin(v*0.7 + q10*0.5);
    float3 col = lerp(salv, polvo, t)*lin*(0.6 + 0.5*q1) + ambar*filo*(0.15 + 0.5*q3);
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.25 + cafe*0.35;
""" + final(1.4, 0.55) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def espiral_tibia():
    """Espiral logaritmica procedural: brazos suaves que giran hacia adentro; los medios tuercen
    los brazos, el bombo empuja el viaje y abre la luz. El warp deja una estela que se enrosca."""
    p = nuevo("Espiral Tibia")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.25 + 1.2*q1)/max(fps, 15);
    vi = vi - int(vi/{DOSPI*10})*{DOSPI*10};
    q11 = vi;
    q12 = 3.0 + 1.2*q2;
    q13 = 0.12*sin(time*0.11);
    q14 = 0.07*cos(time*0.09);
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float ca = cos(0.012);
    float sa = sin(0.012);
    float2 r = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*0.985;
    float3 c = tex2D(sampler_main, 0.5 + r).xyz;
    ret = c*float3(0.92, 0.9, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 d = (uv - 0.5 - float2(q13, q14))*float2(asp, 1.0);
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float s = log(r)*q12 + a*3.0 + q11*2.0;
    float brazo = 0.5 + 0.5*sin(s);
    float fino = pow(abs(sin(s*2.0 + 0.5)), 16.0);
    float s2 = log(r)*2.0 - a*2.0 - q11;
    float contra = pow(0.5 + 0.5*sin(s2), 6.0);
    float borde = saturate(r*3.0)*saturate(1.6 - r);
    float3 col = lerp(cafe, ambar, brazo)*brazo + tinte*contra*0.5 + ambar*fino*(0.3 + 0.6*q3);
    float3 c = col*borde*(0.65 + 0.5*q1) + tex2D(sampler_main, uv).xyz*0.45;
""" + final(1.3, 0.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def caleido_polvoso():
    """Feedback liquido: un remolino per_pixel lento tuerce un trazo de espectro y un lazo
    suave; el comp lo dobla en 6 pliegues espejo cuyo centro deambula."""
    p = nuevo("Caleido Polvoso")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = q10*0.12;
    q12 = 0.16*sin(q10*0.25) + 0.06*sin(time*0.13);
    q13 = 0.10*cos(q10*0.21) + 0.04*cos(time*0.11);
    zoom = 1.02 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.04*sin(rad*8 - time*0.4) + 0.05*q2*cos(ang*3 + time*0.3);
    zoom = zoom + 0.03*sin(rad*12 - time*0.6)*(0.3 + q1);
    dx = 0.003*sin(y*9 + time*0.3);
    dy = 0.003*cos(x*8 - time*0.25);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto="""
    t = sample*6.2832;
    x = sample;
    y = 0.5 + (0.22*sin(t*1.5 + q5) + 0.1*value1*(0.6 + q1) + 0.06*sin(t*5 - q5*2))*q19;
    """ + tono("", "0.5 + 0.5*sin(t*2 + q5)") + """
    a = 0.35 + 0.6*q1;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.3*sin(t*2 + q5*0.7) + 0.06*value1)*q19*q18;
    y = sample;
    """ + tono("", "q7") + """
    a = 0.3 + 0.4*q3 + 0.4*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.06;
    ret = saturate(c*float3(0.975, 0.97, 0.975) - 0.004);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 d = uv - 0.5 - float2(q12, q13);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q11 + r*(0.8 + 0.8*q2);
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r*(1.0 - 0.3*q1);
    p.x /= asp;
    float2 u = 0.5 + p + float2(0.2*cos(q10*0.35), 0.13*sin(q10*0.27));
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*0.45;
    c += cafe*0.25;
""" + final(1.6, 0.9) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def interferencia_lenta():
    """Interferencia: tres fuentes de ondas circulares deambulan despacio; la suma forma franjas
    de moire salvia / azul polvo sobre cafe. El bombo comprime la longitud de onda."""
    p = nuevo("Interferencia Lenta")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q11 = 0.28*sin(time*0.13); q12 = 0.16*cos(time*0.17);
    q13 = 0.28*sin(time*0.11 + 2); q14 = 0.16*cos(time*0.09 + 1);
    q15 = 0.22*sin(time*0.07 + 4); q16 = 0.14*cos(time*0.15 + 3);
    ph = ph + (0.8 + 3.5*q1)/max(fps, 15);
    ph = ph - int(ph/{DOSPI*10})*{DOSPI*10};
    q17 = ph;
    q20 = 26 + 9*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q20*clamp(texsize.y/600.0, 0.5, 1.0);
    float d1 = length(p - float2(q11, q12));
    float d2 = length(p - float2(q13, q14));
    float d3 = length(p - float2(q15, q16));
    float v = sin(d1*fq - q17) + sin(d2*fq - q17*1.1) + sin(d3*fq*0.7 + q17*0.8);
    float m = pow(saturate(abs(v)/3.0), 2.0)*2.0;
    float fino = pow(abs(sin(v*1.5708)), 20.0);
    float t = 0.5 + 0.5*sin(v*0.5 + d2*3.0 + q10);
    float3 col = cafe*0.9 + lerp(salv, polvo, t)*m*0.5 + ambar*fino*(0.35 + 0.5*q3);
    float3 c = col*(0.7 + 0.6*q1) + tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3, 0.45) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo_sonoliento():
    """Dos hipotrocoides de razon no entera que cruzan el centro, ambar y azul polvo, con
    estelas largas que se tuercen hacia afuera; los medios aceleran el giro."""
    p = nuevo("Espirografo Sonoliento")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    zoom = 1.006 + 0.035*q1;
    gi = gi + (0.002 + 0.012*q2)*dt;
    gi = gi - int(gi/{DOSPI*10})*{DOSPI*10};
    rot = 0.012*sin(gi) + 0.008;
    q11 = 3.6 + 1.4*sin(time*0.04);
    q12 = 1.1 + 0.25*sin(time*0.06);
    q13 = gi;
    """
    p.pixel = """
    rot = rot + 0.02*sin(rad*5 - time*0.7)*(0.4 + q2);
    """
    for i in range(2):
        ox, oy = ((0.05, -0.02), (-0.05, 0.025))[i]
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{3 + i*2} + q13*{1 + i};
    k = q11 + {i*0.55};
    d = (k - 1)*q12;
    s = (0.36 + 0.06*q1)*{1.0 - i*0.15}*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + ({ox} + px*(1 + 0.12*value1)*1.4*q18)*q19;
    y = 0.5 + ({oy} + py*(1 + 0.12*value1))*q19;
    {tono("", "0.1" if i == 0 else "0.95")}
    a = 0.07 + 0.12*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.89, 0.87, 0.86) - 0.008;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
    c += cafe*0.3;
""" + final(1.3, 0.45) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def recursion_tostada():
    """Fractal por recursion: el warp convierte cada cuadro en tres copias suyas giradas y a
    la mitad (sistema de funciones iteradas); el atractor se dobla con los medios y se abre con
    el bombo. Cada copia va tenida: ambar, salvia, azul polvo."""
    p = nuevo("Recursion Tostada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    gi = gi - int(gi/{DOSPI})*{DOSPI};
    orb = orb + (0.001 + 0.004*q3)*dt;
    orb = orb - int(orb/{DOSPI})*{DOSPI};
    q11 = gi + 0.3*sin(time*0.13);
    q12 = 1.9 - 0.22*q1;
    dd = 0.24 + 0.04*sin(time*0.11);
    q13 = dd*cos(orb);          q14 = dd*sin(orb);
    q15 = dd*cos(orb + 2.094);  q16 = dd*sin(orb + 2.094);
    q17 = dd*cos(orb + 4.189);  q20 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*3 + q11)*q19*2;
    y = 0.5 + rr*sin(t*5 - q5)*q19*1.6;
    r = 1; g = 0.7; b = 0.35 + 0.3*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q11);
    float sa = sin(q11);
    float2 d1 = (p - float2(q13, q14))*q12;
    float2 d2 = (p - float2(q15, q16))*q12;
    float2 d3 = (p - float2(q17, q20))*q12;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.82, 0.55);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.75, 0.95, 0.7));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.7, 0.85, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*ambar*0.3;
    c += cafe*0.35;
""" + final(1.6, 0.45) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def simetria_organica():
    """Rorschach: dos curvas de espectro (ambar y salvia) que se retuercen lento con los
    medios, reflejadas en espejo de 4 (izq/der y arriba/abajo); las estelas se abren hacia
    afuera con un vaiven ondulado."""
    p = nuevo("Simetria Organica")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.003 + 0.025*q2)*dt;
    tor = tor - int(tor/{DOSPI*10})*{DOSPI*10};
    q11 = tor;
    zoom = 1.012 + 0.04*q1;
    rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5; sy2 = y - 0.5;
    dx = 0.012*sin(y*7 + q11*1.5)*sx2;
    dy = 0.012*sin(x*6 - q11)*sy2;
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q11) * cos(t*{b} - q5*0.6);
    w = sin(t*{c} - q11*0.5) + 0.3*sin(t*4 + q5);
    s = 0.8 + 0.3*q1 + 0.06*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    {col}
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.7", ey="0.3",
                                             col=tono("", "0.05 + 0.1*q3"))))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.5", ey="0.36",
                                             col=tono("", "0.45 + 0.5*q7"))))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.92) - 0.012;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*0.35 + GetBlur2(m)*ambar*0.15 + cafe*0.25;
""" + final(1.3, 0.45) + "\n}"
    return p


PRESETS = [marea_de_ambar, vetas_de_salvia, espiral_tibia, caleido_polvoso,
           interferencia_lenta, espirografo_sonoliento, recursion_tostada, simetria_organica]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
