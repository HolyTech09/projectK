"""Genera los presets projectK de Hardstyle (hardstyle, rawstyle, euphoric, hardcore ligero).

Uso: python gen_hardstyle.py   -> regenera todo en presets_projectK/Hardstyle

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: rojo, blanco, negro y ambar (el negro como fondo dominante, el blanco solo en
  nucleos finos, nunca en destellos de pantalla completa);
- el caracter del movimiento: el bombo distorsionado de ~150 BPM es un IMPACTO: cada golpe
  dispara una onda de choque o un salto brusco con caida muy rapida;
- el reverse bass: entre golpe y golpe la imagen se "aspira" en rampa (q5 sube de 0 a 1 en
  ~0.4 s despues de cada bombo) y el siguiente golpe la revienta hacia afuera;
- graves (q1, q7) -> escala/zoom/brillo y ondas de choque; medios (q2) -> giro y forma;
  agudos (q3) -> chispas y detalle fino.

Tecnicas (una por preset):
  1. Onda de Choque        - anillo dibujado en el warp cuyo radio crece con el tiempo desde el
                             golpe; el feedback lo arrastra en estelas que se enrojecen.
  2. Succion Inversa       - rayos radiales de espectro; el feedback se traga la imagen en rampa
                             (reverse bass) y el bombo la escupe hacia fuera.
  3. Caleido Distorsionado - feedback liquido doblado en 6 pliegues; cada golpe gira medio
                             pliegue de golpe (salto de simetria).
  4. Plasma Saturado       - plasma de senos recortado duro (clip = distorsion) y posterizado en
                             escalones negro/rojo/ambar; el bombo sube la ganancia.
  5. Tunel de Impacto      - tunel cuadrado procedural (1/max(|x|,|y|)): cada bombo da un salto
                             de viaje; los medios lo tuercen.
  6. Rejilla Interferida   - moire de dos rejillas lineales que giran una contra otra; el bombo
                             mete una lente de choque que dobla las franjas.
  7. Espirografo Serrado   - dos hipotrocoides de pocos puntos (trazo quebrado) con eco en
                             espejo; el bombo los agranda, los agudos los afilan.
  8. Fractal de Martillo   - sistema de funciones iteradas de 4 copias en el warp: el atractor
                             se contrae en rampa y se abre con cada golpe.

Sincronia comun (ver ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida
normalizada por fps), q4 segundos desde el ultimo bombo (tope 4), q5 rampa de reverse bass
(0 en el golpe -> 1 a los 0.4 s), q6 contador de golpes, q7 envolvente del golpe (caida corta),
q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
En shaders el aspecto sale de texsize (coordenadas en alturas).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Hardstyle")
GENERO = "Hardstyle"
DOSPI = 6.2832


def ritmo(kb=0.74, km=0.85, kt=0.72, refr=0.22, umbral=1.2):
    """Bloque per_frame comun (hardstyle: impacto seco, caida muy rapida)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.3));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q4 = min(time - tg, 4);
    q5 = min(q4/0.4, 1);
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def onda_de_choque():
    """Cada bombo lanza un anillo dentado desde el centro (radio = velocidad * tiempo desde el
    golpe); se dibuja en el warp, asi que el feedback (zoom hacia afuera) lo estira en estelas
    que se enfrian de blanco a ambar y a rojo. Ondulaciones concentricas tenues (fase empujada
    por los graves) mantienen la imagen viva en las partes tranquilas."""
    p = nuevo("Onda de Choque")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q10 = 0.14 + q4*1.5;
    q11 = max(0, 1 - q4*1.4)*min(q4*10, 1);
    q12 = gi;
    ph = ph + (0.25 + 1.5*q1)*dt/60;
    ph = ph - int(ph/20)*20;
    q13 = ph;
    zoom = 1.012 + 0.05*q1;
    rot = 0.006*sin(time*0.27);
    """
    p.pixel = """
    rot = rot + 0.06*sin(rad*16 - time*2)*(0.3 + q2);
    zoom = zoom + 0.05*sin(rad*22 - time*5)*(0.4 + q1)*(0.2 + rad);
    """
    p.warp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x);
    float3 c = tex2D(sampler_main, uv).xyz*float3(0.95, 0.8, 0.6) - 0.012;
    float rr = r + 0.018*sin(a*14.0 + q12*4.0)*(0.3 + q2);
    float w = 0.014 + 0.025*q10;
    float e = (rr - q10)/w;
    float anillo = exp(-e*e)*q11;
    float e2 = (rr - q10*0.72)/(w*0.6);
    float anillo2 = exp(-e2*e2)*q11*0.6;
    c += float3(1.0, 0.7, 0.35)*anillo*0.9 + float3(1.0, 0.2, 0.05)*anillo2;
    float ond = pow(abs(sin((rr*6.0 - q13)*3.14159)), 12.0);
    c += float3(1.0, 0.35, 0.08)*ond*(0.012 + 0.03*q2 + 0.04*q3)*saturate(r*4.0);
    ret = saturate(c);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.15, 0.05);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def succion_inversa():
    """Rayos radiales de espectro (blanco en la base, rojo en la punta). Entre golpes el
    feedback se traga la imagen hacia el centro cada vez mas rapido (rampa del reverse bass);
    el bombo invierte de golpe y la revienta hacia afuera. Los medios enroscan los rayos."""
    p = nuevo("Succion Inversa")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sign(sin(time*0.09) + 0.2);
    {acota("gi", DOSPI)}
    q10 = gi;
    q11 = 0.012 + 0.04*q5*below(q4, 1.2);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.0 + 0.16*q7*(0.5 + rad) - q11*(0.4 + rad);
    rot = (0.03 + 0.06*q2)*(0.9 - rad)*sign(sin(time*0.09) + 0.2);
    """
    p.olas.append(Ola(samples=480, espectro=True, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto="""
    k = int(sample*16);
    u = sample*16 - k;
    an = k*0.3927 + q10;
    rr = 0.05 + u*(0.18 + 0.25*min(q1, 1) + 0.12*value1)/q19;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.85*(1 - u) + 0.1; b = 0.7*(1 - u)*(1 - u);
    a = (0.7 - u*0.4)*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.82, 0.7) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.45, 0.12, 0.04)
             + GetBlur2(uv)*float3(0.2, 0.03, 0.0);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_distorsionado():
    """Feedback liquido (remolino per_pixel) con un trazo de Lissajous anguloso; el comp lo
    dobla en 6 pliegues espejo. Cada bombo gira la simetria medio pliegue de golpe y el
    salto se asienta con una caida rapida: la imagen 'se quiebra' a tiempo."""
    p = nuevo("Caleido Distorsionado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = cuenta*0.5236;
    sal = sal + (obj - sal)*min(0.35*dt, 1);
    fl = fl + (0.005 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q10 = sal - int(sal/{DOSPI})*{DOSPI} + 0.15*sin(fl*0.3);
    q11 = 0.07*sin(fl*0.41);
    q12 = 0.05*cos(fl*0.33);
    q13 = fl;
    zoom = 1.02 + 0.07*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - q13*2) + 0.05*q2*cos(ang*3 + q13);
    zoom = zoom + 0.04*sin(rad*12 - q13*3)*(0.3 + q7);
    """
    p.olas.append(Ola(samples=90, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    s = 0.18 + 0.06*q1 + 0.03*value1;
    x = 0.5 + s*sin(t*3 + q13)*q19*1.3;
    y = 0.5 + s*sin(t*4 - q13*0.7)*q19;
    k = 0.5 + 0.5*sin(t*5 + q13);
    r = 1; g = 0.25 + 0.6*k*k; b = 0.1 + 0.5*k*k*k; a = 0.75;
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    r = 1; g = 0.9; b = 0.75; a = min(q3, 1)*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.1;
    ret = saturate(c*float3(0.95, 0.86, 0.75) - 0.006);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5 - float2(q11, q12))*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q10;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p + float2(q11, q12)*0.5;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*float3(0.6, 0.2, 0.08);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma_saturado():
    """Plasma de senos cruzados que se recorta duro (como el bombo distorsionado) y se
    posteriza en 5 escalones: negro, rojo oscuro, rojo, ambar y un filo blanco fino solo en
    las fronteras altas. El bombo sube la ganancia (mas recorte) y salta la fase."""
    p = nuevo("Plasma Saturado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2 + 0.12*q7)*dt;
    {acota("fa", DOSPI*20)}
    q10 = fa;
    q11 = 1.1 + 2.2*min(q1, 1);
    q12 = 0.35*sin(time*0.17);
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.97).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*3.0;
    float r = length(p);
    float v = sin(p.x*1.3 + q10) + sin(p.y*1.7 - q10*0.8 + q12)
            + sin((p.x - p.y)*1.1 + q10*0.6) + sin(r*2.4 - q10*1.5);
    float s = clamp(v*0.25*q11, -1.0, 1.0);
    float n = s*0.5 + 0.5;
    float e = floor(n*5.0)/4.0;
    float borde = pow(abs(sin(n*5.0*3.14159)), 40.0)*step(0.55, n);
    float3 col = float3(saturate(e*1.8), saturate(e*1.6 - 0.75)*0.9, saturate(e*2.0 - 1.85)*0.6);
    float3 c = col*0.75 + float3(1.0, 0.85, 0.6)*borde*(0.3 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*float3(0.5, 0.15, 0.05);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def tunel_de_impacto():
    """Tunel cuadrado procedural (profundidad = 1/max(|x|,|y|)) con marcos finos y aristas.
    El viaje avanza lento y cada bombo da un salto seco hacia adelante; los medios tuercen
    el tunel. Marcos lejanos en ambar, cercanos en rojo, nucleo blanco solo en el golpe."""
    p = nuevo("Tunel de Impacto")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    viaje = viaje + (0.35 + 2.5*q7*q7 + 1.5*q1)*dt/60;
    {acota("viaje", 40)}
    tw = tw + (0.15 + 0.7*q2)*dt/60*sign(sin(time*0.1) + 0.15);
    {acota("tw", DOSPI*10)}
    q10 = viaje;
    q11 = cos(tw*0.3); q12 = sin(tw*0.3);
    q13 = 0.08*sin(time*0.23); q14 = 0.06*cos(time*0.19);
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.6;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0) - float2(q13, q14);
    d = float2(d.x*q11 - d.y*q12, d.x*q12 + d.y*q11);
    float m = max(abs(d.x), abs(d.y)) + 0.0001;
    float z = 0.18/m + q10;
    float marco = pow(abs(sin(z*3.14159)), 9.0);
    float diag = pow(saturate(1.0 - abs(abs(d.x) - abs(d.y))/m*6.0), 3.0);
    float lado = max(abs(d.x), abs(d.y));
    float fila = pow(abs(sin((d.x + d.y)/m*6.0 + z*0.5)), 30.0)*0.4;
    float niebla = saturate(m*3.2 - 0.05);
    float lum = (marco + diag*0.55 + fila)*niebla;
    float prox = saturate(m*2.0);
    float3 col = lerp(float3(1.0, 0.55, 0.12), float3(1.0, 0.08, 0.03), prox);
    col = lerp(col, float3(1.0, 0.75, 0.4), saturate(q1*0.6));
    float3 c = col*lum*(0.35 + 1.3*min(q1, 1.0));
    c += float3(1.0, 0.9, 0.8)*marco*niebla*min(q1, 1.0)*0.35*(1.0 - prox);
    c += tex2D(sampler_main, uv).xyz*0.35;
""" + final(1.4, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def rejilla_interferida():
    """Moire de dos rejillas de lineas rectas que giran una contra otra (los medios cambian el
    angulo relativo). Cada bombo mete una lente de choque en el centro que dobla y comprime
    las franjas y se relaja rapido. Rojo sobre negro, cruces en ambar, chispas blancas."""
    p = nuevo("Rejilla Interferida")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.002 + 0.012*q2)*dt;
    {acota("ga", DOSPI)}
    q10 = cos(ga); q11 = sin(ga);
    gb = gb - (0.0025 + 0.006*q2)*dt;
    {acota("gb", DOSPI)}
    q12 = cos(gb + 0.3); q13 = sin(gb + 0.3);
    q14 = 26 + 8*q7;
    q15 = 0.9*q7 + 0.3*q1;
    q16 = time*0.4 - int(time*0.4/{DOSPI})*{DOSPI};
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.55;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float r = length(p);
    p *= 1.0 - q15*0.5*exp(-r*r*6.0);
    float fq = q14*clamp(texsize.y/500.0, 0.6, 1.0);
    float g1 = sin(dot(p, float2(q10, q11))*fq + q16);
    float g2 = sin(dot(p, float2(q12, q13))*fq*1.04 - q16*0.7);
    float l1 = pow(abs(g1), 14.0);
    float l2 = pow(abs(g2), 14.0);
    float cruce = l1*l2;
    float mo = 0.5 + 0.5*g1*g2;
    float3 c = float3(0.9, 0.06, 0.02)*(l1 + l2)*0.5 + float3(1.0, 0.6, 0.15)*cruce*(1.0 + q7);
    c += float3(0.35, 0.03, 0.0)*mo*mo*(0.4 + 0.6*q1);
    c += float3(1.0, 0.9, 0.8)*cruce*q3*0.6;
    c += tex2D(sampler_main, uv).xyz*0.4;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def espirografo_serrado():
    """Dos hipotrocoides de razon no entera con pocos puntos: el trazo sale quebrado, con
    picos, no curvo. Eco de video en espejo para una simetria doble; el bombo los agranda de
    golpe y los agudos los vuelven mas dentados. Ambar y rojo, nucleos blancos."""
    p = nuevo("Espirografo Serrado")
    p.base.update(decay=1.0, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q10 = fa;
    q11 = 3.4 + 1.3*sin(time*0.04);
    zoom = 1.0 + 0.06*q7;
    rot = 0.01*sin(time*0.2) + 0.03*q2;
    """
    p.pixel = "rot = rot + 0.025*sin(rad*6 - time)*(0.4 + q2); zoom = zoom - 0.015*rad;"
    for i in range(2):
        col = ("r = 1; g = 0.62 + 0.3*q3; b = 0.18 + 0.4*q3;" if i == 0
               else "r = 1; g = 0.1 + 0.3*q3; b = 0.04 + 0.2*q3;")
        p.olas.append(Ola(samples=150 + i*40, aditiva=True, grueso=False, smoothing=0.0,
                          por_punto=f"""
    t = sample*6.2832*{5 + i*3} + q10*{0.4 + i*0.3};
    k = q11 + {i*0.7};
    dd = (k - 1)*(1.15 + 0.2*q3);
    s = (0.26 + 0.12*q7 + 0.04*q1)*{1.0 - i*0.18}*k/(k - 1 + dd);
    px = s*((k-1)/k*cos(t) + dd/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - dd/k*sin((k-1)*t));
    x = 0.5 + px*q19*1.5*q18 + 0.04*sin(q10*0.3 + {i*2});
    y = 0.5 + py*q19*(1 + 0.12*value1);
    {col}
    g = g + 0.35*min(q1, 1);
    a = 0.2 + 0.6*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.82, 0.7) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.12, 0.04);
    c += GetBlur2(uv)*float3(0.6, 0.35, 0.12)*min(q1, 1.0);
""" + final(1.5, 0.7) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def fractal_de_martillo():
    """Sistema de funciones iteradas en el warp: cada cuadro la pantalla se convierte en 4
    copias suyas giradas y reducidas alrededor de un cuadrado que gira. La escala se encoge en
    rampa entre golpes (el atractor se contrae como el reverse bass) y el bombo lo abre."""
    p = nuevo("Fractal de Martillo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.025*q2)*dt*sign(sin(time*0.11) + 0.2);
    {acota("gi", DOSPI)}
    orb = orb + (0.003 + 0.008*q3)*dt;
    {acota("orb", DOSPI)}
    q10 = gi;
    q11 = 2.05 + 0.2*q5 - 0.5*q7;
    dd = 0.22 + 0.03*sin(time*0.2);
    q12 = dd*cos(orb); q13 = dd*sin(orb);
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.17 + 0.08*q1 + 0.08*value1;
    x = 0.5 + rr*cos(t + q10)*q19*2;
    y = 0.5 + rr*sin(t + q10)*q19*2;
    r = 1; g = 0.6 + 0.35*min(q1, 1); b = 0.35 + 0.4*min(q1, 1); a = 0.8 + 0.2*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q10);
    float sa = sin(q10);
    float2 o1 = float2(q12, q13);
    float2 o2 = float2(-q13, q12);
    float2 d1 = (p - o1)*q11;
    float2 d2 = (p + o1)*q11;
    float2 d3 = (p - o2)*q11;
    float2 d4 = (p + o2)*q11;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(d4.x*ca - d4.y*sa, -d4.x*sa - d4.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.7, 0.45);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.35, 0.2));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.85, 0.7));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(1.0, 0.5, 0.3));
    ret = c*0.995 - 0.001;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*1.1 + GetBlur2(uv)*float3(0.7, 0.15, 0.03);
    c = float3(c.r, c.g*(0.6 + 0.4*min(q1, 1.0)), c.b*0.5);
""" + final(2.9, 0.8) + "\n}"
    return p


PRESETS = [onda_de_choque, succion_inversa, caleido_distorsionado, plasma_saturado,
           tunel_de_impacto, rejilla_interferida, espirografo_serrado, fractal_de_martillo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
