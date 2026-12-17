"""Genera los presets projectK de Samba (samba enredo, batucada, pagode, samba-reggae).

Uso: python gen_samba.py   -> regenera todo en presets_projectK/Samba

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
caleidoscopio, tuneles, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni banderas, ni texto. El genero se nota solo en:
- la paleta: verde y amarillo intensos, azul y magenta (nunca rombo verde-amarillo con circulo
  azul: se evita cualquier forma que recuerde un emblema);
- el caracter del movimiento: batucada = muchas capas de percusion a la vez, giro rapido y
  festivo, chispas densas;
- la respuesta al ritmo: el surdo marca cada 2 tiempos; q11 es una envolvente que solo se
  enciende en los golpes pares de bajo (el surdo de marcacion) y q12 es la "ginga", un sentido
  que se invierte cada dos golpes de surdo.

Sincronia comun (ver ritmo()):
- graves (q1)  -> pulso de escala/zoom y brillo;
- medios (q2)  -> giro y torsion (caixa, repinique);
- agudos (q3)  -> chispas y detalle fino (tamborim, agogo, chocalho);
- q6 cuenta golpes, q7 envolvente de cada golpe, q10 paridad, q11 surdo (cada 2), q12 ginga.

Las 8 tecnicas:
  1. Caleidoscopio de Batucada - tres trazos (una capa por banda) torcidos por un remolino
                                 per_pixel y doblados en 6/8 pliegues espejo que giran rapido.
  2. Enjambre de Chispas       - cuatro capas de puntos al azar (una por banda) arrastrados por un
                                 zoom radial que el surdo dispara: estelas de chispas densas.
  3. Latido en Dos Tiempos     - anillos emitidos en el centro y empujados por el feedback; el
                                 surdo enciende un anillo nuevo y cambia su color: trenes de ondas.
  4. Plasma de Carnaval        - plasma de cuatro senos en el comp con paleta de 4 colores y
                                 curvas de nivel brillantes; el bajo acelera las fases.
  5. Capas de Batuque          - cuatro harmonografos de razones distintas (polirritmo), cada uno
                                 atado a una banda y girando a su propia velocidad, con estela.
  6. Tunel Festivo             - tunel procedural (1/r, angulo) de celdas de colores torcidas; el
                                 surdo empuja el viaje y la ginga invierte la torsion.
  7. Moire Febril              - dos rejillas de lineas que giran en sentidos opuestos y se
                                 doblan; su producto forma franjas de batido (moire) con estela.
  8. Vertigo Recursivo         - poligonos anidados (5..7 lados) que giran alternando sentido;
                                 el feedback con zoom < 1 los repite hacia adentro sin fin.

Aspecto: en shaders se usa asp = texsize.x/texsize.y; en olas un circulo de radio R va con R*q19
en los dos ejes y q18 estira en x para llenar el formato ancho (como en gen_salsa).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Samba")
GENERO = "Samba"
DOSPI = 6.2832

# verde, amarillo, azul, magenta
PALETA = [(0.05, 0.9, 0.3), (1.0, 0.82, 0.0), (0.1, 0.3, 1.0), (1.0, 0.05, 0.65)]


def ritmo(kb=0.82, km=0.85, kt=0.72, refr=0.15, umbral=1.2):
    """Bloque per_frame comun. Ver docstring del modulo para el significado de las q."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    sur = golpe*equal(cuenta % 2, 0);
    vs = if(sur, 1, vs*pow(0.87, dt));
    gobj = if(equal(int(cuenta/4) % 2, 0), 1, -1);
    gin = gin + (gobj - gin)*min(0.12*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = cuenta % 2; q11 = vs; q12 = gin;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def color_eq(pref, idx):
    """Ecuacion: {pref}r/g/b = color de PALETA segun el indice entero 0..3 (expresion idx)."""
    c = f"({idx})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{PALETA[i][k]}" for i in range(4) if PALETA[i][k]]
        comps.append(" + ".join(partes) if partes else "0")
    return f"{pref}r = {comps[0]}; {pref}g = {comps[1]}; {pref}b = {comps[2]};"


def pal_hlsl(nombre, t):
    """HLSL: float3 {nombre} = rampa ciclica verde -> amarillo -> azul -> magenta -> verde."""
    g, y, b, m = [f"float3({c[0]}, {c[1]}, {c[2]})" for c in PALETA]
    return f"""    float {nombre}h = frac({t})*4.0;
    float3 {nombre} = lerp({g}, {y}, saturate({nombre}h));
    {nombre} = lerp({nombre}, {b}, saturate({nombre}h - 1.0));
    {nombre} = lerp({nombre}, {m}, saturate({nombre}h - 2.0));
    {nombre} = lerp({nombre}, {g}, saturate({nombre}h - 3.0));
"""


def final(ganancia=1.4, pulso=0.18):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q11*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def caleidoscopio():
    """Tres trazos (graves verde, medios amarillo, agudos magenta/azul) torcidos por un remolino
    per_pixel; el comp los dobla en 6 u 8 pliegues espejo que giran rapido."""
    p = nuevo("Caleidoscopio de Batucada")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gir = gir + (0.012 + 0.05*q2 + 0.04*q11)*dt;
    {acota("gir", DOSPI*10)}
    fa = fa + (0.01 + 0.03*q1 + 0.02*q3)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gir; q5 = fa;
    q13 = 6 + 2*(int(cuenta/8) % 2);
    zoom = 1.0;
    """
    p.pixel = """
    rot = 0.05*sin(rad*8 - q5*2)*(0.5 + q2) + 0.02*q12;
    zoom = 1.02 + 0.06*q11 + 0.02*q1 - 0.03*rad;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.16*sin(t*3 + q5) + 0.04*value1)*q19*(1 + 0.4*q1);
    y = 0.5 + (0.13*sin(t*2 - q5*1.3))*q19*(1 + 0.4*q1);
    r = 0.05; g = 0.9; b = 0.3; a = 0.4 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.04*sin(t*5 + q5*2)*(0.5 + q2) + 0.02*value2;
    x = 0.5 + rr*cos(t + q5*0.7)*q19;
    y = 0.5 + rr*sin(t + q5*0.7)*q19;
    r = 1; g = 0.75; b = 0; a = 0.8 + 0.2*min(q2, 1);
    """))
    p.olas.append(Ola(samples=160, espectro=True, puntos=True, aditiva=True, grueso=True,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.05 + sample*0.25 + value1*0.04;
    x = 0.5 + rr*cos(t*3 - q5)*q19;
    y = 0.5 + rr*sin(t*3 - q5)*q19;
    k = int(sample*2);
    r = if(k, 0.1, 1); g = if(k, 0.3, 0.05); b = if(k, 1, 0.65);
    a = 0.2 + 0.8*min(q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.94) - 0.006;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 6.28318/q13;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.25, 0.3, 0.2)*(0.6 + q1);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def enjambre():
    """Cuatro capas de puntos al azar (una por banda: graves verde, medios amarillo, agudos azul,
    surdo magenta); el feedback los arrastra hacia afuera con zoom radial y giro: estelas."""
    p = nuevo("Enjambre de Chispas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.01*q2 + 0.04*q1)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    cx = 0.5 + 0.12*sin(q4*0.7)*q8; cy = 0.5 + 0.08*cos(q4*0.5)*q9;
    q13 = cx; q14 = cy;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.08*q11 + 0.08*q1 + 0.03*rad;
    rot = (0.01 + 0.04*q2 + 0.05*q1)*q12;
    dx = 0.004*sin(y*10 + q4*3)*q1;
    dy = 0.004*cos(x*8 - q4*2)*q1;
    """
    capas = [("0.05", "0.9", "0.3", "0.14 + 0.86*min(q1, 1)"),
             ("1", "0.82", "0", "0.1 + 0.4*min(q2, 1) + 0.5*min(q1, 1)"),
             ("0.1", "0.3", "1", "0.05 + 0.45*min(q3, 1) + 0.5*min(q1, 1)"),
             ("1", "0.05", "0.65", "0.06 + 0.9*q11")]
    for i, (r, g, b, a) in enumerate(capas):
        p.olas.append(Ola(samples=260, aditiva=True, grueso=(i != 2), puntos=True, por_punto=f"""
    n = sample*260;
    u = n*0.61803 + q4*{0.9 + i*0.4} + {i*0.25};
    u = u - int(u);
    an = n*2.39996 + q4*{1.5 - i*0.8};
    rr = sqrt(u)*{0.2 + i*0.04};
    x = q13 + rr*cos(an)*q19*q18*1.3;
    y = q14 + rr*sin(an)*q19;
    r = {r}; g = {g}; b = {b}; a = {a};
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.84, 0.85, 0.86) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*float3(0.3, 0.35, 0.3)*(0.4 + 1.6*q1);
""" + final(1.7, 0.75) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def latido():
    """Anillos emitidos en el centro y empujados por el feedback (zoom > 1) con una onda radial
    que los riza; el surdo (cada 2 golpes) enciende un anillo grueso y cambia de color."""
    p = nuevo("Latido en Dos Tiempos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q13 = int(cuenta/2) % 4;
    q14 = (q13 + 2) % 4;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.05*q1 + 0.012*sin(rad*18 - q4*4)*(0.4 + q2);
    rot = 0.012*sin(ang*4 + q4*2)*(0.3 + q2) + 0.01*q12;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    rr = 0.07 + 0.02*q11 + 0.01*value1;
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19;
    {color_eq("", "q13")}
    a = 0.07 + 0.93*q11*q11;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    rr = 0.03 + 0.015*sin(t*6 + q4*3) + 0.01*value2;
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19;
    {color_eq("", "q14")}
    a = 0.05 + 0.7*q7*q7*(1 - q10*0.4);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, puntos=True, grueso=False, por_punto="""
    an = rand(1000)*0.0062832;
    rr = 0.06 + rand(1000)*0.0003;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.9; b = 0.3; a = min(q3*0.6, 0.6);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.968 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.25;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma():
    """Plasma de cuatro senos en el comp, girado por los medios, con la paleta de 4 colores y
    curvas de nivel brillantes; el bajo y el surdo aceleran las fases; agudos = chispas finas."""
    p = nuevo("Plasma de Carnaval")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt*q12;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.012 + 0.1*q1 + 0.08*q11)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q13 = time*0.03 - int(time*0.03);
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0)*3.0;
    float ca = cos(q4*0.4);
    float sa = sin(q4*0.4);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float v = sin(d.x*2.0 + q5) + sin(d.y*2.5 - q5*0.7) + sin((d.x + d.y)*1.7 + q4)
            + sin(length(d + float2(sin(q5*0.3), cos(q4*0.4)))*3.0 - q5);
""" + pal_hlsl("col", "v*0.15 + q13") + """
    float suave = 0.5 + 0.5*sin(v*3.0);
    float lin = pow(abs(sin(v*6.0)), 14.0);
    float2 n = uv*texsize.xy*texsize_noise_lq.zw + rand_frame.xy;
    float chispa = step(0.93, tex2D(sampler_noise_lq, n).x)*q3;
    float3 c = col*(0.12 + 0.35*suave*(0.6 + 0.6*q1) + 0.6*lin) + float3(1.0, 0.95, 0.7)*chispa*0.6;
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def capas():
    """Cuatro harmonografos (suma de dos senos por eje) de razones distintas: polirritmo de la
    bateria. Cada capa la mueve una banda y gira a su propia velocidad; feedback con estela."""
    p = nuevo("Capas de Batuque")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    g1 = g1 + (0.01 + 0.03*q1)*dt;
    g2 = g2 - (0.015 + 0.05*q2)*dt;
    g3 = g3 + (0.02 + 0.06*q3)*dt;
    g4 = g4 - (0.008 + 0.05*q11)*dt;
    {acota("g1", DOSPI*10)} {acota("g2", DOSPI*10)} {acota("g3", DOSPI*10)} {acota("g4", DOSPI*10)}
    q4 = g1; q5 = g2; q13 = g3; q14 = g4;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.995 + 0.03*q1 + 0.01*rad;
    rot = 0.015*q12;
    """
    capas = [("q4", "3", "2", "5", "4", "q1", "0.05", "0.9", "0.3"),
             ("q5", "2", "3", "7", "5", "q2", "1", "0.82", "0"),
             ("q13", "5", "4", "3", "7", "q3", "0.1", "0.3", "1"),
             ("q14", "4", "5", "2", "3", "q11", "1", "0.05", "0.65")]
    for i, (fase, a1, b1, a2, b2, env, r, g, b) in enumerate(capas):
        p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    px = 0.6*sin(t*{a1} + {fase}) + 0.4*sin(t*{a2} - {fase}*0.6);
    py = 0.6*sin(t*{b1} - {fase}*0.4) + 0.4*sin(t*{b2} + {fase});
    s = ({0.37 - i*0.03:.2f} + 0.06*min({env}, 1) + 0.01*value1);
    ca = cos({fase}*0.5); sa = sin({fase}*0.5);
    x = 0.5 + (px*ca - py*sa)*s*q19*q18*1.25;
    y = 0.5 + (px*sa + py*ca)*s*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.5*min({env}, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.935 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*0.4 + GetBlur2(uv)*0.2;
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def tunel():
    """Tunel procedural (1/r, angulo) de celdas de 4 colores con juntas oscuras, torcido; el bajo
    y el surdo empujan el viaje, la ginga invierte la torsion y los agudos prenden celdas."""
    p = nuevo("Tunel Festivo")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.008 + 0.03*q1 + 0.03*q11)*dt;
    {acota("via", 40)}
    tw = tw + (0.006 + 0.02*q2)*dt*q12;
    {acota("tw", DOSPI*10)}
    q4 = via; q5 = tw;
    q13 = 0.1*sin(time*0.31); q14 = 0.06*cos(time*0.23);
    q15 = int(cuenta/2)*0.25;
    q15 = q15 - int(q15);
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0) - float2(q13, q14);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q4;
    float aa = a*1.27324 + q5 + z*0.4;
    float2 cel = float2(floor(z*2.0), floor(aa));
    float2 f = float2(frac(z*2.0), frac(aa));
    float junta = smoothstep(0.0, 0.1, f.x)*smoothstep(0.0, 0.1, 1.0 - f.x)
                * smoothstep(0.0, 0.08, f.y)*smoothstep(0.0, 0.08, 1.0 - f.y);
    float idx = frac((cel.x + cel.y*3.0)*0.25);
""" + pal_hlsl("col", "idx + q15") + """
    float azar = frac(sin(dot(cel, float2(12.9898, 78.233)))*43758.5);
    float chispa = step(0.85, azar)*q3;
    float fondo = saturate(r*3.0 - 0.1);
    float3 c = col*junta*fondo*(0.4 + 0.5*q1 + 0.6*chispa);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def moire():
    """Dos rejillas de lineas (verde y azul) que giran en sentidos opuestos y se doblan con una
    onda radial; donde coinciden las crestas salen franjas de batido amarillas; estela suave."""
    p = nuevo("Moire Febril")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2 + 0.01*q11)*dt;
    {acota("gi", DOSPI*10)}
    on = on + (0.02 + 0.1*q1)*dt;
    {acota("on", DOSPI*20)}
    q4 = gi; q5 = on;
    q13 = 30 + 10*q1;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q13*clamp(texsize.y/600.0, 0.5, 1.0);
    float2 r1 = float2(cos(q4), sin(q4));
    float2 r2 = float2(cos(1.0 - q4*1.3), sin(1.0 - q4*1.3));
    float w = 0.06*sin(length(p)*8.0 - q5)*(0.5 + q2);
    float g1 = sin((dot(p, r1) + w)*fq);
    float g2 = sin((dot(p, r2) - w)*fq*1.07);
    float l1 = pow(abs(g1), 10.0);
    float l2 = pow(abs(g2), 10.0);
    float bat = smoothstep(0.3, 1.0, g1*g2);
    float3 c = float3(0.05, 0.9, 0.3)*l1*0.45 + float3(0.1, 0.3, 1.0)*l2*0.55
             + float3(1.0, 0.82, 0.0)*bat*(0.3 + 0.5*q1)
             + float3(1.0, 0.05, 0.65)*l1*l2*(0.3 + 1.2*q3);
    c += tex2D(sampler_main, uv).xyz*0.35;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def vertigo():
    """Poligonos anidados de contorno (5, 6 o 7 lados, nunca rombos) que giran alternando
    sentido; el feedback con zoom < 1 y giro los repite hacia adentro: recursion sin fin.
    El surdo hunde el zoom y cambia el numero de lados; los agudos prenden un anillo de puntos."""
    p = nuevo("Vertigo Recursivo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.015 + 0.05*q2 + 0.03*q11)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q13 = 5 + int(cuenta/4) % 3;
    q14 = int(cuenta/2) % 4;
    zoom = 0.982 - 0.025*q11 - 0.01*q1;
    rot = (0.03 + 0.03*q2)*q12;
    """
    p.figuras.append(Figura(lados=5, instancias=5, rad=0.3, a=0.0, a2=0.0, borde_a=0.9,
                            borde_grueso=True, por_cuadro=f"""
    k = instance;
    sides = q13;
    rad = (0.75 - k*0.12)*(1 + 0.15*q1);
    ang = q4*(1 + k*0.35)*if(k % 2, -1, 1);
    sel = (k + q14) % 4;
    {color_eq("border_", "sel")}
    border_a = 0.55 + 0.35*min(q1 + q7*0.5, 1);
    """))
    p.olas.append(Ola(samples=90, aditiva=True, puntos=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.36 + 0.02*value1;
    x = 0.5 + rr*cos(t - q4*2)*q19*q18;
    y = 0.5 + rr*sin(t - q4*2)*q19;
    r = 1; g = 0.9; b = 0.4; a = 0.1 + 0.9*min(q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c*0.9 + c.brg*0.07;
    ret = c*0.985 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
""" + final(1.4) + "\n}"
    return p


PRESETS = [caleidoscopio, enjambre, latido, plasma, capas, tunel, moire, vertigo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
