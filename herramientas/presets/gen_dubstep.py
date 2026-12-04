"""Genera los presets projectK de Dubstep (dubstep, brostep, riddim, bass music).

Uso: python gen_dubstep.py   -> regenera todo en presets_projectK/Dubstep

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion, fractales). Nada figurativo.
El genero se nota solo en:
- la paleta: verde toxico, morado y mucho negro;
- el caracter del movimiento: el WOBBLE. Un LFO cuya velocidad y profundidad gobiernan los
  medios (q2) hace temblar y deformar todo (q10 = valor del LFO ya escalado, q11 = su fase);
- la respuesta al ritmo: medio tiempo pesado (los golpes pares del contador pegan mas fuerte y
  caen lento, q7) y el DROP (subida grande y sostenida de graves) = salto de escala grande (q13).

Las 8 tecnicas:
  1. Plasma Corrosivo     - plasma con dominio torcido por el wobble; crestas verdes sobre morado.
  2. Tunel Subgrave       - tunel procedural (1/r, angulo) con lobulos que tiemblan con el LFO.
  3. Caleido Radiactivo   - feedback liquido con trazo de espectro doblado en 6 pliegues espejo.
  4. Espirografo Inestable- hipotrocoides cuyo brazo oscila con el wobble; estelas que se abren.
  5. Moire Tembloroso     - dos rejillas de lineas giradas + anillos: interferencia que vibra.
  6. Recursion Morada     - poligonos finos repetidos en 5 copias anidadas giradas (comp).
  7. Fusion Toxica        - remolino per_pixel que derrite chispas de espectro (fluido viscoso).
  8. Pliegue Fractal      - fractal de pliegues (abs(p)/dot(p,p) - c) cuyo c sigue al wobble.

Sincronia comun (ver ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida
normalizada por fps), q6 contador de golpes, q7 golpe pesado de medio tiempo, q10/q11 wobble,
q12 profundidad del wobble, q13 drop, q15 fase lenta envuelta, q16 alterna 0/1 cada 8 golpes.

Aspecto: en shaders con texsize (x se multiplica por ancho/alto); en olas un circulo de radio R
va con R*q19 en los dos ejes (q18 estira en x para llenar el formato ancho).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Dubstep")
GENERO = "Dubstep"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.88, kt=0.76, refr=0.22, umbral=1.22):
    """Bloque per_frame comun (dubstep: ~140 BPM en medio tiempo, caidas mas largas)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.3));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    pesado = golpe*equal(cuenta % 2, 0);
    vp = if(pesado, 1, vp*pow(0.93, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vp;
    q16 = int(cuenta/8) % 2;
    wobj = 1.2 + 2.5*min(max(mid_att - 0.8, 0)*2.5, 1) + 4.5*min(vm*1.5, 1);
    wr = if(below(wr, 0.5), 1.5, wr + (wobj - wr)*min(0.06*dt, 1));
    wob = wob + wr*{DOSPI}/max(fps, 15);
    wob = wob - int(wob/{DOSPI*20})*{DOSPI*20};
    q12 = 0.35 + 0.65*min(vm*1.6 + max(mid_att - 0.9, 0), 1);
    q10 = sin(wob)*q12;
    q11 = wob;
    lento = if(below(lento, 0.01), max(bass_att, 0.5), lento + (bass_att - lento)*0.2/max(fps, 15));
    drop = above(bass_att, lento*1.35)*above(time, tdrop + 6);
    tdrop = if(drop, time, tdrop);
    q13 = max(q13*pow(0.985, dt), drop);
    fl = fl + (0.004 + 0.012*vb + 0.006*vm)*dt;
    fl = fl - int(fl/{DOSPI*10})*{DOSPI*10};
    q15 = fl;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def final(ganancia=1.4, pulso=0.25):
    """Cierre del comp: pulso de brillo con graves/golpe pesado y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q7*0.5, 1.2);
    ret = 1.0 - exp(-c*{ganancia});"""


VERDE = "float3(0.45, 1.0, 0.08)"
MORADO = "float3(0.5, 0.06, 0.85)"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def plasma_corrosivo():
    """Plasma de senos cuyo dominio tuerce el wobble; las crestas finas son verde toxico,
    los valles morado oscuro y lo demas negro. El drop abre la escala de golpe."""
    p = nuevo("Plasma Corrosivo")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo()
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*(2.8/(1.0 + 0.9*q13 + 0.15*q7));
    p += q10*0.45*float2(sin(p.y*3.0 + q11), cos(p.x*2.4 - q11*0.7));
    float v = sin(p.x*2.1 + q15*3.0) + sin(p.y*2.7 - q15*2.2)
            + sin(length(p + float2(sin(q15), cos(q15*1.3)))*3.6 - q15*4.0);
    float cresta = pow(abs(sin(v*2.4 + q1*1.2)), 10.0);
    float valle = smoothstep(-0.3, 1.6, v);
    float3 c = """ + VERDE + """*cresta*(0.6 + 0.8*q1) + """ + MORADO + """*valle*(0.35 + 0.3*q7);
    c += float3(0.7, 1.0, 0.6)*pow(cresta, 6.0)*q3*0.6;
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def tunel_subgrave():
    """Tunel infinito: (1/r, angulo) con anillos verdes y espiras moradas; el radio tiene 3-5
    lobulos que tiemblan con el LFO. Cada golpe pesado empuja el viaje; el drop agranda todo."""
    p = nuevo("Tunel Subgrave")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    viaje = viaje + (0.35 + 1.8*q1 + 1.2*q7 + 1.5*q13)/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q4 = viaje;
    q5 = 3 + q16*2;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    d -= float2(0.1*sin(q15*0.7), 0.06*cos(q15*0.9));
    float a = atan2(d.y, d.x);
    float r = length(d)*(1.0 + 0.3*q10*sin(a*q5 + q11))/(1.0 + 0.8*q13) + 0.0001;
    float z = 0.28/r + q4;
    float anillo = pow(abs(sin(z*3.14159)), 14.0);
    float espira = pow(abs(sin(a*2.0 + z*1.2 + q15*2.0)), 20.0);
    float fondo = saturate(r*3.0 - 0.08);
    float3 c = """ + VERDE + """*anillo*(0.7 + 0.9*q1) + """ + MORADO + """*espira*1.1;
    c += """ + MORADO + """*0.25*saturate(1.0 - r*2.0)*(0.5 + q7);
    c *= fondo;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_radiactivo():
    """Feedback liquido: remolino per_pixel que tiembla con el wobble arrastra un trazo de
    espectro; el comp lo dobla en 6 pliegues espejo con el centro errante."""
    p = nuevo("Caleido Radiactivo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q15*0.3;
    q5 = 0.1*sin(q15*0.5);
    zoom = 1.02 + 0.05*q1 + 0.12*q13;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - time*1.4) + 0.08*q10*cos(ang*3 + q11);
    zoom = zoom + 0.05*sin(rad*12 - q11)*q12;
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = (0.22 + 0.1*value1*(0.5 + q1) + 0.05*sin(t*4 + q11))*q19;
    x = 0.5 + rr*cos(t + q15)*1.3*q18;
    y = 0.5 + rr*sin(t*2 + q15);
    k = 0.5 + 0.5*sin(t*3 + q15*2);
    r = 0.45*k + 0.5*(1 - k); g = k; b = 0.08*k + 0.85*(1 - k);
    a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.955 - 0.006);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5 - float2(q5, 0.0))*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*(0.3 + 0.6*q1);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def espirografo_inestable():
    """Dos hipotrocoides de razon no entera; el brazo (d) oscila con el wobble, asi que las
    curvas tiemblan y se deforman con los medios. Feedback con zoom: estelas que se abren."""
    p = nuevo("Espirografo Inestable")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.005 + 0.07*q1 + 0.1*q13;
    rot = 0.02*sin(time*0.25) + 0.03*q10;
    q4 = 3.6 + 1.4*sin(time*0.04);
    """
    for i in range(2):
        col = "r = 0.45; g = 1; b = 0.1;" if i == 0 else "r = 0.6; g = 0.1; b = 1;"
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{7 + i*4} + q15*{0.4 + i*0.3};
    k = q4 + {i*0.7};
    d = (k - 1)*(1.1 + 0.35*q10);
    s = (0.3 + 0.08*q1 + 0.1*q7)*{1.0 - i*0.2}*k/(k - 1 + abs(d));
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + px*q19*q18*1.2;
    y = 0.5 + py*q19;
    {col}
    a = 0.1 + 0.4*q1 + 0.15*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.015;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*(0.1 + 0.5*q1);
""" + final(1.0, 0.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_tembloroso():
    """Dos rejillas de lineas finas giradas un angulo pequeno que gobiernan los medios y el
    wobble, mas un juego de anillos: las franjas de moire vibran. El bombo comprime el paso."""
    p = nuevo("Moire Tembloroso")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = 0.08 + 0.05*sin(time*0.11) + 0.06*q10;
    q5 = 30 + 8*q1 + 12*q13;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float f = q5*clamp(texsize.y/600.0, 0.5, 1.0);
    float a1 = q15*0.3;
    float a2 = a1 + q4;
    float l1 = sin(dot(p, float2(cos(a1), sin(a1)))*f);
    float l2 = sin(dot(p, float2(cos(a2), sin(a2)))*f + q11*0.5);
    float an = sin(length(p - float2(0.15*sin(q15), 0.1*cos(q15*0.8)))*f*0.8 - q15*6.0);
    float m = l1*l2;
    float franja = smoothstep(0.2, 0.9, m);
    float fino = pow(abs(an), 18.0);
    float3 c = """ + VERDE + """*franja*(0.45 + 0.8*q1) + """ + MORADO + """*fino*(0.6 + 0.6*q7);
    c += float3(0.8, 1.0, 0.7)*fino*franja*q3*0.8;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def recursion_morada():
    """Dos poligonos de contorno fino (verde y morado) que giran en sentidos opuestos; el comp
    los repite en 5 copias anidadas con el tono alternado. El drop separa las capas de golpe."""
    p = nuevo("Recursion Morada")
    p.base.update(tex_wrap=0, decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.02 + 0.08*q1;
    q4 = 1.45 + 0.5*q1 + 0.6*q13;
    tw = tw + (0.15 + 0.5*q2)*dt/60*sign(sin(time*0.17) + 0.1);
    tw = tw - int(tw/62.83)*62.83;
    q5 = 0.3*sin(tw) + 0.12*q10;
    """
    p.figuras.append(Figura(lados=5, rad=0.4, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    sides = 3 + (q6 % 3);
    rad = 0.9 + 0.1*q1 + 0.06*q10;
    ang = q15*0.6;
    border_r = 0.45; border_g = 1; border_b = 0.1;
    border_a = 0.9;
    """))
    p.figuras.append(Figura(lados=4, rad=0.3, a=0.0, a2=0.0, borde_a=0.8, borde_grueso=False,
                            por_cuadro="""
    sides = 4 + q16*2;
    rad = 0.65 + 0.1*q3 - 0.08*q10;
    ang = -q15*0.9;
    border_r = 0.6; border_g = 0.1; border_b = 1;
    border_a = 0.7 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.88 - 0.012;
}"""
    nivel = """
    d = mul(m, d)*q4; w *= 0.85;
    u = 0.5 + d/float2(asp, 1.0);
    k = tex2D(sampler_main, u).xyz*saturate((0.5 - abs(u.x - 0.5))*25.0)*saturate((0.5 - abs(u.y - 0.5))*25.0);
    acc += {sw}*dot(k, float3(0.33, 0.33, 0.33))*w;"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float cs = cos(q5);
    float sn = sin(q5);
    float2x2 m = float2x2(cs, -sn, sn, cs);
    float3 acc = tex2D(sampler_main, uv).xyz;
    float w = 1.0;
    float2 u = uv;
    float3 k = acc;""" + "".join(nivel.format(sw=s) for s in (MORADO + "*1.6", VERDE, MORADO + "*1.6", VERDE,
                                                      MORADO + "*1.6")) + """
    float3 c = acc*0.9 + GetBlur1(uv)*(0.2 + 0.6*q1);
""" + final(1.2, 0.7) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def fusion_toxica():
    """Fluido viscoso: chispas de espectro (puntos) sembradas en un anillo que deforma el
    wobble; un remolino per_pixel con dos centros las derrite en vetas largas. El warp
    difunde un poco (blur) para que parezca un liquido espeso."""
    p = nuevo("Fusion Toxica")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 0.995 + 0.03*q1 + 0.08*q13;
    warp = 0;
    """
    p.pixel = """
    d1x = x - 0.5 - 0.2*sin(q15); d1y = y - 0.5 - 0.15*cos(q15*1.3);
    d1 = sqrt(d1x*d1x + d1y*d1y);
    rot = (0.04 + 0.05*q12)*sin(d1*9 - q11) + 0.02*q2*cos(ang*2);
    dx = 0.006*sin(y*7 + q11)*(0.5 + q12) + 0.002*q10;
    dy = 0.006*cos(x*6 - time*0.9)*(0.5 + q12) - 0.003*q7;
    """
    for i in range(2):
        col = "r = 0.4 + 0.5*u; g = 1 - 0.3*u; b = 0.1 + 0.3*u;" if i == 0 else \
              "r = 0.55; g = 0.1 + 0.4*q3; b = 1;"
        p.olas.append(Ola(samples=320, espectro=True, puntos=True, grueso=True, aditiva=True,
                          smoothing=0.2, por_punto=f"""
    t = sample*6.2832;
    u = sample;
    rr = (0.18 + {i*0.12} + 0.12*value1 + 0.05*q10*sin(t*4 + q11))*q19;
    x = 0.5 + rr*cos(t*{1 + i} + q15*{1 - 2*i})*1.4*q18;
    y = 0.5 + rr*sin(t*{1 + i} + q15*{1 - 2*i});
    {col}
    a = 0.35 + 0.5*q1 + 0.2*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.7 + GetBlur1(uv)*0.3;
    ret = c*0.975 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c + GetBlur2(uv)*0.4*(0.5 + q1);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def pliegue_fractal():
    """Fractal de pliegues (p = abs(p)/dot(p,p) - c, 6 iteraciones desenrolladas). La
    constante c recorre una orbita lenta y el wobble la hace temblar; el drop agranda la escala."""
    p = nuevo("Pliegue Fractal")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = 0.55 + 0.12*sin(q15*0.7) + 0.05*q10;
    q5 = 0.45 + 0.1*cos(q15*0.5) + 0.04*q10;
    """
    it = """
    p = abs(p)/max(dot(p, p), 0.02) - cc;
    e = exp(-6.0*abs(length(p) - 0.8));
    acc += e; acc2 += e*e*e;"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*(1.7/(1.0 + 0.8*q13 + 0.12*q7));
    float cs = cos(q15*0.2);
    float sn = sin(q15*0.2);
    p = float2(p.x*cs - p.y*sn, p.x*sn + p.y*cs);
    float2 cc = float2(q4, q5);
    float acc = 0.0;
    float acc2 = 0.0;
    float e = 0.0;""" + it * 6 + """
    float3 c = """ + MORADO + """*acc*0.2*(0.7 + 0.4*q7) + """ + VERDE + """*acc2*0.6*(0.5 + 0.9*q1);
    c += float3(0.6, 1.0, 0.4)*acc2*0.12*q3;
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.2) + "\n}"
    return p


PRESETS = [plasma_corrosivo, tunel_subgrave, caleido_radiactivo, espirografo_inestable,
           moire_tembloroso, recursion_morada, fusion_toxica, pliegue_fractal]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
