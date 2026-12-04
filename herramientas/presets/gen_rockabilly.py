"""Genera los presets projectK de Rockabilly (rockabilly, rock and roll de los 50s, psychobilly).

Uso: python gen_rockabilly.py   -> regenera todo en presets_projectK/Rockabilly

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
instrumentos, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: rojo cereza, negro profundo, crema y azul electrico;
- el caracter del movimiento: el contrabajo slap REBOTA (los golpes de graves alternan de un
  lado al otro: izquierda/derecha, sentido de giro, fuente activa) y un vaiven de swing rapido
  (oscilador largo-corto) mece las formas;
- la respuesta al ritmo:
  graves (q1) -> pulso de escala/zoom y brillo; q11 = rebote amortiguado tras cada golpe;
  medios (q2) -> giro y torsion de las curvas (guitarra, piano);
  agudos (q3) -> chispas y detalle fino (platillo, rasgueo);
  q10 = lado del golpe (-1/+1 alternando, suavizado), q12 = vaiven de swing.

Tecnicas (una por preset):
  1. Rebote Cereza       - lissajous gemelos en espejo de 4 pliegues; el centro salta de lado a
                           lado con cada golpe y las estelas se abren con zoom.
  2. Tunel de Swing      - tunel procedural (1/r, angulo) en el comp; el viaje avanza a tirones
                           de swing y la torsion cambia de sentido con cada golpe.
  3. Caleido Gemelo      - feedback liquido (remolino per_pixel) doblado en 6 pliegues; los
                           pliegues giran a saltos alternos.
  4. Moire Cromado       - interferencia de dos fuentes de anillos que rebotan por turnos.
  5. Espirografo Saltarin- epitrocoides abiertos cuyo numero de lazos alterna golpe a golpe,
                           con eco de video en espejo.
  6. Curvas de Medianoche- isolineas de un plasma dibujadas en el warp y arrastradas por un
                           giro de feedback (estelas torcidas azul/cereza).
  7. Recursion Rebotada  - poligonos de contorno fino anidados en 5 copias giradas (comp); el
                           rebote separa las capas.
  8. Vortices Alternos   - dos vortices que se turnan la fuerza con cada golpe (bajo alternado)
                           y enroscan chispas crema y cereza.

Aspecto (como en gen_salsa): en shaders se usa texsize (asp = ancho/alto); en olas un circulo
de radio R va con R*q19 en los dos ejes; q18 estira en x para llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Rockabilly")
GENERO = "Rockabilly"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.85, kt=0.72, refr=0.12, umbral=1.22):
    """Bloque per_frame comun (rockabilly: tempo rapido, caidas cortas, bajo que rebota).

    q1 graves, q2 medios, q3 agudos (lo que pasa del nivel normal, con caida normalizada por fps),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe, q8/q9 aspecto de figuras,
    q19 aspecto de olas, q18 factor de ancho, q10 lado alternado (-1/+1 suavizado),
    q11 rebote amortiguado desde el ultimo golpe, q12 vaiven de swing (largo-corto).
    Variables: dt (60/fps), golpe, tg, cuenta.
    """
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
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    lobj = if(cuenta % 2, 1, -1);
    lado = lado + (lobj - lado)*min(0.3*dt, 1);
    q10 = lado;
    tb = min(time - tg, 3);
    q11 = exp(-tb*3.5)*abs(cos(tb*13))*min(0.4 + vg, 1);
    sw = sw + (0.07 + 0.05*vm)*dt*(1 + 0.55*sin(sw));
    sw = sw - int(sw/{DOSPI*10})*{DOSPI*10};
    q12 = sin(sw);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# rampa de paleta por intensidad: negro -> cereza -> crema (azul aparte en cada preset)
RAMPA = """    float l = saturate(dot(c, float3(0.45, 0.35, 0.2)));
    float3 pal = float3(saturate(l*2.6), saturate(l*2.2 - 0.6)*0.9, saturate(l*2.2 - 0.9)*0.75);
"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def rebote_cereza():
    """Lissajous gemelos (cereza y crema) cuyo centro salta de lado a lado con cada golpe; el comp
    los refleja en 4 pliegues y el feedback abre las estelas hacia afuera."""
    p = nuevo("Rebote Cereza")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.015 + 0.05*q1;
    rot = 0.01*q12;
    """
    p.pixel = """
    dy = -0.003*q12*(x - 0.5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q4*0.5);
    w = sin(t*{c} - q4*0.7) + 0.25*sin(t*5 + q4);
    s = 0.8 + 0.3*q1 + 0.05*value1;
    ox = 0.17*q10 + 0.05*q12;
    oy = 0.08*q11;
    x = 0.5 + (ox + u*{ex}*s)*q18*q19;
    y = 0.5 + (oy + w*{ey}*s)*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb} + 0.2*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.32", ey="0.22",
                                             r="1", g="0.04", bb="0.15")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.26", ey="0.26",
                                             r="1", g="0.88", bb="0.7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.8, 0.86) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.4, 0.06, 0.1) + GetBlur2(m2)*float3(0.03, 0.06, 0.25);
""" + final(1.3) + "\n}"
    return p


def tunel_de_swing():
    """Tunel infinito procedural: franjas cereza/crema y rayos azules; el viaje avanza a tirones
    de swing (q12) y con el bajo, y la torsion cambia de sentido con cada golpe (q10)."""
    p = nuevo("Tunel de Swing")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    viaje = viaje + (0.35 + 0.25*q12 + 2.0*q1)/max(fps, 15);
    {acota("viaje", 40)}
    q4 = viaje;
    tw = tw + (0.15 + 0.6*q2)/max(fps, 15)*q10;
    {acota("tw", DOSPI*10)}
    q5 = tw;
    q13 = 0.1*q10*q11 + 0.06*sin(time*0.31);
    q14 = 0.06*cos(time*0.27) + 0.05*q11;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q13, q14)*0.5;
    d.x *= asp;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.25/r + q4;
    float aa = a + q5 + z*0.3;
    float anillos = pow(abs(sin(z*6.28318)), 14.0);
    float rayos = pow(abs(sin(aa*3.0)), 30.0)*saturate(r*4.0);
    float sesgo = pow(abs(sin(z*3.14159 - aa*2.0)), 24.0);
    float fondo = saturate(r*3.0 - 0.05);
    float3 c = float3(0.95, 0.05, 0.12)*anillos*(0.6 + 0.8*q1);
    c += float3(0.15, 0.3, 1.0)*rayos*(0.5 + 0.5*q2);
    c += float3(1.0, 0.88, 0.68)*sesgo*(0.35 + 0.7*q3);
    c *= fondo;
    c += tex2D(sampler_main, uv).xyz*0.35;
""" + final(1.4) + "\n}"
    return p


def caleido_gemelo():
    """Feedback liquido: un remolino per_pixel fuerte tuerce un trazo de espectro; el comp lo
    dobla en 6 pliegues espejo que giran a saltos alternos con cada golpe."""
    p = nuevo("Caleido Gemelo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.004 + 0.03*q2)*dt*q10;
    {acota("ga", DOSPI*10)}
    q4 = ga + 0.25*q12;
    fa = fa + (0.01 + 0.03*q1)*dt;
    {acota("fa", DOSPI*10)}
    q5 = fa;
    q13 = 0.08*sin(fa*0.31);
    q14 = 0.06*cos(fa*0.27);
    zoom = 1.03 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*9 - q5*1.7) + 0.06*q2*cos(ang*3 + q5)*q10;
    zoom = zoom + 0.05*sin(rad*12 - q5*3)*(0.4 + q1);
    dx = 0.005*sin(y*11 + q5*1.3);
    dy = 0.005*cos(x*9 - q5*1.1);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q5*2);
    x = 0.5 + 0.06*q10 + rr*cos(t + q5)*q19*1.2;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    k = int(sample*3);
    r = 1; g = if(equal(k,1), 0.85, 0.05); b = if(equal(k,1), 0.65, if(equal(k,2), 0.9, 0.12));
    r = if(equal(k,2), 0.2, r); g = if(equal(k,2), 0.35, g);
    a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.975, 0.95, 0.965) - 0.005);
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
    float3 c = tex2D(sampler_main, u).xyz*(1.2 + 0.4*q1) + GetBlur1(u)*(0.35 + 0.5*q1);
""" + final(1.7) + "\n}"
    return p


def moire_cromado():
    """Interferencia: dos fuentes de anillos que se turnan el rebote (una salta con los golpes
    pares, la otra con los nones); franjas finas cereza/azul y crestas crema con los agudos."""
    p = nuevo("Moire Cromado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (1.4 + 5*q1)/max(fps, 15);
    {acota("ph", DOSPI*10)}
    q4 = ph;
    q13 = -0.28 + 0.05*sin(time*0.23);
    q14 = -0.05 + 0.18*q11*(0.5 + 0.5*q10) + 0.04*q12;
    q15 = 0.28 + 0.05*cos(time*0.19);
    q16 = 0.05 - 0.18*q11*(0.5 - 0.5*q10) - 0.04*q12;
    q17 = 36 + 8*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q17*clamp(texsize.y/600.0, 0.5, 1.0);
    float d1 = length(p - float2(q13, q14));
    float d2 = length(p - float2(q15, q16));
    float v = sin(d1*fq - q4) + sin(d2*fq - q4*1.1);
    float fino = pow(abs(sin(v*1.5708)), 20.0);
    float m = pow(saturate(abs(v)*0.5), 3.0);
    float lado = 0.5 + 0.5*sin(d1*4.0 - d2*4.0 + q4*0.3);
    float3 col = lerp(float3(0.9, 0.03, 0.1), float3(0.1, 0.25, 1.0), lado);
    float3 c = col*(m*0.5 + fino*0.7)*(0.55 + 0.7*q1) + float3(1.0, 0.88, 0.7)*fino*0.6*q3;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.6) + "\n}"
    return p


def espirografo_saltarin():
    """Epitrocoides abiertos (razon no entera) cuyo numero de lazos alterna golpe a golpe (como
    el slap que salta de cuerda en cuerda); eco de video en espejo y estelas que giran."""
    p = nuevo("Espirografo Saltarin")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    obj = if(cuenta % 2, 4.5, 6.5);
    nk = nk + (obj - nk)*min(0.2*dt, 1);
    q13 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01*q12 + 0.02*q2*q10;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q13 + {dk};
    dd = 0.85 + 0.25*q12 + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + ({ox}*q11 + px*sc*1.7*q18)*q19;
    y = 0.5 + (py*sc + 0.05*q12)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fy="1", ox="0.1",
                                           r="1", g="0.05", b="0.12")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fy="2", ox="-0.1",
                                           r="1", g="0.85", b="0.62")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.05, 0.08, 0.3);
    c += float3(0.0, 0.003, 0.02);
""" + final(1.1) + "\n}"
    return p


def curvas_de_medianoche():
    """Isolineas finas de un plasma que hierve, dibujadas en el WARP: un giro de feedback las
    arrastra y deja estelas torcidas. Fondo de lineas azules, lineas cereza que saltan con el
    bajo y crestas crema con los agudos; el sentido del giro alterna con cada golpe."""
    p = nuevo("Curvas de Medianoche")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    f = f + (0.25 + 1.2*q1 + 0.3*q12)/max(fps, 15);
    {acota("f", DOSPI*10)}
    q4 = f;
    q13 = 3.0 + 0.8*q2;
    zoom = 1.012 + 0.03*q1;
    """
    p.pixel = """
    rot = (0.025*sin(rad*6 - time*0.9) + 0.02*q2)*q10;
    zoom = zoom + 0.01*sin(ang*3 + time*0.7);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*float3(0.88, 0.84, 0.9) - 0.006;
    float asp = texsize.x/texsize.y;
    float esc = clamp(texsize.y/600.0, 0.45, 1.0);
    float2 p = (uv - 0.5)*float2(asp, 1.0)*3.0;
    float v = sin(p.x*1.7 + q4) + sin(p.y*2.1 - q4*0.7) + sin((p.x + p.y)*1.3 + q4*0.5);
    float k = v*q13*esc;
    float lin = pow(abs(sin(k)), 24.0);
    float lin2 = pow(abs(sin(k*0.5 + 0.8)), 30.0);
    float3 col = float3(0.1, 0.25, 1.0)*lin*0.5 + float3(1.0, 0.04, 0.12)*lin2*(0.3 + 0.8*q1);
    col += float3(1.0, 0.88, 0.7)*lin*lin2*q3;
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*(0.2 + 0.4*q1);
""" + final(1.5) + "\n}"
    return p


def recursion_rebotada():
    """Dos poligonos de contorno fino que giran en sentidos opuestos; el comp los repite en
    5 copias anidadas, cada una mas chica, girada y teñida (cereza, crema, azul). El rebote del
    bajo separa las capas y el numero de lados alterna golpe a golpe."""
    p = nuevo("Recursion Rebotada")
    p.base.update(tex_wrap=0, decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    zoom = 1.02 + 0.05*q1;
    rot = 0.012*q10;
    q13 = 1.45 + 0.3*q11 + 0.1*q1;
    tw = tw + (0.15 + 0.6*q2)/max(fps, 15)*q10;
    {acota("tw", DOSPI*10)}
    q14 = cos(0.25*sin(tw) + 0.1*q12); q15 = sin(0.25*sin(tw) + 0.1*q12);
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    """
    p.figuras.append(Figura(lados=4, rad=0.9, a=0.0, a2=0.0, borde_a=0.9, borde_grueso=True,
                            borde_r=1.0, borde_g=0.05, borde_b=0.12, por_cuadro="""
    sides = if(q6 % 2, 3, 4);
    rad = 0.9 + 0.1*q1 + 0.08*q11;
    ang = q4;
    """))
    p.figuras.append(Figura(lados=6, rad=0.6, a=0.0, a2=0.0, borde_a=0.6, borde_grueso=False,
                            borde_r=1.0, borde_g=0.88, borde_b=0.7, por_cuadro="""
    sides = if(q6 % 2, 6, 5);
    rad = 0.65 + 0.12*q3;
    ang = -q4*1.6;
    border_a = 0.4 + 0.5*q3;
    """))
    capa = """    d = mul(m, d)*q13; w *= 0.82;
    float2 u{i} = 0.5 + d/float2(asp, 1.0);
    acc += tex2D(sampler_main, u{i}).xyz*float3({t})*w*saturate((0.5 - abs(u{i}.x - 0.5))*25.0)*saturate((0.5 - abs(u{i}.y - 0.5))*25.0);
"""
    tintes = ["0.3, 0.45, 1.0", "1.0, 0.85, 0.7", "1.0, 0.1, 0.2", "0.35, 0.5, 1.0", "1.0, 0.9, 0.75"]
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.012;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float2x2 m = float2x2(q14, -q15, q15, q14);
    float w = 1.0;
    float3 acc = tex2D(sampler_main, uv).xyz;
""" + "".join(capa.format(i=i + 1, t=t) for i, t in enumerate(tintes)) + """    float3 c = acc*(0.8 + 0.5*q1) + GetBlur1(uv)*0.3;
""" + final(1.3) + "\n}"
    return p


def vortices_alternos():
    """Dos vortices que se turnan la fuerza con cada golpe (como el slap que alterna nota y
    chasquido) y enroscan chispas crema y cereza en espirales enlazadas sobre fondo azul noche."""
    p = nuevo("Vortices Alternos")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q13 = 0.5 + 0.2*cos(orb)*q8;   q14 = 0.5 + 0.12*sin(orb*1.3)*q9;
    q15 = 0.5 - 0.2*cos(orb)*q8;   q16 = 0.5 - 0.12*sin(orb*1.3)*q9;
    fz = 0.004 + 0.006*q1 + 0.003*q11;
    q17 = fz*(0.25 + 0.75*(0.5 + 0.5*q10));
    q20 = -fz*(0.25 + 0.75*(0.5 - 0.5*q10));
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q13; ay = y - q14; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q15; by = y - q16; d2 = bx*bx + by*by + 0.006;
    dx = -q17*ay/d1 - q20*by/d2;
    dy = q17*ax/d1 + q20*bx/d2;
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.06, 0.85); b = if(k % 2, 0.14, 0.65) + 0.2*q3;
    a = (0.4 + 0.6*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.0, 0.05, 0.3);
    c += float3(0.0, 0.01, 0.05);
""" + final(1.5) + "\n}"
    return p


PRESETS = [rebote_cereza, tunel_de_swing, caleido_gemelo, moire_cromado,
           espirografo_saltarin, curvas_de_medianoche, recursion_rebotada, vortices_alternos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
