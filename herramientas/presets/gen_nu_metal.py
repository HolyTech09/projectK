"""Genera los presets projectK de Nu Metal (nu metal, rap metal, groove de afinacion grave).

Uso: python gen_nu_metal.py   -> regenera todo en presets_projectK/Nu Metal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: verde quimico, gris de hormigon y rojo (las estelas viejas se apagan a gris);
- el caracter del movimiento: groove sincopado y pesado (giros que cambian de sentido en un
  patron 3+3+2 sobre los golpes del bajo), empujes graves y anchos (guitarras afinadas abajo);
- el ritmo: graves (q1) -> escala/zoom/brillo; medios (q2) -> giro y torsion; agudos (q3) ->
  destello fino; los "scratch" (subidas bruscas de agudos, q17) -> rayones: cortes, tirones y
  desgarros horizontales cortos sobre la imagen.

Tecnicas (una por preset):
  1. Surcos Quimicos       - anillos de espectro que el feedback abre en surcos concentricos; el
                             scratch da tirones de giro de ida y vuelta y arcos rojos sueltos.
  2. Tunel Cuadrado        - tunel infinito procedural con norma maxima (anillos cuadrados) que
                             se tuerce con la sincopa; el scratch raya las paredes.
  3. Caleido Toxico        - feedback liquido torcido, doblado en 6 pliegues espejo que deambulan.
  4. Corrosion Lenta       - realce contra desenfoque + ruido: manchas que se comen y hierven,
                             rampa gris -> verde acido con isolineas rojas.
  5. Moire Grave           - tres rejillas (dos lineales casi paralelas y una radial) cuyo
                             batido forma franjas anchas y lentas como un acorde desafinado.
  6. Espirografo Sincopado - dos epitrocoides abiertos que cambian de petalos cada 8 golpes y de
                             sentido con el patron 3+3+2, con eco espejo.
  7. Vortices Oxidados     - dos vortices opuestos que enroscan chispas sembradas al azar.
  8. Fractal Desgarrado    - sistema de funciones iteradas (3 copias giradas) en el warp, con
                             desgarros horizontales por franjas cuando hay scratch.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas) y vuelta con *aspect.yx; en
olas un circulo de radio R va con R*q19 en los dos ejes y q18 estira en x para llenar lo ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Nu Metal")
GENERO = "Nu Metal"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.87, kt=0.72, refr=0.16, umbral=1.22):
    """Bloque per_frame comun (caida algo mas larga: groove pesado, tempo medio).

    q1 graves, q2 medios, q3 agudos (lo que pasa del nivel normal, con caida por fps),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho,
    q17 scratch (subida brusca de agudos, caida muy corta), q16 semilla que cambia con cada
    scratch (posicion de los rayones). Variables: dt (60/fps), golpe, tg, cuenta.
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
    es = max(treb - max(1.15, treb_att*1.2), 0);
    ras = max(ras*pow(0.62, dt), min(es*3, 1));
    dispara = above(ras, 0.35)*below(rasp, 0.35);
    semilla = if(dispara + equal(semilla, 0), rand(1000)*0.001 + 0.001, semilla);
    rasp = ras;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q16 = semilla; q17 = ras;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def groove():
    """Sentido sincopado 3+3+2: el giro se invierte en los golpes 1, 4 y 7 de cada ciclo de 8.
    Deja el sentido suavizado en 'sent' (-1..1)."""
    return """
    fase8 = cuenta % 8;
    acento = golpe*(equal(fase8, 1) + equal(fase8, 4) + equal(fase8, 7));
    sg = if(equal(sg, 0), 1, sg);
    sg = if(acento, -sg, sg);
    sent = sent + (sg - sent)*min(0.22*dt, 1);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# warp comun: las estelas pierden color hacia gris al envejecer
def warp_gris(caida=0.965, resta=0.006, gris=0.05):
    return f"""shader_body
{{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.3, 0.5, 0.2));
    c = lerp(c, float3(l, l*1.04, l), {gris});
    ret = c*{caida} - {resta};
}}"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def surcos_quimicos():
    """Anillos de espectro verdes que el feedback abre hacia afuera en surcos concentricos; el
    giro lleva la sincopa y el scratch da tirones de ida y vuelta y suelta arcos rojos."""
    p = nuevo("Surcos Quimicos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    gi = gi + (0.006 + 0.03*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.018 + 0.05*q1;
    rot = 0.01*sent + 0.06*q17*sin(time*31);
    """
    p.pixel = """
    rot = rot*(0.4 + rad*1.3);
    zoom = zoom + 0.006*sin(rad*30 - q4*4)*q2;
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.08*q1 + 0.06*value1;
    x = 0.5 + rr*cos(t + q4)*q19*q18;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.35 + 0.4*q7; g = 1; b = 0.1;
    a = 0.55 + 0.35*min(q1, 1);
    """))
    # rayones: cinco arcos cortos en radios y angulos que salen de la semilla del scratch
    p.olas.append(Ola(samples=250, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    s1 = q16*3.7 + k*0.231;
    an = q16*6.2832 + k*1.31 + (u - 0.5)*(0.5 + 0.8*q17);
    rr = 0.1 + (s1 - int(s1))*0.4;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.12 + 0.3*q3; b = 0.06;
    a = min(q17*1.6, 1)*below(u, 0.96);
    """))
    p.warp = warp_gris(0.978, 0.004, 0.06)
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.3, 0.12);
    c += float3(0.012, 0.016, 0.012);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def tunel_cuadrado():
    """Tunel infinito procedural con norma maxima: anillos cuadrados grises, aristas verdes que
    se tuercen con la sincopa y cruces rojos que encienden los graves."""
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    viaje = viaje + (0.35 + 2.2*q1)*dt/60;
    {acota("viaje", 40)}
    q11 = viaje;
    gi = gi + (0.002 + 0.02*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q12 = gi;
    q15 = sent;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q12);
    float sa = sin(q12);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    e.x += q17*0.03*sin(e.y*90.0 + time*40.0);
    float r = max(abs(e.x), abs(e.y)) + 0.0001;
    float z = 0.16/r + q11;
    float a = atan2(e.y, e.x);
    float anillos = pow(abs(sin(z*6.2832)), 12.0);
    float aristas = pow(abs(sin(a*2.0 + z*0.6*q15)), 24.0);
    float cruce = pow(abs(sin(z*3.1416 + a*4.0)), 20.0);
    float fino = pow(abs(sin(z*25.0 + a*3.0)), 30.0);
    float fade = saturate(r*3.5);
    float3 c = float3(0.5, 0.53, 0.5)*anillos*0.6
             + float3(0.35, 1.0, 0.1)*aristas*(0.45 + 0.8*q2)
             + float3(1.0, 0.07, 0.03)*cruce*(0.12 + 0.9*q1)
             + float3(0.6, 1.0, 0.4)*fino*q3*0.5;
    c *= fade;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_toxico():
    """Feedback liquido (remolino per_pixel fuerte) que tuerce un trazo de espectro; el comp lo
    dobla en 6 pliegues espejo con el centro deambulando."""
    p = nuevo("Caleido Toxico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    fl = fl + (0.008 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    gi = gi + (0.002 + 0.01*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q12 = gi;
    q10 = 0.08*sin(fl*0.31); q11 = 0.06*cos(fl*0.27);
    q13 = sent;
    zoom = 1.02 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - q4*2) + 0.06*q2*cos(ang*3 + q4)*q13;
    zoom = zoom + 0.04*sin(rad*12 - q4*3)*(0.3 + q1);
    dx = 0.005*sin(y*11 + q4*1.3);
    dy = 0.005*cos(x*9 - q4*1.1);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.14 + 0.1*q1 + 0.07*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + rr*cos(t + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    r = 0.4; g = 1; b = 0.12; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.22 + 0.05*value1)*cos(t*3 - q4)*sin(t + q4*0.2)*q19;
    y = 0.5 + (0.16 + 0.05*value1)*sin(t*2 + q4*0.7)*q19;
    r = 1; g = 0.1; b = 0.05; a = 0.25 + 0.6*max(q3, q17);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    float l = dot(c, float3(0.3, 0.5, 0.2));
    c = lerp(c, float3(l, l, l), 0.04);
    ret = saturate(c*0.955 - 0.005);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5 - float2(q10, q11))/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q12;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p*aspect.yx + float2(q10, q11)*0.5;
    float3 c = tex2D(sampler_main, u).xyz*(0.8 + 0.6*q1) + GetBlur1(u)*(0.1 + 0.8*q1);
""" + final(1.4, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def corrosion_lenta():
    """Liquido que se corroe: realce contra el desenfoque y ruido hacen manchas que se comen y
    reorganizan; el flujo cambia de sentido con la sincopa. Rampa gris -> verde acido, con
    isolineas rojas que se encienden con el bajo."""
    p = nuevo("Corrosion Lenta")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    fl = fl + (0.005 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.01*q3)*dt;
    {acota("hu", DOSPI)}
    q4 = fl; q5 = hu;
    q10 = sent;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*6.0 + q4*1.2) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*2 + q4))*q11;
    rot = 0.02*sin(rad*5 - q4)*(0.5 + q2)*q10;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.22 + 0.14*sin(t*2 + q4) + value1*0.1;
    x = 0.5 + rr*cos(t*3 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 0.5; g = 1; b = 0.3; a = 0.15 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.05;
    c = saturate(c);
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*0.02;
    float pl = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.02, 0.026, 0.02)*pl*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.3, 0.5, 0.2))*1.2);
    float3 col = lerp(float3(0.42, 0.45, 0.42)*l*1.4, float3(0.35, 1.0, 0.12)*l*1.3, smoothstep(0.3, 0.7, l));
    float banda = pow(abs(sin(l*10.0 + q5*2.0)), 10.0);
    c = col + float3(1.0, 0.06, 0.03)*banda*l*(0.3 + 0.9*q1);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_grave():
    """Tres rejillas: dos lineales casi paralelas (su batido da franjas anchas y lentas, como un
    acorde grave desafinado) y una radial. El bajo comprime la rejilla, los medios abren el
    angulo entre las dos lineales y el scratch las corre por renglones."""
    p = nuevo("Moire Grave")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    an = an + (0.002 + 0.008*q2)*dt*sent;
    {acota("an", DOSPI*10)}
    q10 = an;
    q11 = an + 0.06 + 0.05*sin(time*0.13) + 0.06*q2;
    ph = ph + (0.03 + 0.12*q1)*dt;
    {acota("ph", DOSPI*10)}
    q12 = ph;
    q13 = 0.3*sin(time*0.17); q14 = 0.15*cos(time*0.23);
    q15 = 40 + 12*q1;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float fila = d.y*40.0 - frac(d.y*40.0);
    d.x += q17*0.02*sin(fila*7.3 + q16*40.0);
    float2 a1 = float2(cos(q10), sin(q10));
    float2 a2 = float2(cos(q11), sin(q11));
    float f = q15;
    float g1 = sin(dot(d, a1)*f + q12);
    float g2 = sin(dot(d, a2)*f*1.04 - q12*0.6);
    float g3 = sin(length(d - float2(q13, q14))*f*0.6 - q12*1.4);
    float v = g1 + g2 + g3*0.8;
    float bat = 0.5 + 0.5*g1*g2;
    float fino = pow(abs(sin(v*1.5708)), 18.0);
    float pico = saturate(v - 1.6);
    float3 c = float3(0.45, 0.48, 0.45)*bat*0.5
             + float3(0.35, 1.0, 0.1)*fino*(0.45 + 0.6*q2)
             + float3(1.0, 0.07, 0.03)*pico*(0.3 + 1.2*q1)
             + float3(0.7, 1.0, 0.6)*fino*q3*0.4;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo_sincopado():
    """Espirografo: dos epitrocoides abiertos (verde y rojo) que cambian de numero de petalos
    cada 8 golpes y de sentido con el patron 3+3+2; eco espejo y estelas que giran."""
    p = nuevo("Espirografo Sincopado")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + groove() + f"""
    k = int(cuenta/8) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = if(equal(nk, 0), 3, nk);
    nk = nk + (obj - nk)*min(0.08*dt, 1);
    q10 = nk;
    fa = fa + (0.008 + 0.05*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va = va + (0.003 + 0.008*q2)*dt;
    {acota("va", DOSPI*10)}
    q12 = va;
    zoom = 1.0 + 0.045*q1;
    rot = 0.01*sent + 0.02*q2*sent;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    ccx = 0.12*sin(q12*{fx});
    ccy = 0.05*cos(q12*1.3);
    x = 0.5 + (ccx + px*sc*1.8*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.24 + 0.26*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fx="1", fy="1",
                                           r="0.4", g="1", b="0.12")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fx="-1.3", fy="2",
                                           r="1", g="0.1", b="0.05")))
    p.warp = warp_gris(0.975, 0.006, 0.05)
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.12 + GetBlur3(uv)*0.05;
    c += float3(0.012, 0.014, 0.012);
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def vortices_oxidados():
    """Dos vortices que orbitan en sentidos opuestos y enroscan chispas sembradas al azar en
    todo el cuadro; rojo oxido y gris, con motas verdes que suben con los agudos."""
    p = nuevo("Vortices Oxidados")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt*sent;
    {acota("orb", DOSPI)}
    q10 = 0.5 + 0.2*cos(orb)*q8*1.4;     q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8*1.4;     q13 = 0.5 - 0.2*sin(orb)*q9;
    q14 = (0.005 + 0.006*q1 + 0.003*q2)*sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 + by/d2);
    dy = q14*(ax/d1 - bx/d2);
    zoom = 1.002 + 0.025*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.22 + 0.15*q7; b = 0.08;
    a = 0.3 + 0.7*min(q1 + q7*0.4, 1);
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.4; g = 1; b = 0.15;
    a = min(q3*1.2 + q17, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.4, 0.4, 0.2));
    c = lerp(c, float3(l, l, l)*0.95, 0.03);
    ret = c*0.978 - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*(1.0 + 0.8*q1) + GetBlur1(uv)*float3(0.5, 0.3, 0.25)*(0.6 + 1.2*q1);
    c += float3(0.03, 0.02, 0.018);
""" + final(1.9, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def fractal_desgarrado():
    """Fractal por recursion: cada cuadro la pantalla se vuelve tres copias suyas giradas y a la
    mitad (atractor que se dobla con los medios y gira con la sincopa); el bajo lo abre y el
    scratch lo desgarra en franjas horizontales corridas."""
    p = nuevo("Fractal Desgarrado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + groove() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sent;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.01*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.19);
    q5 = 1.9 - 0.25*q1;
    dd = 0.25 + 0.04*sin(time*0.15);
    q10 = dd*cos(orb);          q11 = dd*sin(orb);
    q12 = dd*cos(orb + 2.094);  q13 = dd*sin(orb + 2.094);
    q14 = dd*cos(orb + 4.189);  q15 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*sin(t*2 + q4)*q19*2;
    y = 0.5 + rr*sin(t*3)*q19*2;
    r = 0.45; g = 1; b = 0.15 + 0.3*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float fila = uv.y*20.0 - frac(uv.y*20.0);
    float tira = frac(sin(fila*12.9898 + q16*78.233)*43758.5453) - 0.5;
    float2 p = uv - 0.5;
    p.x += tira*q17*0.06;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 d3 = (p - float2(q14, q15))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.8, 1.0, 0.75);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.9, 0.92, 0.9));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.35, 0.3));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*1.0 + GetBlur2(uv)*float3(0.15, 0.35, 0.12);
    c += float3(0.02, 0.025, 0.02);
""" + final(1.7) + "\n}"
    return p


PRESETS = [surcos_quimicos, tunel_cuadrado, caleido_toxico, corrosion_lenta,
           moire_grave, espirografo_sincopado, vortices_oxidados, fractal_desgarrado]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
