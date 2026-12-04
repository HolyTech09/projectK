"""Genera los presets projectK de Shoegaze (shoegaze, dream pop, noise pop, nugaze).

Uso: python gen_shoegaze.py   -> regenera todo en presets_projectK/Shoegaze

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: rosa niebla, azul lavanda y blanco lechoso sobre un violeta grisaceo profundo
  (tonos empolvados, nunca neon);
- el caracter del movimiento: "muro de sonido": brumas densas, todo difuminado y en capas,
  movimiento envolvente y lento, sin cortes; la imagen se difunde (blur en el feedback) en
  vez de dejar trazos nitidos;
- la respuesta al ritmo: el bombo hincha la bruma (escala/zoom) y la ilumina con caida larga,
  los medios (guitarras con fuzz) hacen girar y retorcer las capas, los agudos encienden un
  brillo lechoso fino. Nada de destellos blancos de pantalla completa.

Las 8 tecnicas:
  1. Muro de Niebla        - plasma con dominio deformado en tres capas (comp), bruma densa.
  2. Deriva Lavanda        - feedback liquido con difusion: remolino per_pixel + blur en el warp
                             que funde un anillo de espectro en humo.
  3. Tunel Difuso          - tunel procedural (1/r, angulo) pintado en el warp con estela que se
                             hunde y se emborrona.
  4. Caleido Lechoso       - feedback de curvas suaves doblado en 8 pliegues espejo que deambulan.
  5. Moire de Bruma        - interferencia de tres fuentes de anillos en doble exposicion
                             (dos copias desfasadas rosa / lavanda).
  6. Espirografo Velado    - dos hipotrocoides de razon no entera con estelas largas y halo.
  7. Recursion de Seda     - fractal por sistema de funciones iteradas en el warp (3 copias),
                             envuelto en desenfoque para que las copias se lean como velos.
  8. Corriente Rosada      - hilos de luz arrastrados por un campo de flujo convergente que se
                             estiran en filamentos de humo.

Sincronia comun (ver ritmo()):
  q1 graves (envolvente con caida larga normalizada por fps) -> escala/zoom/brillo;
  q2 medios -> giro/torsion; q3 agudos -> brillo lechoso fino; q4 cuenta de golpes (0..239);
  q6 envolvente del ultimo golpe; q7 tinte 0..1 (0 rosa, 1 lavanda) que avanza con los medios;
  q5 fase lenta que acelera un poco con la energia; q10 = q5 (para shaders).
Aspecto (como en gen_salsa): q8/q9 para figuras, q19 para olas (circulos con R*q19 en los dos
ejes), q18 factor de ancho. En shaders el aspecto sale de texsize.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Shoegaze")
GENERO = "Shoegaze"
DOSPI = 6.2832


def ritmo(kb=0.91, km=0.95, kt=0.86, refr=0.35, umbral=1.15):
    """Bloque per_frame comun: caidas largas (bruma que se hincha y se apaga despacio)."""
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
    tin = tin + (0.0010 + 0.008*vm + 0.002*min(max(mid_att - 0.8, 0), 1))*dt;
    tin = tin - int(tin/{DOSPI})*{DOSPI};
    q7 = 0.5 + 0.5*sin(tin);
    fase = fase + (0.0025 + 0.006*q1 + 0.004*q2)*dt;
    fase = fase - int(fase/{DOSPI*20})*{DOSPI*20};
    q5 = fase; q10 = fase;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


# Paleta en HLSL: fondo violeta grisaceo, rosa niebla, lavanda, blanco lechoso.
PAL = """
    float3 fondo = float3(0.10, 0.07, 0.14);
    float3 rosa = float3(0.95, 0.58, 0.76);
    float3 lav = float3(0.60, 0.60, 0.98);
    float3 leche = float3(0.96, 0.92, 0.96);
    float3 tinte = lerp(rosa, lav, q7);
"""


def tono(var, mezcla):
    """Color de ola: rosa niebla (0) -> lechoso (0.5) -> lavanda (1) segun la expresion mezcla."""
    return (f"mz = {mezcla}; m1 = min(mz*2, 1); m2 = max(mz*2 - 1, 0);"
            f" {var}r = 0.95 + 0.01*m1 - 0.36*m2; {var}g = 0.58 + 0.34*m1 - 0.32*m2;"
            f" {var}b = 0.76 + 0.20*m1 + 0.02*m2;")


def final(ganancia=1.4, pulso=0.45):
    """Cierre del comp: la bruma se ilumina con los graves; mapeo suave que no quema."""
    base = 1.0 - pulso*0.4
    return f"""    c *= {base:.3f} + {pulso:.3f}*q1;
    ret = 1.0 - exp(-c*{ganancia});"""


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def muro_de_niebla():
    """Plasma con dominio deformado en tres capas: brumas densas rosa/lavanda que se enroscan
    despacio; el bombo hincha la escala y la luz, los medios retuercen el dominio."""
    p = nuevo("Muro de Niebla")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = 2.3 - 0.5*q1;
    q12 = 0.7 + 0.7*q2;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q11;
    float2 w = p + 0.9*float2(sin(p.y*1.3 + q10*0.5), cos(p.x*1.1 - q10*0.4))*q12;
    w += 0.6*float2(sin(w.y*2.1 - q10*0.3), cos(w.x*1.7 + q10*0.35));
    w += 0.35*float2(sin(w.y*3.3 + q10*0.6), cos(w.x*2.9 - q10*0.5));
    float v1 = sin(w.x*1.2 + q10*0.4) + sin(w.y*1.5 - q10*0.3);
    float v2 = sin(length(w)*1.4 - q10*0.5);
    float m = saturate(0.45 + 0.22*(v1 + v2));
    float h = 0.5 + 0.5*sin(v1*1.3 + q10*0.2);
    float3 col = lerp(fondo, lerp(rosa, lav, h), m*0.85);
    col += leche*pow(m, 5.0)*(0.25 + 0.5*q3);
    float3 c = col*(0.55 + 0.55*q1);
""" + final(1.3, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def deriva_lavanda():
    """Feedback liquido con difusion: un anillo de espectro y un lazo lento se arrastran por
    un remolino per_pixel; el warp mezcla con el desenfoque y todo se vuelve humo lavanda."""
    p = nuevo("Deriva Lavanda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI*10)}
    q11 = gi;
    zoom = 1.008 + 0.04*q1;
    """
    p.pixel = """
    rot = 0.03*sin(rad*5 - q11*2) + (0.015 + 0.03*q2)*(1 - rad);
    dx = 0.004*sin(y*6 + q11*1.3);
    dy = 0.004*cos(x*5 - q11);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=True, smoothing=0.6,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.06*q1 + 0.06*value1;
    x = 0.5 + rr*cos(t + q11)*q19*1.2;
    y = 0.5 + rr*sin(t + q11)*q19;
    """ + tono("", "0.6 + 0.4*sin(t*2 + q5)") + """
    a = 0.12 + 0.2*q1;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.30 + 0.04*value1)*sin(t*3 + q5)*q19*1.4*q18;
    y = 0.5 + (0.22 + 0.04*value1)*sin(t*5 - q5*0.7)*q19;
    """ + tono("", "0.1 + 0.2*q3") + """
    a = 0.1 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.35);
    ret = c*float3(0.955, 0.95, 0.965) - 0.005;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.35, 0.35, 0.3))*1.6);
    float3 col = fondo + lav*saturate(l*2.0)*0.7 + rosa*saturate(l*2.0 - 0.6)*0.5
               + leche*saturate(l*2.5 - 1.8)*0.5;
    c = col + GetBlur2(uv)*float3(0.25, 0.2, 0.35);
""" + final(1.4, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def tunel_difuso():
    """Tunel procedural (1/r, angulo) pintado en el warp: el cuadro anterior se hunde hacia el
    centro y se desenfoca, asi las paredes del tunel quedan en capas de bruma. El bombo empuja
    el viaje; los medios tuercen las franjas."""
    p = nuevo("Tunel Difuso")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.25 + 1.3*q1)/max(fps, 15);
    {acota("vi", DOSPI*10)}
    tw = tw + (0.05 + 0.4*q2)/max(fps, 15);
    {acota("tw", DOSPI*10)}
    q11 = vi; q12 = tw;
    q13 = 0.08*sin(time*0.11);
    q14 = 0.05*cos(time*0.09);
    """
    p.warp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 d0 = uv - 0.5;
    float3 viejo = GetBlur1(0.5 + d0*0.97);
    float2 d = (uv - 0.5 - float2(q13, q14))*float2(asp, 1.0);
    float r = length(d) + 0.02;
    float a = atan2(d.y, d.x);
    float z = 0.35/r + q11;
    float s = sin(z*3.0 + a*2.0 + sin(a*3.0 + q12)*0.8);
    float b = 0.5 + 0.5*s;
    float f = saturate(r*2.2)*saturate(1.4 - r);
    float3 col = lerp(lav, rosa, 0.5 + 0.5*sin(z*0.7 + q12))*b*f;
    ret = viejo*0.88 + col*0.11;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur2(uv)*0.4;
    c += fondo*0.6;
    float l = dot(c, float3(0.33, 0.33, 0.34));
    c += leche*pow(saturate(l), 3.0)*0.3*q3;
""" + final(1.3, 0.55) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def caleido_lechoso():
    """Feedback de curvas suaves que se tuercen con un remolino per_pixel; el comp lo dobla en
    8 pliegues espejo cuyo centro deambula, con halo lechoso."""
    p = nuevo("Caleido Lechoso")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = q10*0.15;
    q12 = 0.14*sin(q10*0.25) + 0.05*sin(time*0.13);
    q13 = 0.08*cos(q10*0.21) + 0.04*cos(time*0.11);
    zoom = 1.025 + 0.07*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*7 - time*0.6) + 0.05*q2*cos(ang*3 + time*0.4);
    zoom = zoom + 0.03*sin(rad*10 - time)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.6, por_punto="""
    t = sample*6.2832;
    rr = 0.36 + 0.08*value1;
    x = 0.5 + (0.12*sin(q5*0.7) + rr*sin(t*3 + q5))*q19*1.4;
    y = 0.5 + (0.08*cos(q5*0.5) + rr*sin(t*2 - q5*0.5))*q19;
    """ + tono("", "0.5 + 0.5*sin(t*2 + q5)") + """
    a = 0.3 + 0.2*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.2);
    ret = c*float3(0.96, 0.95, 0.965) - 0.004;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 d = uv - 0.5 - float2(q12, q13);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q11;
    float seg = 0.7854;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p + float2(q12, q13)*0.5;
    float3 c = tex2D(sampler_main, u).xyz*0.8 + GetBlur1(u)*0.45 + GetBlur3(u)*leche*0.25*(0.5 + q3);
    c += fondo*0.5;
""" + final(1.3, 0.75) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_de_bruma():
    """Interferencia de tres fuentes de anillos que deambulan, en doble exposicion: la misma
    suma se pinta dos veces algo desfasada (rosa y lavanda), como una imagen vista a traves
    del ruido. El bombo comprime la longitud de onda."""
    p = nuevo("Moire de Bruma")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q11 = 0.26*sin(time*0.11); q12 = 0.15*cos(time*0.14);
    q13 = 0.26*sin(time*0.09 + 2); q14 = 0.15*cos(time*0.08 + 1);
    q15 = 0.2*sin(time*0.06 + 4); q16 = 0.13*cos(time*0.12 + 3);
    ph = ph + (0.6 + 3.0*q1)/max(fps, 15);
    {acota("ph", DOSPI*10)}
    q17 = ph;
    q20 = 18 + 7*q1;
    q21 = 0.015 + 0.02*q2;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q20;
    float2 o = float2(q21, -q21*0.6);
    float a1 = sin(length(p - float2(q11, q12))*fq - q17) + sin(length(p - float2(q13, q14))*fq - q17*1.1)
             + sin(length(p - float2(q15, q16))*fq*0.7 + q17*0.8);
    float2 p2 = p + o;
    float a2 = sin(length(p2 - float2(q11, q12))*fq - q17) + sin(length(p2 - float2(q13, q14))*fq - q17*1.1)
             + sin(length(p2 - float2(q15, q16))*fq*0.7 + q17*0.8);
    float m1 = pow(saturate(abs(a1)/3.0), 1.5);
    float m2 = pow(saturate(abs(a2)/3.0), 1.5);
    float fino = pow(abs(sin(a1*1.5708)), 12.0);
    float3 col = fondo + rosa*m1*0.55 + lav*m2*0.55 + leche*fino*(0.12 + 0.35*q3);
    float3 c = col*(0.65 + 0.6*q1) + tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3, 0.45) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo_velado():
    """Dos hipotrocoides de razon no entera (rosa y lavanda) que cruzan el centro con estelas
    largas que se tuercen hacia afuera; un halo ancho los vuelve velos de luz."""
    p = nuevo("Espirografo Velado")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    zoom = 1.006 + 0.035*q1;
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI*10)}
    rot = 0.006*sin(gi);
    q11 = 3.4 + 1.3*sin(time*0.035);
    q12 = 1.15 + 0.25*sin(time*0.05);
    q13 = gi;
    """
    p.pixel = """
    rot = rot + 0.02*sin(rad*5 - time*0.6)*(0.4 + q2);
    """
    for i in range(2):
        ox, oy = ((0.05, -0.02), (-0.05, 0.025))[i]
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{3 + i*2} + q13*{1 + i};
    k = q11 + {i*0.55};
    d = (k - 1)*q12;
    s = (0.30 + 0.06*q1)*{1.0 - i*0.15}*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + ({ox} + px*(1 + 0.12*value1)*1.9*q18)*q19;
    y = 0.5 + ({oy} + py*(1 + 0.12*value1))*q19;
    {tono("", "0.0" if i == 0 else "1.0")}
    a = 0.08 + 0.12*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.15);
    ret = c*float3(0.9, 0.89, 0.91) - 0.006;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*0.5;
    c += fondo*0.5 + leche*GetBlur2(uv).y*0.2*q3;
""" + final(1.3, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def recursion_de_seda():
    """Fractal por recursion: el warp convierte cada cuadro en tres copias suyas giradas y a la
    mitad (se queda el maximo); el comp lo envuelve en desenfoque y tinte para que las copias se
    lean como velos de seda. El atractor se dobla con los medios y se abre con el bombo."""
    p = nuevo("Recursion de Seda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.001 + 0.004*q3)*dt;
    {acota("orb", DOSPI)}
    q11 = gi + 0.3*sin(time*0.1);
    q12 = 1.85 - 0.2*q1;
    dd = 0.22 + 0.04*sin(time*0.09);
    q13 = dd*cos(orb);          q14 = dd*sin(orb);
    q15 = dd*cos(orb + 2.094);  q16 = dd*sin(orb + 2.094);
    q17 = dd*cos(orb + 4.189);  q20 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*2 + q11)*q19*2;
    y = 0.5 + rr*sin(t*3 - q5)*q19*1.6;
    """ + tono("", "0.5 + 0.5*sin(t + q5)") + """
    a = 0.6;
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
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.75, 0.9);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.75, 0.75, 1.0));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.95, 0.92, 0.97));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.8 + GetBlur2(uv)*tinte*0.4;
    c += fondo*0.5;
""" + final(1.5, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def corriente_rosada():
    """Campo de flujo convergente (sin/cos cruzados) que arrastra cuatro hilos ondulados de luz;
    la estela larga los estira y los funde en filamentos de humo rosa con nucleo lechoso. El
    bombo acelera el flujo y los medios lo tuercen."""
    p = nuevo("Corriente Rosada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.012*q2 + 0.008*q1)*dt;
    {acota("fl", DOSPI*10)}
    q11 = fl;
    q12 = 0.014 + 0.02*q1 + 0.004*q3;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = y*5.0 - q11;
    b1 = x*3.0 + q11*0.7 + 0.8*sin(y*2.3 - q11*0.4);
    dx = q12*(cos(a1)*sin(b1) + 0.4*sin(y*8 - q11*1.1));
    dy = q12*(-sin(a1)*cos(b1) + 0.4*cos(x*7 + q11));
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    k = int(sample*4);
    u = sample*4 - k;
    x = u;
    y = 0.2 + k*0.2 + 0.06*sin(u*9 + q11*2 + k) + value1*0.04;
    r = 0.95; g = 0.6 + 0.3*q3; b = 0.78;
    a = (0.1 + 0.25*q1)*below(u, 0.98)*above(u, 0.02);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.995, 0.993, 0.996) - 0.0015;
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.4, 0.3, 0.3));
    l = pow(saturate(l*1.5), 1.3)*1.5;
    float3 col = fondo*0.8 + rosa*saturate(l*2.0) + leche*saturate(l*2.0 - 1.2)*0.6;
    c = col + GetBlur1(uv)*lav*0.35 + GetBlur3(uv)*lav*0.5;
""" + final(1.6, 0.9) + "\n}"
    return p


PRESETS = [muro_de_niebla, deriva_lavanda, tunel_difuso, caleido_lechoso,
           moire_de_bruma, espirografo_velado, recursion_de_seda, corriente_rosada]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
