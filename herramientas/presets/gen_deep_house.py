"""Genera los presets projectK de Deep House (deep house, soulful, lo-fi house, nu-disco lento).

Uso: python gen_deep_house.py   -> regenera todo en presets_projectK/Deep House

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: azul marino de fondo, violeta y turquesa tenue (nunca neon saturado);
- el caracter del movimiento: profundo y sedoso, lento, sin cortes bruscos;
- la respuesta al ritmo: pulso constante y suave del bombo en negras (caidas largas, sin
  destellos blancos) y los acordes (medios) que van TINENDO el color entre violeta y turquesa.

Las 8 tecnicas:
  1. Seda Profunda         - plasma con dominio deformado (comp): bandas sedosas y brillo satinado.
  2. Marea Violeta         - feedback liquido con remolino lento doblado en caleidoscopio de 6.
  3. Tunel Nocturno        - tunel infinito procedural (1/r, angulo) de anillos suaves que se tuerce.
  4. Espirografo Lento     - dos hipotrocoides finos con estelas largas que giran con los acordes.
  5. Moire Sedoso          - dos rejillas de lineas que giran una contra otra: franjas de batido.
  6. Eco Recursivo         - poligonos de contorno fino tragados por zoom < 1 con giro: recursion.
  7. Polvo en Deriva       - polvo de puntos (filotaxis) arrastrado por un campo de flujo.
  8. Pliegues de Terciopelo - curvas espectrales en espejo de 4 (Rorschach) con estelas que se abren.

Sincronia comun (ver ritmo()):
  q1 graves (envolvente con caida larga normalizada por fps) -> pulso de zoom/escala/brillo;
  q2 medios -> giro/forma; q3 agudos -> brillo fino; q4 cuenta de golpes (0..239);
  q6 envolvente del ultimo golpe; q7 tinte 0..1 (0 violeta, 1 turquesa) que avanza con los
  acordes; q5 fase lenta que acelera un poco con la energia; q10 = q5 envuelto para shaders.
Aspecto (como en gen_salsa): q8/q9 para figuras, q19 para olas (circulos con R*q19 en los dos
ejes), q18 factor de ancho. En shaders el aspecto sale de texsize.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Deep House")
GENERO = "Deep House"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.93, kt=0.80, refr=0.30, umbral=1.18):
    """Bloque per_frame comun: caidas largas (pulso suave en negras, ~120-125 BPM)."""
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
    q1 = min(1, vb*0.7 + vg*0.4); q2 = vm; q3 = vt;
    q4 = cuenta; q6 = vg;
    tin = tin + (0.0015 + 0.012*vm + 0.004*min(max(mid_att - 0.8, 0), 1))*dt;
    tin = tin - int(tin/{DOSPI})*{DOSPI};
    q7 = 0.5 + 0.5*sin(tin);
    fase = fase + (0.004 + 0.008*q1 + 0.004*q2)*dt;
    fase = fase - int(fase/{DOSPI*20})*{DOSPI*20};
    q5 = fase; q10 = fase;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


# Paleta en HLSL: azul marino, violeta, turquesa tenue y mezcla por el tinte q7.
PAL = """
    float3 navy = float3(0.03, 0.05, 0.20);
    float3 viol = float3(0.50, 0.20, 0.92);
    float3 turq = float3(0.12, 0.66, 0.72);
    float3 tinte = lerp(viol, turq, q7);
"""


def tono(var, mezcla):
    """Color de ola/figura: mezcla violeta -> turquesa segun la expresion mezcla (0..1)."""
    return (f"mz = {mezcla}; {var}r = 0.50 - 0.38*mz; {var}g = 0.20 + 0.46*mz; "
            f"{var}b = 0.92 - 0.20*mz;")


def final(ganancia=1.4, pulso=0.35):
    """Cierre del comp: pulso suave de brillo con los graves y mapeo que no quema."""
    base = 1.0 - pulso*0.4
    return f"""    c *= {base:.3f} + {pulso:.3f}*q1;
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def seda_profunda():
    """Plasma con dominio deformado: bandas anchas y sedosas con un brillo satinado fino. Los
    medios deforman el dominio y tinen; el bombo empuja el brillo y la escala."""
    p = nuevo("Seda Profunda")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = 2.4 - 0.35*q1;
    q12 = 0.5 + 0.7*q2;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q11;
    float2 w = p + 0.7*float2(sin(p.y*1.3 + q10*0.9), cos(p.x*1.1 - q10*0.7))*q12;
    w += 0.4*float2(sin(w.y*2.1 - q10*0.5), cos(w.x*1.7 + q10*0.6));
    float v = sin(w.x*1.8 + q10*0.7) + sin(w.y*2.2 - q10*0.5) + sin((w.x + w.y)*1.4 + q10*0.3);
    float bandas = 0.5 + 0.5*sin(v*2.6);
    float satin = pow(bandas, 10.0);
    float t = 0.5 + 0.5*sin(v*0.9 + q10*0.4);
    float3 col = lerp(navy, tinte, bandas*0.8) + lerp(viol, turq, t)*satin*(0.35 + 0.25*q3);
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float3 c = col*(0.75 + 0.6*q1) + viejo*0.25;
""" + final(1.3, 0.25) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def marea_violeta():
    """Feedback liquido: remolino per_pixel lento que arrastra un trazo de espectro; el comp lo
    dobla en 6 pliegues espejo cuyo centro deambula despacio."""
    p = nuevo("Marea Violeta")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.02 + 0.04*q1;
    q11 = q10*0.08;
    q12 = 0.06*sin(q10*0.21); q13 = 0.05*cos(q10*0.17);
    """
    p.pixel = """
    rot = 0.03*sin(rad*7 - time*0.6) + 0.03*q2*cos(ang*3 + time*0.4);
    zoom = zoom + 0.02*sin(rad*10 - time*1.1)*(0.4 + q1);
    dx = 0.003*sin(y*8 + time*0.5);
    dy = 0.003*cos(x*7 - time*0.4);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.5,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.08*value1*(0.5 + q1) + 0.08*sin(t*3 + q5*2);
    x = 0.5 + rr*cos(t + q5)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q5)*q19*1.4;
    """ + tono("", "0.5*q7 + 0.5*sample") + """
    a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.965 - 0.004);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 d = (uv - 0.5 - float2(q12, q13))*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q11;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m)/asp, sin(m))*r;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*0.5;
    c += navy*(0.7 + 0.3*q1);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def tunel_nocturno():
    """Tunel infinito (1/r, angulo) de anillos suaves y vetas espirales tenues; el bombo empuja
    el viaje con suavidad, los medios tuercen las vetas y tinen las paredes."""
    p = nuevo("Tunel Nocturno")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    viaje = viaje + (0.25 + 0.9*q1)/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q11 = viaje;
    tw = tw + (0.08 + 0.35*q2)/max(fps, 15);
    tw = tw - int(tw/{DOSPI*10})*{DOSPI*10};
    q12 = tw;
    q13 = 0.08*sin(time*0.13); q14 = 0.06*cos(time*0.11);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 d = (uv - 0.5 - float2(q13, q14))*float2(asp, 1.0);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q11;
    float aa = a + q12 + z*0.25;
    float anillos = pow(0.5 + 0.5*sin(z*6.2832), 4.0);
    float vetas = pow(0.5 + 0.5*sin(aa*5.0 + z*2.0), 6.0);
    float niebla = saturate(r*2.5);
    float t = 0.5 + 0.5*sin(z*0.7 + q12*0.5);
    float3 pared = lerp(tinte, lerp(viol, turq, t), 0.5);
    float3 c = navy*(0.8 + 0.4*niebla) + pared*(anillos*0.7 + vetas*0.45)*niebla*(0.7 + 0.6*q1);
    c += turq*pow(anillos*vetas, 2.0)*0.6*q3;
""" + final(1.4, 0.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def espirografo_lento():
    """Dos hipotrocoides de razon no entera, trazo fino y estelas largas; los acordes hacen
    girar la imagen y cambian la razon muy despacio. El bombo abre las curvas."""
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.004 + 0.025*q1;
    rot = 0.004*sin(time*0.11) + 0.012*q2;
    q11 = 3.6 + 1.3*sin(time*0.03);
    q12 = 1.1 + 0.2*sin(time*0.05);
    """
    p.pixel = """
    rot = rot + 0.012*sin(rad*5 - time*0.5)*(0.4 + q2);
    """
    for i in range(2):
        ox = (0.0, 0.0)[i]
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{7 + i*4} + q5*{0.3 + i*0.2};
    k = q11 + {i*0.55};
    d = (k - 1)*q12;
    s = (0.30 + 0.06*q1)*{1.0 - i*0.15}*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + ({ox} + px*(1 + 0.1*value1)*q18)*q19*1.3;
    y = 0.5 + py*(1 + 0.1*value1)*q19*1.3;
    {tono("", f"abs(q7 - {i}*0.7)")}
    a = 0.05 + 0.10*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.93 - 0.008);
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + navy*0.6;
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_sedoso():
    """Dos rejillas de lineas que giran lento una contra otra: su producto da franjas de batido
    anchas que se mueven como tela. El bombo aprieta las rejillas; los medios cambian el angulo."""
    p = nuevo("Moire Sedoso")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.002 + 0.01*q2)*dt;
    ga = ga - int(ga/{DOSPI})*{DOSPI};
    q11 = cos(ga); q12 = sin(ga);
    q13 = cos(-ga*1.3 + 0.35); q14 = sin(-ga*1.3 + 0.35);
    q15 = 34 + 8*q1;
    q16 = time*0.3 - int(time*0.3/{DOSPI})*{DOSPI};
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;""" + PAL + """
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q15*clamp(texsize.y/600.0, 0.5, 1.0);
    float c1 = dot(p, float2(q11, q12));
    float c2 = dot(p, float2(q13, q14)) + 0.05*sin(length(p)*6.0 - q16);
    float l1 = 0.5 + 0.5*sin(c1*fq + q16);
    float l2 = 0.5 + 0.5*sin(c2*fq*1.04 - q16*0.7);
    float m = l1*l2;
    float bat = 0.5 + 0.5*cos((c1 - c2*1.04)*fq);
    float3 c = navy + tinte*m*(0.35 + 0.65*bat)*(0.7 + 0.6*q1);
    c += lerp(turq, viol, q7)*pow(bat, 6.0)*0.25*(0.5 + q3);
""" + final(1.4, 0.25) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def eco_recursivo():
    """Dos poligonos de contorno fino; el feedback los traga hacia el centro (zoom < 1) con giro
    lento, dejando una recursion de copias anidadas cada vez mas oscuras y tenidas."""
    p = nuevo("Eco Recursivo")
    p.base.update(decay=0.98, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + """
    zoom = 0.972 - 0.025*q1;
    rot = 0.025 + 0.03*q2;
    """
    p.figuras.append(Figura(lados=4, rad=0.4, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    sides = 4 + int(q4/16) % 3;
    rad = 0.75 + 0.08*q1;
    ang = q5*0.5;
    """ + tono("border_", "q7") + """
    border_a = 0.55 + 0.4*q1;
    """))
    p.figuras.append(Figura(lados=3, rad=0.3, a=0.0, a2=0.0, borde_a=0.7, borde_grueso=False,
                            por_cuadro="""
    sides = 3 + int(q4/8) % 3;
    rad = 0.48 + 0.06*q2;
    ang = -q5*0.8;
    """ + tono("border_", "1 - q7") + """
    border_a = 0.35 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*float3(0.982, 0.986, 0.993) - 0.0015);
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*0.5 + navy*0.7;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def polvo_en_deriva():
    """Polvo de puntos sembrado en espiral de filotaxis y arrastrado por un campo de flujo de
    senos cruzados: deja hilos de humo turquesa/violeta. El bombo infla la nube; los agudos
    dan brillo a los granos de afuera."""
    p = nuevo("Polvo en Deriva")
    p.base.update(decay=0.975, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.006 + 0.02*q1;
    q11 = 0.8 + 0.35*q1;
    """
    p.pixel = """
    dx = 0.004*sin(y*6 + q5*1.3) + 0.002*sin(rad*9 - q5);
    dy = 0.004*cos(x*5 - q5) + 0.002*cos(ang*2 + q5*0.7);
    rot = 0.008*(0.5 + q2)*sin(rad*4 - q5*0.5);
    """
    for i, fase in enumerate((0.0, 2.1)):
        p.olas.append(Ola(samples=700, puntos=True, grueso=True, aditiva=True, smoothing=0.0,
                          por_punto=f"""
    n = sample*700;
    an = n*2.39996 + q5*{0.4 + i*0.3} + {fase};
    u = n*0.61803 - int(n*0.61803);
    rr = 0.62*sqrt(u)*q11 + 0.01*value1;
    x = 0.5 + rr*cos(an)*q19*1.5*q18;
    y = 0.5 + rr*sin(an)*q19;
    {tono("", f"abs(q7 - {i}*0.8 - u*0.3)")}
    a = 0.3 + 0.25*q1 + 0.25*q3*u;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.975 - 0.003);
}"""
    p.comp = """shader_body
{""" + PAL + """
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.8 + GetBlur2(uv)*0.4 + navy*0.8;
""" + final(1.4, 0.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def pliegues_terciopelo():
    """Rorschach: dos curvas espectrales que se retuercen con los medios, reflejadas en espejo de
    4 (izquierda/derecha y arriba/abajo); el feedback abre sus estelas hacia afuera como pliegues."""
    p = nuevo("Pliegues de Terciopelo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.025*q2)*dt;
    tor = tor - int(tor/{DOSPI*10})*{DOSPI*10};
    q11 = tor;
    zoom = 1.008 + 0.03*q1;
    """
    p.pixel = """
    sx2 = x - 0.5; sy2 = y - 0.5;
    dx = -0.006*sx2*(0.6 + q1) + 0.004*sin(y*7 + q5)*sx2;
    dy = -0.006*sy2*(0.6 + q1) + 0.004*cos(x*6 - q5)*sy2;
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q11)*cos(t*{b} - q5*0.6);
    w = sin(t*{c} - q11*0.5) + 0.25*sin(t*5 + q5);
    s = 0.85 + 0.25*q1 + 0.06*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    {col}
    a = 0.75;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.7", ey="0.3",
                                             col=tono("", "q7"))))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.5", ey="0.36",
                                             col=tono("", "1 - q7"))))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*float3(0.94, 0.95, 0.97) - 0.01);
}"""
    p.comp = """shader_body
{""" + PAL + """
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*0.4 + GetBlur2(m2)*0.2 + navy*0.6;
""" + final(1.35) + "\n}"
    return p


PRESETS = [seda_profunda, marea_violeta, tunel_nocturno, espirografo_lento,
           moire_sedoso, eco_recursivo, polvo_en_deriva, pliegues_terciopelo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
