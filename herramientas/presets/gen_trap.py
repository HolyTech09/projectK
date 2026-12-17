"""Genera los presets projectK de Trap (trap, drill, trap latino, phonk lento).

Uso: python gen_trap.py   -> regenera todo en presets_projectK/Trap

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion, fractales). Nada figurativo.
El genero se nota solo en:
- la paleta: morado, rojo, mucho negro y plata (la plata solo en el detalle fino);
- el caracter del movimiento: medio tiempo pesado y lento; el 808 largo y profundo deja una
  cola que dura (q7) y empuja escala/zoom despacio, no a golpes secos;
- la respuesta al ritmo: los hi-hats en tresillo (agudos muy rapidos) son rafagas de detalle
  fino plateado (q3 caida muy corta, q17 densidad de la rafaga), y el simbolo del tresillo
  aparece como simetria de 3 (o 6) pliegues en varias tecnicas.

Las 8 tecnicas:
  1. Onda Larga          - anillos que nacen en cada 808 dibujados en el warp; el feedback los
                           empuja hacia afuera y quedan ecos concentricos que se tuercen.
  2. Tunel Cuadrado      - tunel procedural de distancia cuadrada (max |x|,|y|) que avanza con
                           la cola del 808 y gira con los medios; aristas plata con los hats.
  3. Caleido Trino       - feedback liquido con trazo de espectro doblado en 6 pliegues espejo.
  4. Plasma Nocturno     - plasma casi negro con crestas rojo/morado y curvas de nivel plata.
  5. Espirografo Triple  - tres hipotrocoides girados 120 grados con estela que rota despacio.
  6. Vortice Lento       - remolino per_pixel que arrastra chispas en filotaxis; el sentido se
                           invierte en medio tiempo (cada 2 golpes) de forma suave.
  7. Fractal Sombrio     - fractal de pliegues (abs(p)/dot(p,p) - c) con c que deriva y respira.
  8. Moire Triangular    - tres rejillas de lineas a 60 grados: interferencia de 3 direcciones.

Sincronia comun (ver ritmo()): q1 graves (caida larga), q2 medios, q3 agudos (caida muy corta),
q6 contador de golpes, q7 cola larga del 808, q16 sentido de medio tiempo suavizado (-1..1),
q17 rafaga de hats (densidad de golpes de agudos), q15 fase lenta envuelta.

Aspecto: en shaders con texsize (x se multiplica por ancho/alto); en olas un circulo de radio R
va con R*q19 en los dos ejes (q18 estira en x para llenar el formato ancho).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Trap")
GENERO = "Trap"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.88, kt=0.62, refr=0.28, umbral=1.22):
    """Bloque per_frame comun (trap: 130-150 BPM en medio tiempo, 808 largo, hats rapidos)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.3));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.6, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    v808 = if(golpe, 1, v808*pow(0.965, dt));
    hat = above(treb, max(1.08, treb_att*1.15))*above(time, th + 0.05);
    th = if(hat, time, th);
    raf = min(1.5, raf*pow(0.9, dt) + hat*0.3);
    obj = 1 - 2*(int(cuenta/2) % 2);
    sent = sent + (obj - sent)*min(0.04*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = v808; q16 = sent; q17 = raf;
    fl = fl + (0.003 + 0.008*vb + 0.004*vm + 0.004*v808)*dt;
    fl = fl - int(fl/{DOSPI*10})*{DOSPI*10};
    q15 = fl;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def final(ganancia=1.4, pulso=0.3):
    """Cierre del comp: pulso de brillo con el 808 (graves + cola) y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q7*0.6, 1.3);
    ret = 1.0 - exp(-c*{ganancia});"""


MORADO = "float3(0.5, 0.06, 0.9)"
ROJO = "float3(0.95, 0.05, 0.12)"
PLATA = "float3(0.78, 0.8, 0.9)"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def onda_larga():
    """Cada 808 suelta un anillo en el warp (radio = tiempo desde el golpe); el feedback hace
    zoom hacia afuera con la cola, asi que quedan ecos concentricos rojo -> morado que se
    tuercen con los medios. Granos plata con los hats."""
    p = nuevo("Onda Larga")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = min(time - tg, 3);
    zoom = 1.008 + 0.03*q7 + 0.03*q1;
    rot = 0.004*q16;
    """
    p.pixel = """
    rot = rot + 0.02*sin(ang*3 + q15*2)*q2;
    """
    p.warp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x);
    r += 0.025*sin(a*3.0 + q15*3.0)*(0.3 + q2);
    float r0 = q4*0.45;
    float anillo = exp(-abs(r - r0)*45.0)*(0.3 + 0.9*q7);
    float suave = pow(abs(sin(r*14.0 - q15*6.0)), 30.0)*0.18;
    float3 col = lerp(""" + MORADO + ", " + ROJO + """, q7)*(anillo*1.4 + suave);
    float n = tex2D(sampler_noise_hq, uv*float2(asp, 1.0)*1.3 + rand_frame.xy).x;
    col += """ + PLATA + """*step(1.0 - 0.008*q3 - 0.004*q17, n)*0.6;
    float3 viejo = tex2D(sampler_main, uv).xyz*0.92 - 0.01;
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*(0.3 + 0.5*q7);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def tunel_cuadrado():
    """Tunel de seccion cuadrada (distancia max(|x|,|y|)): franjas rojo/morado que avanzan con
    la cola del 808; el tunel gira con los medios y el sentido de medio tiempo. Las aristas
    diagonales brillan plata con la rafaga de hats."""
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    viaje = viaje + (0.3 + 1.4*q1 + 1.2*q7)/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q4 = viaje;
    gi = gi + (0.1 + 0.5*q2)*q16/max(fps, 15);
    gi = gi - int(gi/62.83)*62.83;
    q5 = gi;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    d -= float2(0.08*sin(q15*0.7), 0.05*cos(q15*0.9));
    float cs = cos(q5);
    float sn = sin(q5);
    float2 e = float2(d.x*cs - d.y*sn, d.x*sn + d.y*cs);
    float r = max(abs(e.x), abs(e.y)) + 0.0001;
    float z = 0.3/r + q4;
    float franja = pow(abs(sin(z*3.14159)), 4.0);
    float alterna = step(0.5, frac(z*0.5));
    float diag = pow(saturate(1.0 - abs(abs(e.x) - abs(e.y))/(r*0.08 + 0.002)), 2.0);
    float3 c = lerp(""" + MORADO + ", " + ROJO + """, alterna)*franja*(0.9 + 0.8*q1);
    c += """ + PLATA + """*diag*(0.1 + 0.6*q3 + 0.3*q17)*franja;
    c *= saturate(r*4.0 - 0.1);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_trino():
    """Feedback liquido: remolino per_pixel lento arrastra un trazo de espectro rojo/morado y
    chispas plata; el comp lo dobla en 6 pliegues espejo (tres pares: el tresillo)."""
    p = nuevo("Caleido Trino")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q15*0.25;
    q5 = 0.08*sin(q15*0.5);
    zoom = 1.015 + 0.03*q1 + 0.03*q7;
    """
    p.pixel = """
    rot = 0.05*sin(rad*7 - time*0.8)*q16 + 0.06*q2*cos(ang*3 + q15);
    zoom = zoom + 0.03*sin(rad*10 - q15*3)*(0.3 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = (0.2 + 0.1*value1*(0.5 + q1) + 0.05*sin(t*3 + q15*2))*q19;
    x = 0.5 + rr*cos(t + q15)*1.3*q18;
    y = 0.5 + rr*sin(t*2 + q15);
    k = 0.5 + 0.5*sin(t*3 + q15*2);
    r = 0.95*k + 0.5*(1 - k); g = 0.05; b = 0.12*k + 0.9*(1 - k);
    a = 0.8;
    """))
    p.olas.append(Ola(samples=120, puntos=True, grueso=False, aditiva=True, smoothing=0.0,
                      por_punto="""
    n = sample*120;
    an = n*2.39996 + q15*3;
    rr = 0.4*sqrt(sample)*q19;
    x = 0.5 + rr*cos(an)*q18;
    y = 0.5 + rr*sin(an);
    r = 0.8; g = 0.82; b = 0.92;
    a = min(q3*1.2 + q17*0.3, 1);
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
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*(0.3 + 0.5*q7);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma_nocturno():
    """Plasma lento de senos sobre negro: los valles quedan negros, las crestas rojo/morado.
    El 808 abre la escala del dominio despacio (respira) y los hats dibujan curvas de nivel
    finas plata encima."""
    p = nuevo("Plasma Nocturno")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo()
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*(3.2/(1.0 + 0.35*q7 + 0.15*q1));
    p += 0.3*q2*float2(sin(p.y*2.0 + q15*2.0), cos(p.x*1.7 - q15*1.5));
    float v = sin(p.x*1.6 + q15*2.0) + sin(p.y*2.2 - q15*1.6)
            + sin((p.x - p.y)*1.4 + q15*1.2) + sin(length(p + float2(sin(q15), cos(q15*1.3)))*3.0 - q15*3.0);
    float cresta = smoothstep(-0.8, 1.8, v);
    float t = 0.5 + 0.5*sin(v*1.5 + q15);
    float3 c = lerp(""" + MORADO + ", " + ROJO + """, t)*cresta*(1.3 + 0.8*q1);
    float lin = pow(abs(sin(v*5.0)), 40.0);
    c += """ + PLATA + """*lin*(0.03 + 0.6*q3 + 0.25*q17)*saturate(1.0 - cresta);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def espirografo_triple():
    """Tres hipotrocoides de razon no entera girados 120 grados entre si (tresillo); el brazo
    crece con el 808 y la estela gira despacio en el sentido de medio tiempo."""
    p = nuevo("Espirografo Triple")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0 + 0.03*q1 + 0.02*q7;
    rot = 0.012*q16 + 0.03*q2;
    q4 = 3.4 + 1.3*sin(time*0.04);
    q5 = 1.1 + 0.25*sin(time*0.07);
    """
    cols = (("0.95", "0.05", "0.15"), ("0.55", "0.06", "0.95"), ("0.8", "0.82", "0.92"))
    for i in range(3):
        r, g, b = cols[i]
        alfa = "0.03 + 0.22*q1 + 0.05*q7" if i < 2 else "0.02 + 0.35*q3 + 0.1*q17"
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*9 + q15*{0.4 + i*0.1};
    k = q4 + {i*0.35};
    dd = (k - 1)*q5;
    s = (0.24 + 0.05*q1 + 0.04*q7)*k/(k - 1 + dd);
    px = s*((k-1)/k*cos(t) + dd/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - dd/k*sin((k-1)*t));
    an = {i*2.0944} + q15*0.3;
    ex = px*cos(an) - py*sin(an);
    ey = px*sin(an) + py*cos(an);
    x = 0.5 + ex*(1 + 0.1*value1)*q19*1.5*q18;
    y = 0.5 + ey*(1 + 0.1*value1)*q19*1.5;
    r = {r}; g = {g}; b = {b};
    a = {alfa};
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.0 + GetBlur1(uv)*(0.1 + 0.4*q7);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def vortice_lento():
    """Remolino per_pixel excentrico que arrastra chispas en filotaxis (rojo y morado); el
    sentido del giro se invierte suave cada 2 golpes (medio tiempo) y el 808 traga la espiral
    hacia adentro con su cola. Chispas plata con los hats."""
    p = nuevo("Vortice Lento")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = 0.5 + 0.15*sin(time*0.13 + q15*0.1);
    q5 = 0.5 + 0.1*cos(time*0.11);
    cx = q4; cy = q5;
    """
    p.pixel = """
    ddx = (x - q4)*1.6; ddy = y - q5;
    dd = sqrt(ddx*ddx + ddy*ddy);
    rot = q16*(0.04 + 0.05*q2)*(1.1 - dd);
    zoom = 0.99 - 0.02*q7 - 0.015*q1 + 0.01*dd;
    dx = 0.003*sin(y*14 + time*2)*q3;
    """
    for i, (r, g, b) in enumerate((("0.95", "0.05", "0.15"), ("0.55", "0.06", "0.95"))):
        p.olas.append(Ola(samples=360, puntos=True, grueso=True, aditiva=True, smoothing=0.0,
                          por_punto=f"""
    n = sample*360;
    an = n*2.39996 + q15*{0.8 + i*0.5} + {i*1.7};
    u = n*0.61803 - int(n*0.61803);
    rr = (0.12 + 0.36*sqrt(u))*(0.9 + 0.3*q1)*q19*1.4;
    x = q4 + rr*cos(an)*q18;
    y = q5 + rr*sin(an);
    hi = above(u, 0.85)*q3;
    r = {r}*(1 - hi) + 0.8*hi; g = {g}*(1 - hi) + 0.82*hi; b = {b}*(1 - hi) + 0.92*hi;
    a = 0.4 + 0.5*q1 + 0.2*q7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.965 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*(0.5 + 0.6*q1);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def fractal_sombrio():
    """Fractal de pliegues (p = abs(p)/dot(p,p) - c) con c que deriva con la fase y los
    medios; el 808 hace zoom hacia dentro con su cola. Brillo por trampa de orbita: rojo y
    morado sobre negro, y destellos plata donde la orbita pasa muy cerca (con los hats)."""
    p = nuevo("Fractal Sombrio")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = 0.72 + 0.08*sin(q15*0.7) + 0.04*q2;
    q5 = 0.55 + 0.08*cos(q15*0.5);
    q10 = cos(q15*0.2*q16 + q15*0.1); q11 = sin(q15*0.2*q16 + q15*0.1);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*(1.6/(1.0 + 0.4*q7 + 0.2*q1));
    p = float2(p.x*q10 - p.y*q11, p.x*q11 + p.y*q10);
    float2 c0 = float2(q4, q5);
    float tr = 10.0;
    float acc = 0.0;
    p = abs(p)/dot(p, p) - c0; tr = min(tr, abs(p.x*p.y)); acc += exp(-length(p)*1.5);
    p = abs(p)/dot(p, p) - c0; tr = min(tr, abs(p.x*p.y)); acc += exp(-length(p)*1.5);
    p = abs(p)/dot(p, p) - c0; tr = min(tr, abs(p.x*p.y)); acc += exp(-length(p)*1.5);
    p = abs(p)/dot(p, p) - c0; tr = min(tr, abs(p.x*p.y)); acc += exp(-length(p)*1.5);
    p = abs(p)/dot(p, p) - c0; tr = min(tr, abs(p.x*p.y)); acc += exp(-length(p)*1.5);
    p = abs(p)/dot(p, p) - c0; tr = min(tr, abs(p.x*p.y)); acc += exp(-length(p)*1.5);
    float t = saturate(acc/4.0);
    float3 c = lerp(""" + MORADO + ", " + ROJO + """, t)*pow(t, 1.5)*(0.8 + 0.8*q1);
    c += """ + PLATA + """*exp(-tr*60.0)*(0.08 + 0.7*q3 + 0.2*q17);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def moire_triangular():
    """Tres rejillas de lineas finas a 0, 60 y 120 grados que giran despacio y a distinto
    ritmo: su interferencia arma un moire triangular cambiante. El 808 aprieta la frecuencia
    (respira) y los medios desfasan; los nodos donde coinciden las tres brillan plata."""
    p = nuevo("Moire Triangular")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q15*0.15;
    q5 = 26 + 6*q7 + 4*q1;
    ph = ph + (0.4 + 2*q2)/max(fps, 15)*q16;
    ph = ph - int(ph/62.83)*62.83;
    q10 = ph;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q5*1.6*clamp(texsize.y/600.0, 0.5, 1.0);
    float a1 = q4;
    float a2 = q4*1.07 + 2.0944;
    float a3 = q4*0.93 + 4.1888;
    float l1 = sin(dot(p, float2(cos(a1), sin(a1)))*fq + q10);
    float l2 = sin(dot(p, float2(cos(a2), sin(a2)))*fq*1.02 - q10*0.7);
    float l3 = sin(dot(p, float2(cos(a3), sin(a3)))*fq*0.98 + q10*0.4);
    float v = (l1 + l2 + l3)/3.0;
    float f1 = pow(abs(l1), 14.0);
    float f2 = pow(abs(l2), 14.0);
    float f3 = pow(abs(l3), 14.0);
    float banda = f1 + f2 + f3;
    float nodo = f1*f2*f3*4.0;
    float3 col = lerp(""" + ROJO + ", " + MORADO + """, 0.5 + 0.5*sin(v*3.0 + q15));
    float3 c = col*banda*(0.6 + 0.7*q1);
    c += """ + PLATA + """*nodo*(0.2 + 1.2*q3 + 0.4*q17);
    c *= 0.6 + 0.4*sin(length(p)*3.0 - q15*2.0);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


PRESETS = [onda_larga, tunel_cuadrado, caleido_trino, plasma_nocturno, espirografo_triple,
           vortice_lento, fractal_sombrio, moire_triangular]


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
