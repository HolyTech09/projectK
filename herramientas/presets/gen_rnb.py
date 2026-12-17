"""Genera los presets projectK de RnB (R&B contemporaneo, neo soul, slow jam, quiet storm).

Uso: python gen_rnb.py   -> regenera todo en presets_projectK/RnB

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
instrumentos, ni personas, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: vino profundo, rosa dorado y morado (sin blanco puro);
- el movimiento: sensual y suave, groove lento; las curvas se deslizan como melismas (fase que
  se adelanta y se atrasa con los medios, nunca saltos bruscos);
- el ritmo: el bajo es un empuje redondo (escala, zoom y brillo con caida larga), los medios
  (voz, teclados) doblan y deslizan las curvas, los agudos (hi-hats, platillos) dejan un brillo
  fino de rosa dorado.

Las 8 tecnicas:
  1. Seda Deslizante      - dos cintas de lissajous que se deslizan una sobre otra; el feedback
                            las arrastra hacia arriba ondulando (estelas de seda).
  2. Remolino Aterciopelado - un solo vortice lento per_pixel que enrosca un anillo de chispas
                            en brazos espirales largos.
  3. Caleido de Vino      - feedback liquido (flujo per_pixel) doblado en 6 pliegues espejo en
                            el comp, con giro lento del caleidoscopio.
  4. Plasma de Terciopelo - plasma procedural suave en el comp (bandas anchas vino/morado con
                            crestas rosa dorado) sobre estela tenue.
  5. Melisma Espiral      - espirografo (epitrocoide de razon no entera) que desliza su fase con
                            los medios y nunca se cierra; eco de video espejado.
  6. Moire Purpura        - interferencia de dos fuentes de anillos que orbitan despacio.
  7. Tunel de Satin       - tunel procedural (1/r, angulo) con giro torcido y bandas lentas.
  8. Eco de Oro Rosa      - poligonos de contorno fino anidados por zoom + giro del feedback
                            (recursion), con deriva de tono rosa -> morado.

Sincronia (ver ritmo()): q1 graves (empuje, caida larga), q2 medios, q3 agudos, q6 cuenta de
golpes, q7 envolvente del ultimo golpe, q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor
de ancho. Caidas normalizadas por fps (pow(k, dt) con dt = 60/fps). q17 es el "melisma": una fase
que avanza despacio siempre y se acelera/retrasa suavemente con la voz (medios).

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas
un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "RnB")
GENERO = "RnB"
DOSPI = 6.2832


def ritmo(kb=0.89, km=0.92, kt=0.80, refr=0.28, umbral=1.2):
    """Bloque per_frame comun (RnB: groove lento, empujes redondos con caida larga).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho, q17 fase melisma.
    Variables: dt, golpe, tg.
    """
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
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    mel = mel + (0.006 + 0.025*vm + 0.006*sin(time*0.37))*dt;
    mel = mel - int(mel/{DOSPI*20})*{DOSPI*20};
    q17 = mel;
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


# ---------------------------------------------------------------------------
def seda_deslizante():
    """Dos cintas de lissajous (rosa dorado y morado) que se deslizan una sobre otra; el
    feedback las sube ondulando y deja estelas de seda que viran al vino."""
    p = nuevo("Seda Deslizante")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q17;
    zoom = 1.006 + 0.03*q1;
    rot = 0.004*sin(q17*0.5);
    """
    p.pixel = """
    dx = 0.006*sin(y*6 + q4*1.3);
    dy = -0.003 - 0.004*q1;
    """
    cinta = """
    t = sample*6.2832;
    s = 0.85 + 0.3*q1;
    u = sin(t*{a} + q4*{v}) + 0.15*sin(t*7 - q4);
    w = sin(t*{b} - q4*0.6*{v} + 0.4*sin(q4*0.3)) + value1*0.08;
    x = 0.5 + u*0.42*q18*s*q19;
    y = 0.5 + w*0.36*s*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb};
    a = 0.55 + 0.3*min(q1, 1);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, smoothing=0.5,
                      por_punto=cinta.format(a="1", b="2", v="1", r="1", g="0.6", bb="0.5")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, smoothing=0.5,
                      por_punto=cinta.format(a="3", b="2", v="-0.7", r="0.65", g="0.15", bb="0.95")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.88, 0.94) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.1, 0.3);
    c += float3(0.05, 0.004, 0.03);
""" + final(1.3) + "\n}"
    return p


def remolino_aterciopelado():
    """Un vortice lento en el centro enrosca un anillo de chispas en brazos espirales largos;
    el bajo aprieta el vortice y los medios cambian su torsion."""
    p = nuevo("Remolino Aterciopelado")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q17;
    q10 = 0.5 + 0.06*sin(q17*0.4)*q8;
    q11 = 0.5 + 0.05*cos(q17*0.3)*q9;
    q12 = (0.025 + 0.05*q1 + 0.03*q2)*(0.8 + 0.2*sin(q17*0.2));
    zoom = 1.0;
    """
    # giro diferencial (mas rapido en el centro): las chispas se enroscan en brazos espirales
    p.pixel = """
    ax = (x - q10)/q8; ay = (y - q11)/q9; d = sqrt(ax*ax + ay*ay);
    cx = q10; cy = q11;
    rot = q12*max(1.2 - d*1.6, 0.1);
    zoom = 0.988 - 0.025*q1;
    """
    p.olas.append(Ola(samples=700, aditiva=True, grueso=True, puntos=True, por_punto="""
    an = rand(1000)*0.00628318;
    rr = 0.06 + rand(1000)*0.00042;
    x = 0.5 + rr*cos(an)*q8*1.6;
    y = 0.5 + rr*sin(an)*q9*1.6;
    k = rand(2);
    r = if(k, 1, 0.6); g = if(k, 0.62, 0.15) + 0.2*q3; b = if(k, 0.48, 1);
    a = 0.6 + 0.4*min(q1 + 0.3*q2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.95, 0.975) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.5, 0.06, 0.35);
    c = float3(c.r, c.g*0.8, c.b*0.95) + float3(0.05, 0.005, 0.035);
""" + final(1.6, 0.45) + "\n}"
    return p


def caleido_de_vino():
    """Feedback liquido (flujo per_pixel suave) doblado en 6 pliegues espejo en el comp; el
    caleidoscopio gira con el melisma y el bajo hace respirar el centro."""
    p = nuevo("Caleido de Vino")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = q17*0.15;
    zoom = 1.01 + 0.03*q1;
    """
    p.pixel = """
    dx = 0.006*sin(y*8 + q4*1.4) + 0.003*sin(rad*12 - q4);
    dy = 0.006*cos(x*7 - q4) + 0.003*cos(ang*2 + q4);
    rot = 0.01*sin(rad*5 - q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*sin(t*2 + q4) + 0.06*q1 + value1*0.04;
    x = 0.5 + (0.25*sin(q4*0.7) + rr*cos(t*3 + q4))*q19*1.3;
    y = 0.5 + (0.15*cos(q4*0.5) + rr*sin(t*2 - q4))*q19;
    r = 1; g = 0.55 + 0.3*q3; b = 0.45; a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.93, 0.975) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = 1.0472;
    a = a - s*floor(a/s);
    a = abs(a - s*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.4, 0.08, 0.35);
    c = float3(c.r, c.g*0.75, c.b*0.9) + float3(0.06, 0.0, 0.04);
""" + final(1.4) + "\n}"
    return p


def plasma_de_terciopelo():
    """Plasma procedural suave en el comp: bandas anchas que se deslizan entre vino y morado,
    con crestas finas de rosa dorado que encienden los agudos."""
    p = nuevo("Plasma de Terciopelo")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fb = fb + (0.008 + 0.04*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = q17; q5 = fb;
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t + q4)*q19*q18*1.6;
    y = 0.5 + (0.3*sin(t*2 - q4*0.7) + value1*0.06)*q19;
    r = 1; g = 0.7; b = 0.55; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*float3(0.94, 0.85, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*3.0 + q4) + sin(d.y*4.0 - q4*0.7 + sin(d.x*2.0 + q4*0.5))
            + sin(length(d - float2(0.3*sin(q4*0.3), 0.0))*7.0 - q5);
    float suave = 0.5 + 0.5*sin(v*1.3);
    float cresta = pow(abs(sin(v*2.0 + q4*0.3)), 14.0);
    float3 pal = lerp(float3(0.32, 0.02, 0.12), float3(0.36, 0.08, 0.5), suave);
    float3 c = pal*(0.55 + 0.35*q1) + float3(1.0, 0.62, 0.5)*cresta*(0.25 + 0.4*q3 + 0.2*q1);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def melisma_espiral():
    """Espirografo (epitrocoide de razon no entera) que nunca se cierra: su fase se desliza con
    la voz (melisma) y el eco de video espejado lo dobla en simetria."""
    p = nuevo("Melisma Espiral")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + """
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 2.5, if(equal(k,1), 3.5, 4.5));
    nk = nk + (obj - nk)*min(0.02*dt, 1);
    q10 = nk;
    q4 = q17;
    zoom = 0.995 + 0.025*q1;
    rot = 0.004 + 0.01*q2;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.4) + 0.15*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.25*min(q1, 1);
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.0", r="1", g="0.62", b="0.48")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-0.6", dk="0.75", r="0.7", g="0.18", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.9, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.15, 0.02, 0.12);
    c += float3(0.045, 0.0, 0.03);
""" + final(1.2) + "\n}"
    return p


def moire_purpura():
    """Interferencia de dos fuentes de anillos que orbitan despacio; el bajo empuja los anillos
    hacia afuera y los agudos afinan las franjas."""
    p = nuevo("Moire Purpura")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ra = ra + (0.03 + 0.15*q1)*dt;
    {acota("ra", DOSPI*20)}
    q4 = q17; q5 = ra;
    q10 = 0.35*cos(q17*0.35); q11 = 0.18*sin(q17*0.5);
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a1 = sin(r1*42.0 - q5);
    float a2 = sin(r2*42.0 - q5*0.8 + q4);
    float m = a1*a2;
    float suave = 0.5 + 0.5*m;
    float fino = pow(saturate(m), 6.0);
    float3 pal = lerp(float3(0.28, 0.02, 0.14), float3(0.45, 0.1, 0.62), suave);
    float3 c = pal*(0.5 + 0.4*q1) + float3(1.0, 0.65, 0.52)*fino*(0.2 + 0.5*q3);
    c *= 1.0 - 0.35*saturate(length(d)*0.8);
""" + final(1.3) + "\n}"
    return p


def tunel_de_satin():
    """Tunel procedural (1/r y angulo) que se tuerce como tela; avanza con el bajo y las bandas
    se deslizan con el melisma."""
    p = nuevo("Tunel de Satin")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.01 + 0.05*q1)*dt;
    {acota("av", 100)}
    q5 = av; q4 = q17;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.02;
    float a = atan2(d.y, d.x);
    float z = 0.25/r + q5;
    float tw = a*2.0 + z*1.5 + sin(z*0.8 + q4)*0.8;
    float b1 = 0.5 + 0.5*sin(tw*3.0);
    float b2 = pow(abs(sin(z*6.2832*0.5 + a)), 10.0);
    float3 pal = lerp(float3(0.3, 0.02, 0.12), float3(0.42, 0.08, 0.6), b1);
    float3 c = pal*(0.6 + 0.3*q1) + float3(1.0, 0.62, 0.5)*b2*(0.25 + 0.5*q3 + 0.2*q2);
    c *= saturate(r*2.2);
""" + final(1.3) + "\n}"
    return p


def eco_de_oro_rosa():
    """Recursion: un poligono de contorno fino que respira con el bajo se repite al infinito
    por el zoom + giro del feedback; el tono deriva de rosa dorado a morado."""
    p = nuevo("Eco de Oro Rosa")
    p.base.update(decay=0.99, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q17;
    tick = tick + dt;
    q13 = above(tick, 5);
    tick = tick*(1 - q13);
    zoom = 1.03 + 0.09*q1;
    rot = 0.025*sin(q17*0.4) + 0.02*q2;
    """
    p.figuras.append(Figura(lados=5, rad=0.3, aditiva=True, borde_grueso=True, a=0, a2=0,
                            borde_a=1, por_cuadro="""
    sides = 5 + (q6 % 3);
    rad = 0.06 + 0.12*q1;
    ang = q4*0.3;
    x = 0.5; y = 0.5;
    border_r = 1; border_g = 0.55 + 0.25*q3 + 0.15*sin(q4*0.7); border_b = 0.5 + 0.3*sin(q4*0.5);
    border_a = q13*(0.3 + 0.7*min(q1, 1));
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.99, 0.95, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.06, 0.3);
    c += float3(0.045, 0.0, 0.035);
    c *= 0.8 + 0.5*q1;
""" + final(1.3) + "\n}"
    return p


PRESETS = [seda_deslizante, remolino_aterciopelado, caleido_de_vino, plasma_de_terciopelo,
           melisma_espiral, moire_purpura, tunel_de_satin, eco_de_oro_rosa]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
