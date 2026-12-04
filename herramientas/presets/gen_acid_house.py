"""Genera los presets projectK de Acid House (acid house, acid techno, la linea del TB-303).

Uso: python gen_acid_house.py   -> regenera todo en presets_projectK/Acid House

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto, ni simbolos reconocibles. El genero se nota solo en:
- la paleta: verde acido, amarillo "smiley", negro profundo y magenta;
- el caracter del movimiento: la linea 303 chirriante. Los medios-agudos hacen de "resonancia"
  del filtro: no mueven las cosas de forma rigida sino que las deforman como goma, con un
  resorte amortiguado que se pasa de largo y rebota (deformaciones elasticas que se retuercen);
- la respuesta al ritmo: el bombo en negras (q1) da el pulso de escala/zoom/brillo, los medios
  (q2) giran y tuercen, los agudos (q3) dan chispa fina; q10 es la resonancia (medios+agudos,
  caida lenta) y q11 / q12 la posicion y velocidad del resorte elastico que esa resonancia jala.

Las 8 tecnicas (una por preset, todas distintas):
  1. Goma Resonante      - hoja de goma: feedback con ondas radiales per_pixel cuya amplitud es el
                           resorte; un trazo de espectro grueso se estira y deja estela verde/magenta.
  2. Barrido de Filtro   - plasma procedural en comp: una banda resonante (pico estrecho) barre los
                           valores del campo como un filtro; curvas de nivel finas amarillas/verdes.
  3. Espiral Chirriante  - espiral logaritmica de feedback (zoom+giro per_pixel) alimentada por
                           chispas de espectro; los medios cambian el sentido con rebote.
  4. Caleido de Acido    - lissajous que se retuerce con el resorte, doblado en 6 pliegues espejo
                           con centro que deambula.
  5. Moire Elastico      - dos rejillas de anillos cuyos centros cuelgan del resorte: interferencia
                           negro/verde con franjas magenta.
  6. Tunel Gelatina      - tunel procedural (1/r, angulo) con paredes que tiemblan como gelatina;
                           franjas amarillo/negro que avanzan con el bombo.
  7. Marmol Acido        - flujo de dominio (senos anidados) en el warp: veteado liquido que
                           se arrastra y se vuelve a doblar (marmoleado), zonas grandes de color.
  8. Espirografo Squelch - hipotrocoide cuya razon la modula la resonancia: el trazo se enrosca y
                           se desenrosca como el barrido del filtro; puntos finos con estela.

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas
un circulo de radio R va con R*q19 en los dos ejes; q18 estira en x lo que debe llenar lo ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

GENERO = "Acid House"
CARPETA = os.path.join(RAIZ, "presets_projectK", GENERO)
DOSPI = 6.2832

# Paleta acid: verde acido, amarillo smiley, magenta (el negro es el fondo).
VERDE = "float3(0.45, 1.0, 0.05)"
AMARILLO = "float3(1.0, 0.88, 0.05)"
MAGENTA = "float3(1.0, 0.05, 0.7)"


def ritmo(kb=0.80, km=0.86, kt=0.76, refr=0.18, umbral=1.22):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por fps);
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe;
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho;
    q10 resonancia (medios+agudos, caida lenta);
    q11 posicion del resorte elastico (rebota, se pasa de largo), q12 su velocidad;
    q5 fase que avanza mas rapido con la energia (acotada).
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    vr = max(vr*pow(0.94, dt), min((em + et)*1.5, 1.3));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt; q10 = vr;
    q6 = cuenta; q7 = vg;
    obj = 0.35*sin(time*0.7) + 0.2*sin(time*1.9) + 1.1*q2 + 0.8*q3 - 0.5*q1;
    vel = vel*pow(0.9, dt) + (obj - el)*0.09*dt;
    el = el + vel*dt;
    el = min(max(el, -1.6), 1.6);
    q11 = el; q12 = vel;
    fase = fase + (0.008 + 0.03*q1 + 0.02*q10)*dt;
    fase = fase - int(fase/{DOSPI*10})*{DOSPI*10};
    q5 = fase;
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
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.2);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def goma_resonante():
    """Hoja de goma: la imagen previa se estira con ondas radiales per_pixel cuya amplitud es el
    resorte (rebota tras cada chirrido). Un trazo de espectro en anillo se deforma y deja estela."""
    p = nuevo("Goma Resonante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.02 + 0.06*q1;
    rot = 0.01*sin(time*0.2) + 0.03*q12;
    """
    p.pixel = """
    zoom = zoom + (0.02 + 0.05*abs(q11))*sin(rad*10 - time*2.5 + q11*3);
    rot = rot + 0.04*q11*sin(ang*3 + rad*6);
    """
    for i, (cr, cg, cb) in enumerate(((0.45, 1.0, 0.05), (1.0, 0.05, 0.7))):
        p.olas.append(Ola(samples=400, espectro=(i == 0), grueso=True, aditiva=True,
                          smoothing=0.4, por_punto=f"""
    t = sample*6.2832;
    rr = (0.26 + {i*0.12} + 0.08*q1 + 0.06*value1 + 0.07*q11*sin(t*{3 + i*2} + q5*2))*q19;
    x = 0.5 + rr*cos(t + q5*{1 - 2*i})*q18*1.1;
    y = 0.5 + rr*sin(t + q5*{1 - 2*i});
    r = {cr}; g = {cg}; b = {cb};
    a = 0.6 + 0.4*q10;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.965, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*float3(0.35, 0.4, 0.2)*(0.5 + q1);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def barrido_filtro():
    """Plasma procedural: la resonancia hace que una banda estrecha (pico del filtro) barra los
    valores del campo; las curvas de nivel finas y la banda brillante se deslizan con el resorte."""
    p = nuevo("Barrido de Filtro")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pl = pl + (0.006 + 0.02*q1 + 0.012*q10)*dt;
    {acota("pl", DOSPI*10)}
    q4 = pl;
    q13 = 1.2*sin(time*0.37) + 1.6*q11;
    q14 = 6.0 + 18.0*q10;
    """
    p.comp = f"""shader_body
{{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4*2.0) + sin(d.y*7.0 - q4*1.3 + q11)
            + sin(length(d - float2(0.3*sin(q4), 0.2*cos(q4*0.7)))*11.0 - q4*3.0)
            + sin((d.x - d.y)*4.0 + q4);
    float lin = pow(abs(sin(v*3.0)), 14.0);
    float pico = exp(-abs(v - q13)*q14);
    float3 c = {VERDE}*lin*(0.35 + 0.5*q2);
    c += {AMARILLO}*pico*(0.6 + 0.6*q10);
    c += {MAGENTA}*pow(abs(sin(v*6.0 + q4)), 40.0)*(0.2 + 0.8*q3);
    c += tex2D(sampler_main, uv).xyz*0.45;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def espiral_chirriante():
    """Espiral logaritmica de feedback: zoom hacia afuera + giro que depende del radio; chispas de
    espectro sembradas en el centro se enroscan. El sentido del giro lo jala el resorte."""
    p = nuevo("Espiral Chirriante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.025 + 0.06*q1;
    q13 = 0.05 + 0.06*q11;
    """
    p.pixel = """
    rot = q13*(1.2 - rad) + 0.02*sin(ang*5 + time)*q10;
    zoom = zoom + 0.02*sin(rad*8 - time*3)*q11;
    """
    p.olas.append(Ola(samples=256, espectro=True, puntos=True, grueso=True, aditiva=True,
                      smoothing=0.0, por_punto="""
    t = sample*6.2832*3 + q5*2;
    rr = (0.04 + 0.3*sample + 0.05*value1*(0.5 + q3))*q19;
    x = 0.5 + rr*cos(t)*q18;
    y = 0.5 + rr*sin(t);
    k = sample*3 + q6*0.5;
    s = k - int(k/3)*3;
    r = if(below(s, 1), 0.45, 1); g = if(below(s, 2), 1, 0.05); b = if(below(s, 2), 0.05, 0.7);
    a = 0.25 + 0.25*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*(0.15 + 0.4*q1);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def caleido_acido():
    """Lissajous que se retuerce con el resorte, con feedback liquido; el comp lo dobla en
    6 pliegues espejo con un centro que deambula."""
    p = nuevo("Caleido de Acido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.02 + 0.05*q1;
    q13 = q5*0.2 + 0.3*q11;
    q14 = 0.1*sin(time*0.23);
    q15 = 0.07*cos(time*0.29);
    """
    p.pixel = """
    rot = 0.05*sin(rad*8 - time*1.5)*(0.4 + abs(q11));
    dx = 0.005*sin(y*10 + time);
    """
    p.olas.append(Ola(samples=400, grueso=True, aditiva=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    u = sin(t*3 + q5 + q11*sin(t*5));
    w = sin(t*2 - q5*0.7) + 0.3*q11*cos(t*7 + q5);
    x = 0.5 + u*(0.28 + 0.06*q1)*q19*q18;
    y = 0.5 + w*(0.2 + 0.05*q1)*q19 + 0.03*value1;
    s = 0.5 + 0.5*sin(t*2 + q5*3);
    r = 0.45 + 0.55*s; g = 1 - 0.12*s; b = 0.05;
    a = 0.8;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = (0.12 + 0.05*value1 + 0.04*q11)*q19;
    x = 0.5 + rr*cos(t*2 - q5)*q18;
    y = 0.5 + rr*sin(t*3 + q5);
    r = 1; g = 0.05; b = 0.7;
    a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q14, q15);
    float r = length(d);
    float a = atan2(d.y, d.x) + q13;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz;
    c += GetBlur1(u)*(0.3 + 0.6*q1);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_elastico():
    """Dos rejillas de anillos concentricos cuyos centros cuelgan del resorte: al chirriar se
    separan y rebotan, la interferencia barre franjas. Negro/verde con lineas magenta."""
    p = nuevo("Moire Elastico")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.03 + 0.15*q1)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    q13 = 0.12*sin(time*0.21) + 0.12*q11;
    q14 = 0.08*cos(time*0.17) - 0.06*q11;
    q15 = 45.0 + 12.0*q1;
    """
    p.comp = f"""shader_body
{{
    float2 d = (uv - 0.5)/aspect.yx;
    float f = q15*clamp(texsize.y/600.0, 0.5, 1.0);
    float d1 = length(d - float2(q13, q14));
    float d2 = length(d + float2(q13, q14));
    float g1 = sin(d1*f - q4);
    float g2 = sin(d2*f*1.04 + q4*0.8);
    float m = saturate(g1*g2);
    float fino = pow(abs(sin((d1 - d2)*f*0.5 + q4*0.3)), 30.0);
    float3 c = {VERDE}*m*(0.45 + 0.5*q1);
    c += {MAGENTA}*fino*(0.3 + 0.7*q10);
    c += {AMARILLO}*pow(m, 8.0)*q3*0.6;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def tunel_gelatina():
    """Tunel infinito procedural: el radio de las paredes tiembla con el resorte (gelatina que
    se retuerce); franjas amarillo/negro que avanzan con el bombo y rayas verdes en espiral."""
    p = nuevo("Tunel Gelatina")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    vj = vj + (0.4 + 2.5*q1)/max(fps, 15);
    vj = vj - int(vj/40)*40;
    q4 = vj;
    q13 = 0.1*sin(time*0.3);
    q14 = 0.06*cos(time*0.23);
    """
    p.comp = f"""shader_body
{{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q14);
    float a = atan2(d.y, d.x);
    float r = length(d)*(1.0 + 0.25*q11*sin(a*3.0 + q5*2.0) + 0.1*q10*sin(a*7.0 - q5*3.0)) + 0.0001;
    float z = 0.22/r + q4;
    float aa = a + z*0.4 + q5*0.3;
    float banda = smoothstep(0.1, 0.4, sin(z*6.2832));
    float espir = pow(abs(sin(aa*3.0 + z*2.0)), 20.0);
    float lejos = saturate(r*3.5 - 0.08);
    float3 c = {AMARILLO}*banda*0.55*lejos;
    c += {VERDE}*espir*(0.5 + 0.7*q2)*lejos;
    c += {MAGENTA}*pow(abs(sin(aa*7.0)), 60.0)*q3*lejos;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def marmol_acido():
    """Flujo de dominio (senos anidados) en el warp: la imagen previa se arrastra por un
    campo que se dobla con el resorte (marmoleado liquido). Se reinyecta color en franjas."""
    p = nuevo("Marmol Acido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.002 + 0.006*q1 + 0.004*q10)*dt;
    {acota("fl", 100)}
    q4 = fl;
    q13 = 0.004 + 0.006*abs(q11) + 0.004*q1;
    """
    p.warp = f"""shader_body
{{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = float2(sin(d.y*4.0 + q4*6.0 + sin(d.x*3.0 - q5)), cos(d.x*3.5 - q4*5.0 + sin(d.y*5.0 + q5*0.7)));
    float2 w2 = float2(sin(d.y*9.0 - q5*1.3 + w.x*2.0), cos(d.x*8.0 + q5 + w.y*2.0));
    float2 u = uv + (w + w2*(0.4 + 0.4*q11))*q13*0.5;
    float3 c = tex2D(sampler_main, u).xyz;
    float v = sin(d.x*5.0 + q5*2.0 + w.x*2.5) + sin(d.y*6.0 - q5*1.5 + w.y*2.5);
    float s = frac(v*0.25 + q5*0.15);
    float3 pal = lerp({VERDE}, {AMARILLO}, smoothstep(0.35, 0.5, s));
    pal = lerp(pal, {MAGENTA}, smoothstep(0.7, 0.85, s));
    float sem = pow(abs(sin(v*1.5 + q5*2.0)), 60.0)*(0.25 + 0.6*q1 + 0.3*q10);
    ret = saturate(max(c*0.975 - 0.008, pal*sem));
}}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*0.2*q1;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def espirografo_squelch():
    """Hipotrocoide cuya razon la jala el resorte: con cada chirrido el trazo se enrosca y se
    desenrosca como el barrido del filtro. Puntos finos con estela que gira lento."""
    p = nuevo("Espirografo Squelch")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 0.995 + 0.04*q1;
    rot = 0.006 + 0.02*q2;
    q13 = 3.4 + 0.6*sin(time*0.07) + 0.5*q11;
    """
    for i in range(2):
        col = ("r = 0.45; g = 1; b = 0.05;", "r = 1; g = 0.05; b = 0.7;")[i]
        p.olas.append(Ola(samples=512, puntos=(i == 1), grueso=(i == 0), aditiva=True,
                          smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{9 + i*4} + q5*{0.4 + i*0.3};
    k = q13 + {i*0.7};
    d = (k - 1)*1.2;
    s = (0.42 + 0.08*q1)*{1.0 - i*0.25}*k/(k - 1 + d);
    px = s*((k - 1)/k*cos(t) + d/k*cos((k - 1)*t));
    py = s*((k - 1)/k*sin(t) - d/k*sin((k - 1)*t));
    x = 0.5 + px*(1 + 0.12*value1)*q19*q18;
    y = 0.5 + py*(1 + 0.12*value1)*q19;
    {col}
    a = 0.1 + 0.18*q1 + 0.25*q3*{i};
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*(0.15 + 0.4*q1);
""" + final(1.4) + "\n}"
    return p


PRESETS = [goma_resonante, barrido_filtro, espiral_chirriante, caleido_acido,
           moire_elastico, tunel_gelatina, marmol_acido, espirografo_squelch]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    pref = f"projectK - {GENERO} - "
    for f in os.listdir(CARPETA):
        if f.startswith(pref) and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for hacer in PRESETS:
        print(hacer().guardar(CARPETA))


if __name__ == "__main__":
    main()
