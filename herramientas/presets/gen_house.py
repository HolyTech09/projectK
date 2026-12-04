"""Genera los presets projectK de House (house clasico, deep house, tech house, garage).

Uso: python gen_house.py   -> regenera todo en presets_projectK/House

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: azul electrico, rosa y blanco calido;
- el caracter del movimiento: cuatro al piso constante (~124 BPM), un pulso regular en cada
  golpe y ondas que se expanden desde el centro;
- la respuesta al ritmo: graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma;
  agudos (q3) -> destello fino; ademas q11 marca el contratiempo (el hi-hat abierto entre bombo
  y bombo), estimado con la fase dentro del golpe.

Las 8 tecnicas:
  1. Ondas Expansivas      - anillo sembrado en el centro en cada bombo; el feedback con zoom > 1
                             lo empuja hacia afuera: ondas concentricas que se expanden.
  2. Plasma Cuatro         - plasma procedural en el shader comp (suma de senos) con lineas de
                             nivel finas; cada golpe empuja la fase y aviva el color.
  3. Caleidoscopio Nocturno - feedback liquido torcido per_pixel, doblado en 6 pliegues espejo
                             con centro que deambula.
  4. Moire de Rejillas     - dos rejillas de franjas rectas que se cruzan (los medios cambian el
                             angulo entre ellas); una tercera, fina, chispea en el contratiempo.
  5. Espirografo Calido    - dos epitrocoides de razon no entera con estela, en espejo vertical.
  6. Tunel Cuadrado        - tunel infinito con metrica de caja (max |x|,|y|) en el comp: el viaje
                             da un salto en cada golpe y el giro sigue a los medios.
  7. Remolino Liquido      - nube de puntos arrastrada por un campo de remolinos per_pixel, rampa
                             azul -> rosa -> blanco calido segun la intensidad.
  8. Fractal Cuatro        - sistema de funciones iteradas en el warp: cada cuadro la imagen se
                             vuelve 4 copias suyas a la mitad y giradas (alfombra que respira).

Sincronia comun (ver ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida
normalizada por fps), q6 cuenta de golpes 0..3 (compas), q7 envolvente del ultimo golpe,
q10 fase dentro del golpe (0..1.5), q11 pulso de contratiempo, q5 fase que avanza con la energia,
q12 cuenta 0..15.
Aspecto (como en Salsa): en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x
se escala por q8 e y por q9; q18 factor de ancho. En shaders el aspecto sale de texsize.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "House")
GENERO = "House"
DOSPI = 6.2832

# Paleta: 0 azul electrico, 1 rosa, 2 blanco calido.
AZUL = (0.12, 0.42, 1.0)
ROSA = (1.0, 0.25, 0.68)
CALIDO = (1.0, 0.86, 0.66)
PALETA = [AZUL, ROSA, CALIDO]


def ritmo(kb=0.80, km=0.86, kt=0.72):
    """Bloque per_frame comun (house: caidas cortas, golpe regular en negras)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*1.18))*above(time, tg + 0.28);
    iv = if(below(iv, 0.1), 0.484, iv);
    lapso = time - tg;
    iv = if(golpe*above(lapso, 0.3)*below(lapso, 0.9), iv*0.8 + lapso*0.2, iv);
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    ph = min((time - tg)/iv, 1.5);
    hat = exp(-sqr((ph - 0.5)*7));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta % 4; q12 = cuenta % 16; q7 = vg;
    q10 = ph; q11 = hat*(0.3 + min(vt, 1));
    fase = fase + (0.01 + 0.03*vb + 0.012*vm)*dt;
    fase = fase - int(fase/62.832)*62.832;
    q5 = fase;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def color(prefijo, indice):
    """Asigna {prefijo}r/g/b segun indice 0..2 de la paleta (expresion)."""
    c = f"({indice})"
    out = []
    for k, nom in enumerate("rgb"):
        partes = [f"equal({c},{i})*{PALETA[i][k]}" for i in range(3)]
        out.append(f"{prefijo}{nom} = " + " + ".join(partes) + ";")
    return " ".join(out)


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def ondas_expansivas():
    """Un anillo se siembra en el centro con cada bombo (radio y brillo con q7); el feedback con
    zoom > 1 lo empuja hacia afuera y cada golpe deja una onda concentrica que se expande.
    El color alterna azul / rosa / azul / calido en el compas; el contratiempo pone chispas."""
    p = nuevo("Ondas Expansivas")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.035 + 0.05*q1;
    rot = 0.004*sin(time*0.21);
    q4 = if(equal(q6, 3), 2, q6 % 2);
    """
    p.pixel = """
    rot = rot + 0.004*sin(ang*4 + q5)*(0.3 + q2);
    zoom = zoom + 0.008*sin(rad*18 - time*3);
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.04*q7 + 0.012*value1;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    """ + color("", "q4") + """
    a = 0.12 + 0.88*q7*q7*q7;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, smoothing=0.0, por_punto="""
    t = sample*6.2832 + q5;
    rr = 0.12 + 0.06*sin(t*5 + q5*2) + 0.03*value2;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.86; b = 0.66;
    a = 0.1 + 0.9*q11;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.97) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*float3(0.1, 0.12, 0.2);
""" + final(1.8) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def plasma_cuatro():
    """Plasma de senos en el comp, mapeado a la paleta azul / rosa / calido; lineas de nivel
    finas encima. El bombo empuja la fase (q5) y aviva el brillo; los medios giran el plano."""
    p = nuevo("Plasma Cuatro")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    gi = gi + (0.003 + 0.02*q2)*dt;
    gi = gi - int(gi/62.832)*62.832;
    q4 = gi;
    q13 = 2.2 + 0.5*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float cg = cos(q4*0.3);
    float sg = sin(q4*0.3);
    p = float2(cg*p.x - sg*p.y, sg*p.x + cg*p.y)*q13;
    float v = sin(p.x*3.0 + q5) + sin(p.y*2.6 - q5*0.8) + sin((p.x - p.y)*2.2 + q5*0.6)
            + sin(length(p)*4.0 - q5*1.5);
    float s = 0.5 + 0.5*sin(v*1.4);
    float3 azul = float3(0.12, 0.42, 1.0);
    float3 rosa = float3(1.0, 0.25, 0.68);
    float3 cal = float3(1.0, 0.86, 0.66);
    float3 col = lerp(azul, rosa, s);
    float lin = pow(abs(sin(v*3.0)), 30.0);
    float3 c = col*(0.18 + 0.25*s*s)*(0.7 + 0.6*q1) + cal*lin*(0.35 + 0.6*q11 + 0.3*q3);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_nocturno():
    """Feedback liquido: remolino per_pixel que tuerce un trazo fino del espectro; el comp lo
    dobla en 6 pliegues espejo con el centro deambulando. El bombo abre el zoom."""
    p = nuevo("Caleidoscopio Nocturno")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q5*0.12;
    q13 = 0.1*sin(q5*0.29) + 0.04*sin(time*0.21);
    q14 = 0.07*cos(q5*0.23) + 0.03*cos(time*0.17);
    zoom = 1.025 + 0.06*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - time*1.5) + 0.06*q2*cos(ang*3 + time);
    zoom = zoom + 0.04*sin(rad*12 - time*2.5)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.1*value1*(0.5 + q1) + 0.08*sin(t*3 + q5*2);
    x = 0.5 + rr*cos(t + q5)*q19*1.7*q18;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    sel = (q6 + int(sample*3)) % 3;
    """ + color("", "sel") + """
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
    float2 d = uv - 0.5 - float2(q13, q14);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p + float2(q13, q14)*0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*(0.2 + 0.5*q1);
    c += float3(1.0, 0.86, 0.66)*GetBlur2(u)*0.3*q11;
""" + final(1.35) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def moire_rejillas():
    """Dos rejillas de franjas rectas (azul y rosa) que se cruzan; el angulo entre ellas sigue a
    los medios y el bombo comprime la frecuencia. Una tercera rejilla fina, blanca calida,
    se enciende en el contratiempo (hi-hat). Algo de feedback suaviza."""
    p = nuevo("Moire de Rejillas")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    an = an + (0.002 + 0.015*q2)*dt;
    an = an - int(an/62.832)*62.832;
    q4 = an;
    q13 = 30 + 8*q1;
    q14 = 0.12 + 0.1*sin(time*0.13);
    dr = dr + (0.3 + 1.5*q1)/max(fps, 15);
    dr = dr - int(dr/62.832)*62.832;
    q15 = dr;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float esc = clamp(texsize.y/600.0, 0.5, 1.0);
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float a1 = q4*0.2;
    float a2 = a1 + q14 + 0.04*sin(q5);
    float f = q13*esc;
    float s1 = sin(dot(p, float2(cos(a1), sin(a1)))*f + q15);
    float s2 = sin(dot(p, float2(cos(a2), sin(a2)))*f*1.04 - q15*0.7);
    float l1 = pow(abs(s1), 6.0);
    float l2 = pow(abs(s2), 6.0);
    float s3 = sin(dot(p, float2(-sin(a1), cos(a1)))*f*2.3 + q5*2.0);
    float l3 = pow(abs(s3), 20.0);
    float vin = saturate(1.3 - length(p)*0.9);
    float3 c = float3(0.12, 0.42, 1.0)*l1*0.55 + float3(1.0, 0.25, 0.68)*l2*0.55;
    c += float3(1.0, 0.86, 0.66)*l1*l2*(0.4 + 0.8*q1);
    c += float3(1.0, 0.86, 0.66)*l3*0.5*q11;
    c = c*vin*(0.7 + 0.5*q1) + tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def espirografo_calido():
    """Dos epitrocoides de razon no entera dibujados con estela; un espejo vertical en el comp
    los vuelve simetricos. El bombo agranda el trazo, los medios lo tuercen."""
    p = nuevo("Espirografo Calido")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0 + 0.035*q1;
    rot = 0.02*sin(time*0.27) + 0.03*q2;
    q4 = 2.6 + 1.3*sin(time*0.045);
    """
    p.pixel = """
    rot = rot + 0.02*sin(rad*6 - time*1.1)*(0.5 + q2);
    """
    for i in range(2):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{6 + i*3} + q5*{0.35 + i*0.2};
    k = q4 + {i*0.7};
    d = (k + 1)*(0.85 + 0.25*sin(q5*0.3 + {i}));
    px = (k + 1)*cos(t) - d*cos((k + 1)*t);
    py = (k + 1)*sin(t) - d*sin((k + 1)*t);
    s = (0.2 + 0.05*q1)/(k + 1)*{1.0 - i*0.15};
    x = 0.5 + px*s*q19*(1 + 0.12*value1)*1.2*q18 + 0.05*sin(q5*0.4);
    y = 0.5 + py*s*q19*(1 + 0.12*value1);
    sel = (q6 + {i}) % 3;
    {color("", "sel")}
    a = 0.1 + 0.25*q1 + 0.12*q11;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.007;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(uv.x, 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.3, 0.25, 0.35);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def tunel_cuadrado():
    """Tunel infinito con metrica de caja (max |x|,|y|) en el comp: marcos concentricos que
    vienen hacia el espectador. El viaje da un salto en cada bombo (q7), el giro sigue a los
    medios y las aristas diagonales chispean en el contratiempo."""
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    viaje = viaje + (0.35 + 2.6*q7*q7 + 0.6*q1)/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q4 = viaje;
    gi = gi + (0.002 + 0.02*q2)*dt*sign(sin(time*0.07) + 0.01);
    gi = gi - int(gi/62.832)*62.832;
    q13 = gi;
    q14 = 0.08*sin(time*0.23); q15 = 0.05*cos(time*0.19);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5 - float2(q14, q15))*float2(asp, 1.0);
    float cg = cos(q13*0.5);
    float sg = sin(q13*0.5);
    d = float2(cg*d.x - sg*d.y, sg*d.x + cg*d.y);
    float r = max(abs(d.x), abs(d.y)) + 0.0001;
    float z = 0.18/r + q4;
    float marco = pow(abs(sin(z*3.14159)), 16.0);
    float diag = pow(saturate(1.0 - abs(abs(d.x) - abs(d.y))*30.0), 2.0);
    float t = frac(z*0.25);
    float3 col = lerp(float3(0.12, 0.42, 1.0), float3(1.0, 0.25, 0.68), smoothstep(0.3, 0.7, abs(t*2.0 - 1.0)));
    float niebla = saturate(r*3.5);
    float3 c = col*marco*niebla*(0.6 + 0.7*q1);
    c += float3(1.0, 0.86, 0.66)*diag*niebla*(0.15 + 0.7*q11)*marco;
    c += col*0.06*niebla;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def remolino_liquido():
    """Nube de puntos que orbita y se arrastra por un campo de remolinos per_pixel (senos
    cruzados); el bombo acelera el flujo. El comp pinta por intensidad: azul -> rosa ->
    blanco calido solo en los picos."""
    p = nuevo("Remolino Liquido")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + """
    fl = fl + (0.006 + 0.03*q2 + 0.02*q1)*dt;
    fl = fl - int(fl/62.832)*62.832;
    q4 = fl;
    q13 = 1 + 2.2*min(q1, 1);
    zoom = 1.0 + 0.025*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*8 + q4*1.3) + 0.003*sin(rad*12 - q4*2))*q13;
    dy = (0.005*cos(x*7 - q4) + 0.003*cos(ang*3 + q4))*q13;
    rot = 0.02*sin(rad*5 - q4)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, puntos=True, smoothing=0.0, por_punto="""
    n = sample*240;
    an = n*2.39996 + q5*0.8;
    u = n/240;
    rr = 0.03 + 0.42*sqrt(u)*(0.85 + 0.3*q7) + 0.02*value1;
    x = 0.5 + rr*cos(an)*q19*1.5*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 1; b = 1;
    a = 0.3 + 0.5*q1 + 0.3*q11*u;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.05;
    ret = saturate(c)*0.965 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.33, 0.34, 0.33))*2.6);
    float3 azul = float3(0.12, 0.42, 1.0);
    float3 rosa = float3(1.0, 0.25, 0.68);
    float3 cal = float3(1.0, 0.86, 0.66);
    float3 rampa = lerp(azul*l*2.0, rosa, saturate(l*2.0 - 0.6));
    rampa = lerp(rampa, cal, saturate(l*3.0 - 2.2));
    float banda = pow(abs(sin(l*10.0 - q5*2.0)), 10.0);
    c = rampa*0.8 + azul*banda*l*0.4;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def fractal_cuatro():
    """Sistema de funciones iteradas en el warp: cada cuadro la imagen previa se convierte en
    cuatro copias suyas a la mitad, giradas y repartidas en cruz (cuatro al piso). Un anillo
    sembrado en el centro alimenta el atractor; el bombo separa las copias, los medios las
    giran."""
    p = nuevo("Fractal Cuatro")
    p.base.update(decay=1.0, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + """
    gi = gi + (0.003 + 0.025*q2)*dt;
    gi = gi - int(gi/62.832)*62.832;
    q4 = gi;
    q13 = 0.26 + 0.06*q1;
    q14 = 0.3*sin(gi*0.5);
    q15 = if(equal(q6, 3), 2, q6 % 2);
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q7 + 0.03*value1 + 0.03*sin(t*4 + q5);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    """ + color("", "q15") + """
    a = 0.5 + 0.5*q7;
    """))
    copia = """
    float2 o{k} = float2(cos(q4*0.2 + {ang}), sin(q4*0.2 + {ang}))*q13;
    float2 x{k} = d - o{k};
    x{k} = float2(cg*x{k}.x + sg*x{k}.y, -sg*x{k}.x + cg*x{k}.y)*1.85;
    float2 u{k} = 0.5 + x{k}/float2(asp, 1.0);
    float m{k} = step(abs(u{k}.x - 0.5), 0.5)*step(abs(u{k}.y - 0.5), 0.5);
    c = max(c, tex2D(sampler_main, u{k}).xyz*m{k}{tinte});"""
    tintes = ["", "*float3(0.9, 0.95, 1.0)", "*float3(1.0, 0.9, 0.95)", "*float3(0.95, 0.9, 1.0)"]
    cuerpo = "".join(copia.format(k=k, ang=f"{k*1.5708:.4f}", tinte=tintes[k]) for k in range(4))
    p.warp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float cg = cos(q14);
    float sg = sin(q14);
    float3 c = float3(0.0, 0.0, 0.0);""" + cuerpo + """
    ret = c*0.985 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*float3(0.5, 0.5, 0.7) + GetBlur2(uv)*float3(0.3, 0.2, 0.4)*(0.5 + q1);
""" + final(2.0) + "\n}"
    return p


PRESETS = [ondas_expansivas, plasma_cuatro, caleido_nocturno, moire_rejillas,
           espirografo_calido, tunel_cuadrado, remolino_liquido, fractal_cuatro]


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
