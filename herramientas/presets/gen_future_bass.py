"""Genera los presets projectK de Future Bass (future bass, melodic bass, kawaii bass).

Uso: python gen_future_bass.py   -> regenera todo en presets_projectK/Future Bass

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: rosa algodon, celeste, amarillo pastel y blanco lavanda sobre fondo oscuro;
- el caracter del movimiento: las supersierras del acorde "se abren" despues de cada golpe
  (apertura = 1 - envolvente lenta del golpe: crece de 0 a 1 y vuelve a cerrarse en el siguiente);
- la respuesta al ritmo: explosiones SUAVES de color en cada golpe (bloom del color del acorde,
  nunca destello blanco de pantalla completa) y chispas finas con los agudos.

Sincronia comun (ver ritmo()):
  q1 graves (caida media)  -> escala/zoom/brillo;   q2 medios -> giro y forma;
  q3 agudos (caida corta)  -> chispas y detalle fino;
  q6 contador de golpes (0..239), q7 envolvente lenta del ultimo golpe, q10 apertura (1 - q7),
  q20..q22 color del acorde actual (rosa -> celeste -> amarillo -> lavanda, cambia en cada golpe
  y se funde suave), q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
Todas las caidas van normalizadas por fps (pow(k, dt), dt = 60/fps).

Tecnicas (una distinta por preset):
  1. Abanico de Sierras    - rayos polares con perfil de diente de sierra que se abren en abanico
                             tras cada golpe; el warp los empuja hacia fuera (estela radial).
  2. Floracion Pastel      - feedback liquido (remolino per_pixel) doblado en caleidoscopio de 6
                             pliegues con centro que deambula; bloom del color del acorde.
  3. Chispas de Algodon    - nube de chispas (puntos, angulo aureo) que estalla desde el centro con
                             cada golpe y se frena al abrirse; zoom de feedback deja colas suaves.
  4. Plasma Nube           - plasma de senos cruzados en el comp con rampa pastel por umbral
                             (manchas suaves sobre oscuro) y destellos de ruido con los agudos.
  5. Espirografo Celeste   - dos hipotrocoides de razon no entera (rosa y celeste) con eco de video
                             en espejo; los medios tuercen y el golpe abre el brazo.
  6. Moire Desafinado      - tres rejillas de diente de sierra casi iguales (como voces desafinadas
                             de un supersaw): sus batidos forman moire; el bajo abre el desafine.
  7. Tunel Azucarado       - tunel procedural (1/r, angulo) con anillos de sierra torcidos en espiral;
                             el golpe acelera el viaje y abre un halo pastel en el fondo.
  8. Fractal de Acordes    - sistema de funciones iteradas en el warp (cuatro copias giradas de la
                             pantalla), cada una con un tono del acorde; el golpe lo abre y los medios
                             lo giran.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

GENERO = "Future Bass"
CARPETA = os.path.join(RAIZ, "presets_projectK", GENERO)
DOSPI = 6.2832

# Paleta del acorde: rosa algodon, celeste, amarillo pastel, blanco lavanda.
PALETA = [(1.0, 0.52, 0.80), (0.45, 0.80, 1.0), (1.0, 0.90, 0.45), (0.88, 0.82, 1.0)]


def ritmo(kb=0.84, km=0.88, kt=0.72, kg=0.93, refr=0.16, umbral=1.22):
    """Bloque per_frame comun. Ver docstring del modulo para el significado de las q."""
    sel = []
    for k in range(3):
        sel.append(" + ".join(f"equal(ci,{i})*{PALETA[i][k]}" for i in range(4)))
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.08, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.18, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kg}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = 1 - vg;
    ci = cuenta % 4;
    tr = {sel[0]}; tgr = {sel[1]}; tb = {sel[2]};
    kc = min(0.12*dt, 1);
    cr = if(equal(cr, 0), 1, cr + (tr - cr)*kc);
    cgg = if(equal(cgg, 0), 0.52, cgg + (tgr - cgg)*kc);
    cb = if(equal(cb, 0), 0.8, cb + (tb - cb)*kc);
    q20 = cr; q21 = cgg; q22 = cb;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.3, pulso=0.2):
    """Cierre del comp: explosion suave del color del acorde (bloom tenido, no blanco) y mapeo
    exponencial que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c += GetBlur2(uv)*float3(q20, q21, q22)*0.35*q7;
    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def abanico():
    """Rayos polares con perfil de diente de sierra (borde duro y rampa suave). Tras cada golpe
    el abanico se abre: el numero de rayos visibles y su alcance crecen con la apertura (q10);
    el warp hace zoom hacia fuera y deja estelas radiales tenidas."""
    p = nuevo("Abanico de Sierras")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sign(sin(time*0.07) + 0.3);
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = 0.5 + 0.45*q10 + 0.2*q1;
    q11 = 0.06*sin(time*0.19); q12 = 0.04*cos(time*0.23);
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*(0.975 - 0.02*q1)).xyz;
    ret = c*float3(0.96, 0.95, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q11, q12);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x) + q4 + r*0.5*sin(q4*0.3);
    float n = a*12.0/6.28318;
    float s = frac(n);
    float diente = pow(s, 4.0);
    float id = n - s;
    float t = frac(id*0.25);
    float3 c1 = lerp(float3(1.0, 0.52, 0.8), float3(0.45, 0.8, 1.0), step(0.25, t));
    float3 col = lerp(c1, float3(1.0, 0.9, 0.45), step(0.5, t));
    col = lerp(col, float3(0.88, 0.82, 1.0), step(0.75, t));
    float alcance = smoothstep(q5 + 0.1, q5 - 0.3, r)*smoothstep(0.02, 0.1, r);
    float sierra = frac(r*9.0 - q4*3.0);
    float3 c = col*diente*alcance*(0.5 + 0.5*sierra)*(0.9 + 0.8*q1);
    float2 nz = uv*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    float ch = step(0.93, tex2D(sampler_noise_lq, nz).x)*alcance*q3;
    c += float3(1.0, 0.95, 1.0)*ch*0.8;
    c += tex2D(sampler_main, uv).xyz*0.9 + GetBlur1(uv)*float3(0.2, 0.16, 0.24);
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def floracion():
    """Feedback liquido: remolino per_pixel que se tuerce con los medios arrastra un trazo de
    espectro; el comp dobla la imagen en 6 pliegues espejo con centro errante."""
    p = nuevo("Floracion Pastel")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2 + 0.02*q1)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q11 = 0.08*sin(fa*0.31) + 0.04*sin(time*0.17);
    q12 = 0.05*cos(fa*0.27);
    zoom = 1.025 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - time*1.5) + 0.06*q2*cos(ang*3 + time*0.8);
    zoom = zoom + 0.04*sin(rad*12 - time*2.5)*(0.3 + q1);
    """
    p.olas.append(Ola(samples=180, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2) + 0.08*q10;
    x = 0.5 + rr*cos(t + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    k = 0.5 + 0.5*sin(t*2 + q4*3);
    r = 1 - 0.55*k; g = 0.52 + 0.28*k; b = 0.8 + 0.2*k;
    a = 0.75;
    """))
    p.olas.append(Ola(samples=100, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.22 + 0.04*value1)*cos(t*3 - q4)*sin(t + q4*0.2)*q19*1.4;
    y = 0.5 + (0.18 + 0.04*value1)*sin(t*2 + q4*0.7)*q19;
    r = 1; g = 0.9; b = 0.45; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.955 - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q11, q12);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.15;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p*aspect.yx + float2(q11, q12)*0.5;
    float3 c = tex2D(sampler_main, u).xyz*(0.85 + 0.5*q1) + GetBlur1(u)*0.35;
""" + final(1.25) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def chispas():
    """Explosion suave de chispas: 500 puntos repartidos por angulo aureo salen del centro con
    cada golpe (el radio sigue a la apertura con frenado), el zoom de feedback las estira en
    colas y el comp las envuelve en un halo del color del acorde."""
    p = nuevo("Chispas de Algodon")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo(kg=0.95) + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = 1 - pow(q7, 1.6);
    q11 = 0.5 + 0.08*sin(time*0.21)*q8; q12 = 0.5 + 0.05*cos(time*0.17)*q9;
    cx = q11; cy = q12;
    """
    p.pixel = """
    zoom = 1.012 + 0.03*q7 + 0.01*rad;
    rot = (0.01 + 0.03*q2)*(1 - rad);
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, puntos=True, smoothing=0.0,
                      por_punto="""
    n = sample*500;
    u = n*0.61803 - int(n*0.61803);
    an = n*2.39996 + q4 + q6*0.7;
    rr = (0.05 + (0.1 + 0.55*sqrt(u))*q5) + value1*0.01;
    x = q11 + rr*cos(an)*q19*1.4;
    y = q12 + rr*sin(an)*q19;
    k = int(n) % 4;
    r = if(equal(k,1), 0.45, 1); g = if(equal(k,0), 0.52, if(equal(k,1), 0.8, if(equal(k,2), 0.9, 0.85)));
    b = if(equal(k,2), 0.45, if(equal(k,0), 0.8, 1));
    a = (0.2 + 0.75*q7 + 0.4*q3*u)*(1 - 0.5*u);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*0.5 + GetBlur3(uv)*float3(q20, q21, q22)*0.3;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma():
    """Plasma de senos cruzados: el valor se corta por umbral en manchas pastel separadas por
    oscuro; el bajo hincha las manchas y su brillo, los medios mueven el campo y los agudos
    encienden destellos de ruido en los bordes."""
    p = nuevo("Plasma Nube")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.004 + 0.02*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q11 = 0.6 - 0.25*q1 - 0.1*q7;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*7.0 + q4) + sin(d.y*8.0 - q4*0.7) + sin(length(d - float2(0.3*sin(q5), 0.2*cos(q5*1.3)))*12.0 - q4*1.5)
            + sin((d.x - d.y)*6.0 + q5*2.0);
    float banda = frac(v*0.9 + q5*0.3);
    float mancha = smoothstep(q11 - 0.25, q11, banda)*smoothstep(1.0, 0.85, banda);
    float borde = pow(saturate(1.0 - abs(banda - q11)*12.0), 3.0);
    float t = 0.5 + 0.5*sin(v*0.9 + q5*0.6);
    float3 rosa = float3(1.0, 0.52, 0.8);
    float3 cel = float3(0.45, 0.8, 1.0);
    float3 ama = float3(1.0, 0.9, 0.45);
    float3 col = lerp(lerp(rosa, cel, smoothstep(0.2, 0.45, t)), ama, smoothstep(0.6, 0.85, t));
    col = lerp(col, float3(q20, q21, q22), 0.3*q7);
    float2 nz = uv*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    float ch = step(0.9, tex2D(sampler_noise_lq, nz).x)*borde*q3;
    float3 c = col*(mancha*(0.22 + 0.3*q1) + borde*0.45) + float3(1.0, 0.97, 1.0)*ch;
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def espirografo():
    """Dos hipotrocoides de razon no entera que cruzan el centro: rosa y celeste. Eco de video
    girado 180 grados (simetria doble); los medios tuercen la fase, el golpe abre el brazo."""
    p = nuevo("Espirografo Celeste")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=3)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = 3.7 + 1.4*sin(time*0.04);
    q11 = 1.1 + 0.25*q10 + 0.15*sin(time*0.07);
    zoom = 1.0 + 0.04*q1;
    rot = 0.01*sin(time*0.2) + 0.03*q2;
    """
    p.pixel = """
    rot = rot + 0.025*sin(rad*6 - time*1.1)*(0.4 + q2);
    """
    for i, (cr, cg, cb) in enumerate(((1.0, 0.52, 0.8), (0.45, 0.8, 1.0))):
        ox, oy = ((0.04, -0.02), (-0.04, 0.025))[i]
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{7 + i*4} + q4*{0.3 + i*0.2};
    k = q5 + {i*0.65};
    d = (k - 1)*q11;
    s = (0.32 + 0.06*q1)*{1.0 - i*0.12}*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + ({ox} + px*(1 + 0.12*value1)*1.35)*q19;
    y = 0.5 + ({oy} + py*(1 + 0.12*value1))*q19;
    r = {cr}; g = {cg}; b = {cb};
    a = 0.07 + 0.12*q1 + 0.08*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.91 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15;
""" + final(1.0) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def moire():
    """Tres rejillas de diente de sierra (rosa, celeste, amarillo) con frecuencia y angulo casi
    iguales, como las voces desafinadas de un supersaw: sus batidos forman franjas de moire.
    El bajo abre el desafine (franjas mas apretadas), los medios giran el conjunto."""
    p = nuevo("Moire Desafinado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI*10)}
    ph = ph + (0.01 + 0.06*q1)*dt;
    {acota("ph", 100)}
    q4 = gi; q5 = ph;
    q11 = 0.03 + 0.06*q1 + 0.04*q7;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float fq = 28.0*clamp(texsize.y/600.0, 0.5, 1.0);
    float a1 = q4;
    float a2 = q4 + q11;
    float a3 = q4 - q11*1.3;
    float r = length(d);
    float s1 = frac(dot(d, float2(cos(a1), sin(a1)))*fq + q5);
    float s2 = frac(dot(d, float2(cos(a2), sin(a2)))*fq*(1.0 + q11*0.5) - q5*0.7);
    float s3 = frac((r + dot(d, float2(cos(a3), sin(a3)))*0.3)*fq*0.8 + q5*0.5);
    float3 c = float3(1.0, 0.52, 0.8)*pow(s1, 6.0) + float3(0.45, 0.8, 1.0)*pow(s2, 6.0)
             + float3(1.0, 0.9, 0.45)*pow(s3, 8.0)*0.8;
    c *= 0.35 + 0.35*q1 + 0.25*q7;
    float2 nz = uv*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += float3(1.0, 0.97, 1.0)*step(0.96, tex2D(sampler_noise_lq, nz).x)*q3*0.7;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.1) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def tunel():
    """Tunel procedural (1/r, angulo): anillos con perfil de diente de sierra torcidos en espiral,
    color por anillo en la paleta del genero; el golpe acelera el viaje y abre un halo pastel."""
    p = nuevo("Tunel Azucarado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.4 + 2.0*q1 + 0.8*q7)/max(fps, 15);
    {acota("via", 40)}
    tw = tw + (0.15 + 0.7*q2)*sign(sin(time*0.08) + 0.2)/max(fps, 15);
    {acota("tw", DOSPI*10)}
    q4 = via; q5 = tw;
    q11 = 0.1*sin(time*0.29); q12 = 0.06*cos(time*0.23);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q11, q12);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.4;
    float sierra = pow(frac(z*2.0 + aa*0.477), 8.0);
    float rayo = pow(abs(sin(aa*3.0)), 30.0)*0.5;
    float id = floor(z*2.0 + aa*0.477);
    float t = frac(id*0.25);
    float3 col = lerp(float3(1.0, 0.52, 0.8), float3(0.45, 0.8, 1.0), step(0.25, t));
    col = lerp(col, float3(1.0, 0.9, 0.45), step(0.5, t));
    col = lerp(col, float3(0.88, 0.82, 1.0), step(0.75, t));
    float niebla = saturate(r*3.0 - 0.08);
    float3 c = col*(sierra*0.8 + rayo)*niebla*(0.55 + 0.7*q1);
    c += float3(q20, q21, q22)*0.3*q7*saturate(0.12/r - 0.4);
    c += tex2D(sampler_main, uv).xyz*0.35;
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def fractal():
    """Sistema de funciones iteradas en el warp: cada cuadro la pantalla se convierte en cuatro
    copias suyas giradas y reducidas, cada una tenida con un tono del acorde. El atractor se abre
    con cada golpe (escala) y gira con los medios; un anillo pequeno lo siembra."""
    p = nuevo("Fractal de Acordes")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.008*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.4*sin(time*0.13);
    q5 = 1.85 - 0.25*q1 - 0.12*q10;
    dd = 0.26 + 0.04*sin(time*0.11);
    q11 = dd*cos(orb);           q12 = dd*sin(orb);
    q13 = dd*cos(orb + 1.5708);  q14 = dd*sin(orb + 1.5708);
    q15 = dd*cos(orb + 3.1416);  q16 = dd*sin(orb + 3.1416);
    q17 = dd*cos(orb + 4.7124);  q23 = dd*sin(orb + 4.7124);
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.07 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = q20; g = q21; b = q22; a = 0.8;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q11, q12))*q5;
    float2 d2 = (p - float2(q13, q14))*q5;
    float2 d3 = (p - float2(q15, q16))*q5;
    float2 d4 = (p - float2(q17, q23))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(-d4.x*sa - d4.y*ca, d4.x*ca - d4.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.75, 0.9);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.7, 0.92, 1.0));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.95, 0.7));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.95, 0.9, 1.0));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.6 + GetBlur1(uv)*1.3;
""" + final(1.9).replace("GetBlur2", "GetBlur1") + "\n}"
    return p


PRESETS = [abanico, floracion, chispas, plasma, espirografo, moire, tunel, fractal]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
