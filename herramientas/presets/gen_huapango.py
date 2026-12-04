"""Genera los presets projectK de Huapango (son huasteco, huapango arribeno y norteno).

Uso: python gen_huapango.py   -> regenera todo en presets_projectK/Huapango

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: turquesa, rojo, amarillo maiz y blanco (el blanco solo en trazos finos);
- el caracter del movimiento: saltos sincopados y oscilaciones agudas que se quiebran (el
  falsete y el violin), con cambios bruscos de sentido como el zapateado;
- la respuesta al ritmo: la sesquialtera (6/8 contra 3/4). q6 cuenta golpes de bajo; en un
  ciclo de 12 golpes los 6 primeros se agrupan 3+3 (6/8) y los 6 siguientes 2+2+2 (3/4).
  Cada golpe que abre un grupo es un acento (q10, envolvente) y voltea el sentido (q11);
  q12 dice en que compas va (0 = 6/8, 1 = 3/4, suavizado) y lo usan varios presets para
  pasar de 6 a 4 pliegues, de 3 a 2 fuentes o vortices, etc.
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma;
  agudos (q3) -> destello fino; q13 = fase de "quiebre" que salta con los picos de agudos
  (la oscilacion aguda se rompe y cambia de fase de golpe).

Las 8 tecnicas:
  1. Sesquialtera Caleidoscopica - feedback liquido (remolino per_pixel) doblado en un
                                   caleidoscopio de 6 pliegues en 6/8 y 4 en 3/4.
  2. Falsete Quebrado            - cintas de onda horizontales en espejo arriba/abajo que se
                                   alejan del centro por feedback; con los agudos se vuelven
                                   zigzag y se escalonan (se quiebran).
  3. Tunel Sincopado             - tunel procedural (1/r, angulo) en ajedrez de 6 o 4 sectores;
                                   el avance salta en cada acento y la torsion cambia de sentido.
  4. Moire de Tres Contra Dos    - interferencia de anillos: tres fuentes (6/8) que se funden en
                                   dos fuentes (3/4).
  5. Plasma Escalonado           - plasma con dominio torcido, posterizado en bandas de los
                                   cuatro colores con bordes blancos finos.
  6. Fractal Zapateado           - recursion IFS en el warp (tres copias giradas a la mitad);
                                   el atractor se abre en cada acento.
  7. Remolino Sesquialtero       - chispas arrastradas por dos vortices que en 3/4 ganan un
                                   tercero; filamentos en rampa turquesa -> blanco.
  8. Espirografo Huasteco        - hipotrocoides abiertos que pasan de 6 a 4 lobulos, con eco
                                   de video en espejo y estela que gira.

Aspecto: en shaders se usa asp = texsize.x/texsize.y; en olas un circulo de radio R va con
R*q19 en los dos ejes y q18 estira lo que deba llenar el ancho; q8/q9 para figuras.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Huapango")
GENERO = "Huapango"
DOSPI = 6.2832

# turquesa, rojo, amarillo maiz, blanco
TURQ = (0.0, 0.82, 0.74)
ROJO = (0.92, 0.07, 0.10)
MAIZ = (1.0, 0.76, 0.18)


def f3(c):
    return f"float3({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f})"


def ritmo(kb=0.80, km=0.86, kt=0.70, refr=0.12, umbral=1.22):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (lo que pasa del nivel normal, con caida normalizada por fps),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe,
    q10 acento de la sesquialtera, q11 sentido (+-1 suavizado, voltea en cada acento),
    q12 compas (0 = 6/8, 1 = 3/4, suavizado), q13 fase de quiebre (salta con picos de agudos),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt, golpe, modo, gacen, sent.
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
    es = cuenta % 12;
    modo = above(es, 5.5);
    acen = if(modo, equal(es % 2, 0), equal(es % 3, 0));
    gacen = golpe*acen;
    va = if(gacen, 1, va*pow(0.86, dt));
    sobj = if(equal(sobj, 0), 1, sobj);
    sobj = if(gacen, -sobj, sobj);
    sent = sent + (sobj - sent)*min(0.22*dt, 1);
    mm = mm + (modo - mm)*min(0.08*dt, 1);
    pq = above(treb, max(1.25, treb_att*1.3))*above(time, tq + 0.09);
    tq = if(pq, time, tq);
    qb = if(pq, qb + 1.3 + rand(100)*0.03, qb);
    qb = qb - int(qb/62.832)*62.832;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = va; q11 = sent; q12 = mm; q13 = qb;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con graves y acento, mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.4*q10, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def caleidoscopio():
    """Feedback liquido torcido por un remolino per_pixel; el comp lo dobla en 6 pliegues
    (6/8) o 4 (3/4). El centro deambula y el giro del espejo salta con los acentos."""
    p = nuevo("Sesquialtera Caleidoscopica")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*q11;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.01 + 0.03*q1)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q20 = 0.08*sin(fa*0.31); q21 = 0.05*cos(fa*0.23);
    q22 = gi;
    q14 = if(modo, 4, 6);
    zoom = 1.025 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - q4*1.7)*(0.4 + q2) + 0.02*q11;
    zoom = zoom + 0.04*sin(rad*12 - q4*3)*(0.3 + q1);
    dx = 0.005*sin(y*10 + q4);
    dy = 0.005*cos(x*8 - q4*1.2);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto=f"""
    t = sample*6.2832;
    rr = 0.16 + 0.07*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2 + q13);
    x = 0.5 + rr*cos(t + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    k = int(sample*3);
    r = if(equal(k,0), {TURQ[0]}, if(equal(k,1), {ROJO[0]}, {MAIZ[0]}));
    g = if(equal(k,0), {TURQ[1]}, if(equal(k,1), {ROJO[1]}, {MAIZ[1]}));
    b = if(equal(k,0), {TURQ[2]}, if(equal(k,1), {ROJO[2]}, {MAIZ[2]}));
    a = 0.45 + 0.5*min(q1, 1);
    """))
    p.olas.append(Ola(samples=160, puntos=True, grueso=False, aditiva=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19*q18;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    r = 1; g = 1; b = 1; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*0.955 - 0.006);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0) - float2(q20, q21);
    float r = length(d);
    float a = atan2(d.y, d.x) + q22;
    float seg = 6.28318/q14;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + (p + float2(q20, q21)*0.5)/float2(asp, 1.0);
    float3 c = tex2D(sampler_main, u).xyz*(0.8 + 0.5*q1) + GetBlur1(u)*(0.25 + 0.5*q1);
""" + final(1.4, 0.45) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def falsete():
    """Cintas de onda que cruzan todo el ancho; el feedback las aleja del eje central hacia
    arriba y abajo (espejo), y los agudos las vuelven zigzag escalonado que se quiebra."""
    p = nuevo("Falsete Quebrado")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.03 + 0.12*q2)*dt*q11;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    q14 = 0.004 + 0.014*q1 + 0.008*q10;
    zoom = 1.0;
    """
    p.pixel = """
    sy2 = y - 0.5;
    dy = sign(sy2)*q14*(0.4 + abs(sy2)*2);
    dx = 0.004*sin(y*24 + q4)*(0.3 + q2);
    """
    cinta = """
    u = sample;
    t = u*6.2832;
    zig = asin(sin(u*{f} + q13))*0.637;
    base = 0.05*sin(t*{k} + q4*{s}) + value1*0.08*(0.6 + q1);
    esc = 0.035*q3*zig;
    yy = base + esc;
    yq = int(yy*40)/40;
    yy = yy + (yq - yy)*min(q3*1.5, 1);
    x = u;
    y = 0.5 + {sig}*(yy + {off})*q19*1.6;
    r = {r}; g = {g}; b = {b};
    a = 0.85;
    """
    for k, (col, sig, off, f, s) in enumerate(((TURQ, 1, 0.0, 90, 1), (ROJO, -1, 0.0, 70, -1.3),
                                                (MAIZ, 1, 0.02, 120, 0.7))):
        p.olas.append(Ola(samples=480, aditiva=True, grueso=(k != 2), smoothing=0.0,
                          por_punto=cinta.format(f=f, k=2 + k, s=s, sig=sig, off=off,
                                                 r=col[0], g=col[1], b=col[2])))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    u = sample;
    x = u;
    y = 0.5 + asin(sin(u*160 - q13*2))*0.637*0.025*q3*q19 + value2*0.03*q19;
    r = 1; g = 1; b = 1; a = min(q3*1.4, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.92, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.2, 0.2);
    c += GetBlur2(uv)*float3(0.05, 0.12, 0.12);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def tunel():
    """Tunel infinito en ajedrez: 6 sectores en 6/8 y 4 en 3/4; el viaje da un salto en cada
    acento y la torsion de las casillas cambia de sentido con el zapateado."""
    p = nuevo("Tunel Sincopado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.35 + 1.6*q1 + 2.5*q10)/max(fps, 15);
    {acota("vi", 40)}
    tw = tw + (0.15 + 0.6*q2)/max(fps, 15)*q11;
    {acota("tw", DOSPI*10)}
    q20 = 0.1*sin(time*0.29); q21 = 0.06*cos(time*0.23);
    q22 = vi; q23 = tw;
    q14 = if(modo, 4, 6);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0) - float2(q20, q21);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.6/r + q22;
    float aa = a*q14/6.28318 + q23 + z*0.25*q11;
    float sz = sin(z*3.14159);
    float sa = sin(aa*3.14159);
    float ch = step(0.0, sz*sa);
    float e = pow(1.0 - min(abs(sz), abs(sa)), 14.0);
    float fondo = saturate(r*3.5 - 0.05);
    float3 c = lerp(""" + f3(ROJO) + """*0.55, """ + f3(TURQ) + """*0.75, ch);
    c = c*(0.35 + 0.4*abs(sz*sa)) + """ + f3(MAIZ) + """*e*(0.7 + 0.6*q1);
    c += float3(1.0, 1.0, 1.0)*pow(e, 3.0)*q3*0.8;
    c *= fondo;
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def moire():
    """Interferencia de ondas circulares: tres fuentes en triangulo (6/8) que se funden en dos
    fuentes opuestas (3/4); el bajo comprime la longitud de onda y el acento salta la fase."""
    p = nuevo("Moire de Tres Contra Dos")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt*q11;
    {acota("orb", DOSPI*10)}
    ph = ph + (1.4 + 5*q1)/max(fps, 15) + 0.9*gacen;
    {acota("ph", DOSPI*10)}
    q20 = orb; q21 = ph;
    q22 = 80 + 22*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q22*clamp(texsize.y/600.0, 0.7, 1.0);
    float o = q20;
    float d1 = length(p - 0.27*float2(cos(o), sin(o)));
    float d2 = length(p - 0.27*float2(cos(o + 2.094), sin(o + 2.094)));
    float d3 = length(p - 0.27*float2(cos(o + 4.189), sin(o + 4.189)));
    float e1 = length(p - 0.32*float2(cos(-o), sin(-o)));
    float e2 = length(p + 0.32*float2(cos(-o), sin(-o)));
    float v3 = sin(d1*fq - q21) + sin(d2*fq - q21) + sin(d3*fq - q21);
    float v2 = (sin(e1*fq*0.8 - q21) + sin(e2*fq*0.8 + q21))*1.5;
    float v = lerp(v3, v2, q12);
    float fino = pow(abs(sin(v*1.5708)), 22.0);
    float ancho = pow(saturate(abs(v)/3.0), 2.0);
    float3 c = """ + f3(ROJO) + """*ancho*0.45 + """ + f3(TURQ) + """*fino*(0.6 + 0.8*q1);
    c += """ + f3(MAIZ) + """*pow(abs(sin(v*0.785 + q13)), 30.0)*0.6;
    c += float3(1.0, 1.0, 1.0)*fino*q3*0.5;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def plasma():
    """Plasma de dominio torcido posterizado en bandas (rojo, turquesa, maiz, oscuro) con
    bordes blancos finos que chispean con los agudos; el bajo empuja las bandas hacia afuera
    y cada quiebre de agudos corre el escalonado."""
    p = nuevo("Plasma Escalonado")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt*q11;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.015 + 0.12*q1 + 0.25*q10)*dt;
    {acota("fb", DOSPI*10)}
    q20 = fa; q21 = fb;
    q22 = q13*0.05 + time*0.01;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*3.0;
    float2 w = p + 0.7*float2(sin(p.y*1.6 + q20), cos(p.x*1.3 - q20*0.8));
    float v = sin(w.x*1.8 + q20) + sin(w.y*2.2 - q20*0.7) + sin(length(w)*2.6 - q21);
    float t = frac(v*0.22 + q22)*4.0;
    float k = floor(t);
    float f = t - k;
    float3 c = """ + f3(ROJO) + """*0.8*step(k, 0.5);
    c += """ + f3(TURQ) + """*0.8*step(0.5, k)*step(k, 1.5);
    c += float3(0.04, 0.02, 0.06)*step(1.5, k)*step(k, 2.5);
    c += """ + f3(MAIZ) + """*0.8*step(2.5, k);
    c *= 0.45 + 0.55*sin(f*3.14159);
    float borde = smoothstep(0.86, 1.0, abs(f - 0.5)*2.0);
    c += float3(1.0, 1.0, 1.0)*borde*(0.25 + 0.6*q3);
    c = c*0.75 + tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def fractal():
    """IFS en el warp: cada cuadro la pantalla se reduce en tres copias giradas (tintes
    turquesa, rojo, maiz). Cada acento abre el atractor; el giro sigue el zapateado."""
    p = nuevo("Fractal Zapateado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*q11;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.008*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.25*sin(time*0.19);
    q5 = 1.95 - 0.2*q1 - 0.25*q10;
    dd = 0.24 + 0.04*sin(time*0.13);
    q20 = dd*cos(orb);          q21 = dd*sin(orb);
    q22 = dd*cos(orb + 2.094);  q23 = dd*sin(orb + 2.094);
    q24 = dd*cos(orb + 4.189);  q25 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.10 + 0.06*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*3 + q13)*q19*2;
    y = 0.5 + rr*sin(t*4 - q4*2)*q19*2;
    r = 1; g = 0.95; b = 0.85; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q20, q21))*q5;
    float2 d2 = (p - float2(q22, q23))*q5;
    float2 d3 = (p - float2(q24, q25))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(-d3.x*sa - d3.y*ca, d3.x*ca - d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.55, 1.0, 0.95);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.45, 0.45));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.9, 0.5));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*1.4 + GetBlur2(uv)*float3(0.25, 0.6, 0.55);
    c += float3(0.04, 0.015, 0.015);
""" + final(2.0, 0.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def remolino():
    """Chispas sembradas al azar que dos vortices enroscan en filamentos; en 3/4 entra un
    tercer vortice. Rampa de color por intensidad: turquesa profundo -> turquesa -> blanco,
    con vetas rojas en los acentos."""
    p = nuevo("Remolino Sesquialtero")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q20 = 0.5 + 0.24*cos(orb)*q8;            q21 = 0.5 + 0.24*sin(orb)*q9;
    q22 = 0.5 + 0.24*cos(orb + 2.094)*q8;    q23 = 0.5 + 0.24*sin(orb + 2.094)*q9;
    q24 = 0.5 + 0.24*cos(orb + 4.189)*q8;    q25 = 0.5 + 0.24*sin(orb + 4.189)*q9;
    q26 = (0.005 + 0.006*q1 + 0.003*q2 + 0.004*q10)*q11;
    q27 = orb*1.7;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q20; ay = y - q21; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q22; by = y - q23; d2 = bx*bx + by*by + 0.006;
    ex = x - q24; ey = y - q25; d3 = ex*ex + ey*ey + 0.006;
    s = q26;
    dx = s*(-ay/d1 + by/d2 - q12*ey/d3);
    dy = s*(ax/d1 - bx/d2 + q12*ex/d3);
    zoom = 1.003 + 0.02*q1 - 0.01*rad;
    """
    for k in range(2):
        p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    an = q27*{1 + k} + {k*1.57};
    u = (sample - 0.5)*1.9/q19;
    w = 0.08*sin(t*{5 + k*2} + q13) + value1*0.05;
    x = 0.5 + (u*cos(an) - w*sin(an))*q19;
    y = 0.5 + (u*sin(an) + w*cos(an))*q19;
    r = 0.3 + 0.7*q10; g = 1 - 0.6*q10; b = 1 - 0.6*q10;
    a = 0.35 + 0.6*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.988, 0.988) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.3, 0.4, 0.3));
    float rj = saturate(c.r - c.g*0.8)*2.0;
    l = pow(saturate(l*1.5), 1.4)*1.5;
    float3 col = float3(saturate(l*3.0 - 2.0), saturate(l*2.6 - 0.2)*0.9, saturate(l*2.4 - 0.15)*0.85);
    col += """ + f3(ROJO) + """*rj;
    c = col + GetBlur1(uv)*float3(0.05, 0.3, 0.28);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def espirografo():
    """Dos hipotrocoides abiertos (rojo y maiz) que pasan de 6 a 4 lobulos con el compas; eco
    de video en espejo para la simetria doble y un halo turquesa con el desenfoque."""
    p = nuevo("Espirografo Huasteco")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    obj = if(modo, 4, 6);
    nk = if(below(nk, 1), 6, nk);
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q20 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*q11;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va2 = va2 + (0.004 + 0.01*q2)*dt;
    {acota("va2", DOSPI*10)}
    q21 = va2;
    zoom = 1.0 + 0.04*q1 + 0.03*q10;
    rot = 0.01*q11 + 0.02*q2*q11;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q20 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    ccx = 0.12*sin(q21*{fx});
    ccy = 0.06*cos(q21*1.3);
    x = 0.5 + (ccx + px*sc*1.7*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="-0.5", fx="1", r=ROJO[0], g=ROJO[1] + 0.1,
                                           b=ROJO[2])))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="0.25", fx="-1.3", r=MAIZ[0], g=MAIZ[1],
                                           b=MAIZ[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(GetBlur3(uv), float3(0.33, 0.33, 0.33));
    c += """ + f3(TURQ) + """*l*0.9 + GetBlur1(uv)*0.2;
""" + final(1.2) + "\n}"
    return p


PRESETS = [caleidoscopio, falsete, tunel, moire, plasma, fractal, remolino, espirografo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
