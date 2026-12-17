"""Genera los presets projectK de Gabber (hardcore, gabber, terror, frenchcore).

Uso: python gen_gabber.py   -> regenera todo en presets_projectK/Gabber

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, plasma, moire, recursion, pliegues fractales). Nada figurativo: ni objetos, ni
paisajes, ni texto, ni simbolos. El genero se nota solo en:
- la paleta: amarillo y rojo saturados sobre negro (las estelas se apagan de amarillo a rojo a
  negro, nunca a blanco);
- el caracter del movimiento: 180+ BPM, vibracion intensa y constante (sacudida aleatoria que
  crece con el bombo), caos controlado: todo tiembla pero la imagen no se quema;
- la respuesta al ritmo: bombos distorsionados en rafaga -> envolventes de caida MUY corta y
  periodo refractario de 0.09 s para que cada bombo de la rafaga se vea por separado.

Sincronia comun (ver ritmo()):
- q1 graves (pulso de zoom/escala/brillo), q2 medios (giro/torsion), q3 agudos (chispa fina);
- q4 fase que corre mas rapido con la energia (acotada), q5 golpe contado (1 en el bombo, cae),
- q6 contador de golpes, q7 alterna +1/-1 en cada bombo (sentido que se invierte en rafaga),
- q10/q11 sacudida aleatoria (-0.5..0.5) escalada por (0.15 + q1): la vibracion constante,
- q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.

Las 8 tecnicas (cada una distinta):
  1. Onda de Choque       - anillo dentado (ola) que el feedback expulsa hacia fuera en cada
                            bombo; la estela se apaga de amarillo a rojo a negro.
  2. Tunel Cuadrado       - tunel procedural de norma maxima (seccion cuadrada) en damero
                            rojo/amarillo, que tiembla y se acelera con el bombo (shader comp).
  3. Caleido Rabioso      - feedback que se abre en remolino per_pixel; trazos de
                            espectro dentados doblados en 6 pliegues espejo.
  4. Plasma Hirviente     - plasma posterizado en tres niveles (negro/rojo/amarillo) con el
                            dominio distorsionado por ruido que vibra con los graves.
  5. Interferencia Rota   - moire de dos rejillas lineales que giran a distinta velocidad, con
                            desgarro horizontal por filas en cada bombo.
  6. Espirografo Frenetico- dos epitrocoides rapidas cuyo giro se invierte golpe a golpe; el
                            warp las arrastra en espiral.
  7. Recursion Dentada    - poligonos de contorno fino repetidos al infinito por feedback
                            (zoom + giro que cambia de sentido en cada bombo).
  8. Pliegue Fractal      - pliegues abs() iterados (fractal kaleidoscopico) con torsion por
                            medios y escala por graves, sobre feedback rojo.

Aspecto: en shaders (uv - 0.5)*float2(texsize.x/texsize.y, 1); en olas un circulo de radio R
va con R*q19 en ambos ejes (x ademas *q18 si debe llenar el ancho); en figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Gabber")
GENERO = "Gabber"
DOSPI = 6.2832


def ritmo(kb=0.72, km=0.80, kt=0.66, refr=0.09, umbral=1.18):
    """Bloque per_frame comun: caidas muy cortas (rafagas de bombo a 180+ BPM) normalizadas por fps."""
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
    fa = fa + (0.02 + 0.06*vb + 0.03*vm)*dt;
    fa = fa - int(fa/62.832)*62.832;
    q1 = vb; q2 = vm; q3 = vt;
    q4 = fa; q5 = vg; q6 = cuenta;
    q7 = if(cuenta % 2, 1, -1);
    sac = 0.15 + min(vb, 1);
    q10 = (rand(1000)/1000 - 0.5)*sac;
    q11 = (rand(1000)/1000 - 0.5)*sac;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def final(ganancia=1.4, pulso=0.25):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# Estela que se apaga de amarillo a rojo a negro (verde cae mas rapido; azul casi cero).
APAGADO = "float3(0.97, 0.86, 0.5)"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def onda_choque():
    """Anillo dentado (el espectro lo rasga) que el feedback expulsa hacia fuera en cada bombo.
    La sacudida desplaza el centro del zoom: los anillos viejos tiemblan en capas."""
    p = nuevo("Onda de Choque")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.025 + 0.11*q1;
    rot = 0.01*sin(time*0.4) + 0.03*q2*q7;
    cx = 0.5 + q10*0.03; cy = 0.5 + q11*0.03;
    dx = q10*0.006; dy = q11*0.006;
    """
    p.pixel = """
    zoom = zoom + 0.015*sin(ang*7 + q4*3)*(0.3 + q1);
    """
    p.olas.append(Ola(samples=400, espectro=True, aditiva=True, grueso=True, smoothing=0.1,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.1*q1 + 0.08*value1*(0.4 + q1) + 0.02*sin(t*13 + q4*5);
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    am = equal(q6 % 2, 0);
    r = 1; g = 0.85*am + 0.08*(1 - am) + 0.2*q3; b = 0.05*q3;
    a = 0.55 + 0.45*min(q5, 1);
    """))
    p.olas.append(Ola(samples=200, puntos=True, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto="""
    t = sample*6.2832*3 + q4*2;
    rr = 0.02 + sample*0.6;
    x = 0.5 + rr*cos(t)*q19*q18 + q10*0.02;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.9; b = 0.2; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*""" + APAGADO + """ - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.12, 0.0);
""" + final(2.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def tunel_cuadrado():
    """Tunel de seccion cuadrada (norma maxima) en damero rojo/amarillo: el viaje se acelera con
    cada bombo, las casillas giran con los medios y todo el tubo tiembla con la sacudida."""
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    viaje = viaje + (0.6 + 3.5*q1)/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q12 = viaje;
    tw = tw + (0.1 + 0.9*q2)*q7/max(fps, 15);
    tw = tw - int(tw/62.832)*62.832;
    q13 = tw;
    q14 = 0.1*sin(time*0.37) + q10*0.03;
    q15 = 0.07*cos(time*0.29) + q11*0.03;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0) - float2(q14, q15);
    float cs = cos(q13*0.3);
    float sn = sin(q13*0.3);
    d = float2(d.x*cs - d.y*sn, d.x*sn + d.y*cs);
    float r = max(abs(d.x), abs(d.y)) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.12/r + q12;
    float u = frac(z*1.5);
    float w = frac(a*1.273 + q13*0.2 + z*0.1);
    float chk = abs(step(0.5, u) - step(0.5, w));
    float borde = pow(abs(sin(z*9.4248)), 30.0) + pow(abs(sin(a*12.566)), 40.0);
    float niebla = saturate(r*5.0 - 0.1);
    float3 rojo = float3(1.0, 0.04, 0.0);
    float3 amar = float3(1.0, 0.8, 0.0);
    float3 col = lerp(rojo, amar, chk)*(0.25 + 0.45*chk*min(q1 + 0.3, 1.0));
    col += amar*borde*0.25*(0.3 + q3);
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float3 c = col*niebla + viejo*0.25;
""" + final(1.3, 0.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_rabioso():
    """Feedback que explota hacia fuera con remolino per_pixel: trazos de espectro dentados se
    abren desde el centro y el comp los dobla en 6 pliegues espejo cuyo eje gira con los medios."""
    p = nuevo("Caleido Rabioso")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.012 + 0.07*q1*q7;
    gi = gi + (0.01 + 0.05*q2)*q7*dt;
    gi = gi - int(gi/62.832)*62.832;
    q12 = gi;
    """
    p.pixel = """
    rot = 0.14*sin(rad*5 - q4*2)*(0.5 + q2) + 0.05*sin(ang*3 + q4);
    dx = 0.004*sin(y*20 + time*6)*(0.3 + q1) + q10*0.004;
    dy = 0.004*cos(x*17 - time*5)*(0.3 + q1) + q11*0.004;
    """
    for i in range(2):
        p.olas.append(Ola(samples=256, espectro=True, aditiva=True, grueso=(i == 0), smoothing=0.0,
                          por_punto=f"""
    t = sample;
    an = q4*{0.25 + i*0.15} + {i*1.57} + 0.4*sin(time*{0.7 + i*0.4});
    ll = (t - 0.5)*(1.6 + 0.4*q1);
    off = value{1 + i}*(0.12 + 0.12*q1);
    x = 0.5 + (ll*cos(an) - off*sin(an))*q19*q18;
    y = 0.5 + (ll*sin(an) + off*cos(an))*q19;
    r = 1; g = {'0.82' if i == 0 else '0.1'} + 0.15*q3; b = 0;
    a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.9, 0.5) - 0.005;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q12;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p/float2(asp, 1.0);
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.3, 0.1, 0.0);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma_hirviente():
    """Plasma posterizado: el valor se corta en bandas duras negro/rojo/amarillo. El ruido
    desplaza el dominio con los graves (la imagen hierve y vibra) y los agudos afilan bordes."""
    p = nuevo("Plasma Hirviente")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    pf = pf + (0.3 + 1.6*q1 + 0.5*q2)/max(fps, 15);
    pf = pf - int(pf/62.832)*62.832;
    q12 = pf;
    q13 = 0.02 + 0.06*min(q1, 1);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*3.0;
    float2 n = tex2D(sampler_noise_lq, uv*2.0 + float2(q10, q11)).xy - 0.5;
    p += n*q13*8.0;
    float v = sin(p.x*1.9 + q12) + sin(p.y*2.3 - q12*0.8)
            + sin((p.x - p.y)*1.4 + q12*0.6) + sin(length(p)*2.8 - q12*1.3);
    float f = frac(v*0.35 + q4*0.05);
    float b1 = smoothstep(0.30, 0.33, f)*(1.0 - smoothstep(0.62, 0.65, f));
    float b2 = smoothstep(0.66, 0.69, f)*(1.0 - smoothstep(0.95, 0.98, f));
    float lin = pow(abs(sin(f*18.85)), 40.0);
    float3 c = float3(0.9, 0.03, 0.0)*b1*(0.5 + 0.5*min(q1, 1.0))
             + float3(1.0, 0.78, 0.0)*b2*(0.35 + 0.4*q2)
             + float3(1.0, 0.9, 0.3)*lin*0.25*(0.4 + q3);
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def interferencia_rota():
    """Moire de dos rejillas lineales que giran a distinta velocidad; en cada bombo las filas se
    desgarran horizontalmente (desplazamiento por bandas de ruido) y la frecuencia salta."""
    p = nuevo("Interferencia Rota")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    g1 = g1 + (0.05 + 0.4*q2)/max(fps, 15);
    g2 = g1 + 0.07 + 0.06*sin(time*0.23);
    g1 = g1 - int(g1/62.832)*62.832;
    q12 = g1; q13 = g2;
    q14 = 70 + 25*min(q1, 1);
    q15 = rand(1000)/1000;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fila = tex2D(sampler_noise_lq, float2(q15, uv.y*0.15 + q15)).x - 0.5;
    p.x += fila*0.25*q5;
    float fq = q14*clamp(texsize.y/600.0, 0.5, 1.0);
    float2 d1 = float2(cos(q12), sin(q12));
    float2 d2 = float2(cos(q13), sin(q13));
    float s1 = 0.5 + 0.5*sin(dot(p, d1)*fq);
    float s2 = 0.5 + 0.5*sin(dot(p, d2)*fq*1.04 + q4);
    float m = s1*s2;
    float3 c = float3(1.0, 0.05, 0.0)*s1*(0.3 + 0.35*min(q1, 1.0))
             + float3(1.0, 0.8, 0.0)*smoothstep(0.35, 0.9, m)*(0.4 + 0.4*q3 + 0.3*q2);
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo_frenetico():
    """Dos epitrocoides rapidas (lobulos 5-9) cuyo giro se invierte golpe a golpe; el warp per_pixel
    las arrastra en espiral y la estela se apaga de amarillo a rojo."""
    p = nuevo("Espirografo Frenetico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0 + 0.04*q1;
    rot = 0.05*q7*(0.3 + q2);
    q12 = 5 + (int(q6/16) % 5);
    sp = sp + (0.03 + 0.15*q1)*q7*dt;
    sp = sp - int(sp/62.832)*62.832;
    q13 = sp;
    """
    p.pixel = """
    rot = rot + 0.04*sin(rad*8 - q4*2);
    zoom = zoom + 0.015 + 0.02*rad;
    """
    for i in range(2):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{3 + i*2};
    k = q12 + {i};
    s = (0.2 + 0.07*q1)*{1.0 - i*0.25};
    ph = q13*{1 + i*0.5};
    px = s*(cos(t) - 0.6*cos(k*t + ph));
    py = s*(sin(t) - 0.6*sin(k*t + ph));
    x = 0.5 + (px*1.3 + q10*0.01)*q19*q18 + 0.01*value1;
    y = 0.5 + py*1.3*q19 + q11*0.01;
    r = 1; g = {'0.85' if i == 0 else '0.12'} + 0.1*q3; b = 0.03;
    a = 0.35 + 0.35*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.87, 0.5) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.15, 0.0);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def recursion_dentada():
    """Dos poligonos de contorno fino (triangulo/cuadrado dentados por instancias) repetidos al
    infinito por el feedback: zoom hacia fuera con giro que cambia de sentido en cada bombo."""
    p = nuevo("Recursion Dentada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.07 + 0.06*q1;
    rot = 0.06*q7 + 0.04*q2*q7;
    cx = 0.5 + q10*0.02; cy = 0.5 + q11*0.02;
    """
    p.figuras.append(Figura(lados=3, instancias=3, aditiva=True, borde_grueso=True,
                            a=0.0, a2=0.0, borde_a=1.0, por_cuadro="""
    sides = 3 + (q6 % 2);
    rad = 0.1 + 0.05*q1 + instance*0.02;
    ang = q4*0.5 + instance*0.12;
    x = 0.5 + q10*0.02; y = 0.5 + q11*0.02;
    border_r = 1; border_g = 0.85 - 0.35*instance; border_b = 0;
    tic = above(time*4 - int(time*4), 0.75);
    border_a = max(pow(min(q5, 1), 3), 0.7*tic);
    """))
    p.figuras.append(Figura(lados=6, aditiva=True, borde_grueso=False,
                            a=0.0, a2=0.0, borde_a=0.8, por_cuadro="""
    rad = 0.05 + 0.03*q3;
    ang = -q4*0.8;
    border_r = 1; border_g = 0.06; border_b = 0;
    border_a = 0.8*min(q3, 1)*above(q3, 0.25);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*float3(0.975, 0.9, 0.55) - 0.006);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.8 + GetBlur1(uv)*float3(0.15, 0.03, 0.0);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def pliegue_fractal():
    """Fractal kaleidoscopico: el plano se dobla con abs() y se gira cuatro veces; la torsion
    sigue a los medios y la escala a los graves. Las lineas resultantes se dibujan sobre el
    feedback (warp) que deriva hacia rojo, asi cada bombo deja un eco."""
    p = nuevo("Pliegue Fractal")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    tq = tq + (0.05 + 0.5*q2)*q7/max(fps, 15);
    tq = tq - int(tq/62.832)*62.832;
    q12 = 0.6 + 0.4*sin(tq);
    q13 = cos(q12); q14 = sin(q12);
    q15 = 1.35 + 0.25*min(q1, 1);
    zoom = 1.01 + 0.03*q1;
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*float3(0.92, 0.75, 0.3) - 0.01;
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*1.6 + float2(q10, q11)*0.03;
    float2 o = float2(0.35 + 0.1*sin(q4*0.5), 0.25);
    p = abs(p) - o;
    p = float2(p.x*q13 - p.y*q14, p.x*q14 + p.y*q13)*q15;
    p = abs(p) - o;
    p = float2(p.x*q13 - p.y*q14, p.x*q14 + p.y*q13)*q15;
    p = abs(p) - o;
    p = float2(p.x*q13 - p.y*q14, p.x*q14 + p.y*q13)*q15;
    p = abs(p) - o;
    float l = min(abs(p.x), abs(p.y));
    float lin = saturate(1.0 - l*25.0);
    float3 col = lerp(float3(1.0, 0.05, 0.0), float3(1.0, 0.85, 0.0), saturate(length(p)*1.5));
    ret = max(viejo, col*lin*(0.4 + 0.5*min(q1, 1.0) + 0.2*q3));
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.1, 0.0);
""" + final(1.3) + "\n}"
    return p


PRESETS = [onda_choque, tunel_cuadrado, caleido_rabioso, plasma_hirviente,
           interferencia_rota, espirografo_frenetico, recursion_dentada, pliegue_fractal]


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
