"""Genera los presets projectK de Trip-Hop (trip-hop, downtempo oscuro, breaks lentos).

Uso: python gen_trip_hop.py   -> regenera todo en presets_projectK/Trip-Hop

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: azul petroleo, gris humo y rojo apagado, sobre fondos oscuros (cinematografico);
- el movimiento: lento, pesado, como humo o tinta que se arrastra y se deshace; nunca cortes;
- el ritmo: breaks lentos y pesados -> envolventes con caida larga (el golpe se siente como un
  empujon que tarda en irse), periodo refractario largo, y un contador de golpes que cambia la
  fase cada cuatro (el compas del break).

Capas de sincronia (ver ritmo()):
- graves (q1)  -> empujon de escala/zoom, brillo y el rojo apagado que se enciende;
- medios (q2)  -> giro, torsion y deriva de las formas;
- agudos (q3)  -> polvo fino, chispas grises, crestas delgadas;
- q6 cuenta golpes de bajo, q7 envolvente del ultimo golpe contado.

Las ocho tecnicas:
  1. Tinta que Desciende   - plasma de ruido con dominio deformado dibujado en el warp; la tinta
                             cae y se arrastra con feedback.
  2. Humo en Espejo        - Rorschach: curvas de humo reflejadas izquierda/derecha que suben y se
                             ondulan con estela larga.
  3. Pozo Lento            - tunel infinito procedural (1/r, angulo) en el comp, que se tuerce.
  4. Espirografo Velado    - dos hipotrocoides abiertos con estelas que giran despacio.
  5. Moire de Ceniza       - interferencia de tres fuentes de anillos que derivan.
  6. Caleidoscopio Turbio  - feedback liquido doblado en seis pliegues en el comp.
  7. Recursion Sombria     - poligonos finos anidados al infinito por zoom + giro del feedback.
  8. Vortice de Tinta      - dos vortices que enroscan polvo de luz en filamentos.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9; q18 estira en x.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Trip-Hop")
GENERO = "Trip-Hop"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.92, kt=0.82, refr=0.30, umbral=1.20):
    """Bloque per_frame comun (trip-hop: caidas largas, golpes pesados y espaciados).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe contado, q8/q9 aspecto de
    figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt (60/fps), golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.0, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.0, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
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
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# paleta (HLSL)
PETROLEO = "float3(0.06, 0.38, 0.46)"
HUMO = "float3(0.56, 0.58, 0.62)"
ROJO = "float3(0.62, 0.12, 0.11)"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def tinta_que_desciende():
    """Plasma de ruido con dominio deformado dibujado en el warp: filamentos de tinta petroleo que
    caen y se arrastran por el feedback; el bajo enciende sus bordes en rojo apagado."""
    p = nuevo("Tinta que Desciende")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.0015 + 0.004*q2)*dt;
    {acota("fa", 100)}
    q4 = fa;
    q5 = 0.5 + 1.2*min(q1, 1);
    zoom = 1.0;
    """
    p.pixel = """
    dy = 0.0025 + 0.003*q1;
    dx = 0.0015*sin(y*6 + q4*20);
    """
    p.warp = """shader_body
{
    float2 d = (uv_orig - 0.5)/aspect.yx;
    float t = q4;
    float n1 = tex2D(sampler_noise_hq, d*0.10 + float2(t, 0.21)).x;
    float n2 = tex2D(sampler_noise_hq, d*0.16 + float2(-t*0.6, t) + n1*0.3).y;
    float n3 = tex2D(sampler_noise_hq, d*0.27 + n2*0.25 + float2(0.37, -t*1.4)).z;
    float v = n1*0.3 + n2*0.4 + n3*0.3;
    float fil = pow(1.0 - abs(sin(v*7.0 + t*30.0)), 10.0);
    float3 col = lerp(float3(0.06, 0.38, 0.46), float3(0.56, 0.58, 0.62), saturate(v*2.0 - 0.6));
    float3 nuevo = col*fil*0.22*(0.6 + 0.5*q5) + float3(0.62, 0.12, 0.11)*fil*0.18*q1;
    float3 viejo = tex2D(sampler_main, uv).xyz;
    ret = viejo*0.94 + nuevo - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.2, 0.22);
""" + final(1.5) + "\n}"
    return p


def humo_en_espejo():
    """Rorschach de humo: dos curvas finas (gris humo y petroleo) se retuercen con los medios, se
    reflejan izquierda/derecha y suben ondulando con estela larga."""
    p = nuevo("Humo en Espejo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.008*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.006 + 0.03*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.02*sin(y*9 + q5*2)*sx2 + 0.004*sin(y*13 - q4);
    dy = -0.004 - 0.006*q1*cos(sx2*5) + 0.003*sin(x*11 + q4);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*4 + q5);
    s = 0.8 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb};
    a = 0.7 + 0.3*q3;
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.7", ey="0.34",
                                             r="0.6", g="0.62", bb="0.66")))
    p.olas.append(Ola(samples=320, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(a="1", b="3", c="2", ex="0.55", ey="0.38",
                                             r="0.1", g="0.5", bb="0.6")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.96, 0.955) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.25, 0.28, 0.32);
    float l = dot(c, float3(0.33, 0.33, 0.34));
    c += float3(0.62, 0.12, 0.11)*l*q1*0.8;
""" + final(1.4) + "\n}"
    return p


def pozo_lento():
    """Tunel infinito procedural en el comp: anillos de ruido petroleo que viajan al centro con
    empujones del bajo; los rayos grises se tuercen con los medios."""
    p = nuevo("Pozo Lento")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.004 + 0.02*q1)*dt;
    {acota("via", 4)}
    tw = tw + (0.002 + 0.01*q2)*dt;
    {acota("tw", DOSPI*10)}
    q4 = via; q5 = tw;
    q10 = 0.05*sin(time*0.13); q11 = 0.04*cos(time*0.11);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q4;
    float tor = a*0.477465 + z*0.15*sin(q5) + q5*0.1;
    float n = tex2D(sampler_noise_hq, float2(tor, z*0.5)).x;
    float anillo = pow(1.0 - abs(sin(z*4.712)), 10.0);
    float rayo = pow(0.5 + 0.5*sin(a*6.0 + z*1.5 + q5), 12.0);
    float prof = saturate(r*2.4);
    float3 col = float3(0.06, 0.38, 0.46)*(0.2 + 0.9*n) + float3(0.56, 0.58, 0.62)*rayo*(0.25 + 0.6*q3)
               + float3(0.62, 0.12, 0.11)*anillo*(0.35 + 1.2*q1);
    float3 c = col*prof*0.9;
""" + final(1.3) + "\n}"
    return p


def espirografo_velado():
    """Espirografo: dos hipotrocoides abiertos (gris humo y rojo apagado) que giran despacio, con
    estelas largas que se enroscan y un velo de desenfoque petroleo."""
    p = nuevo("Espirografo Velado")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 4.25, 5.5));
    nk = nk + (obj - nk)*min(0.03*dt, 1);
    q10 = nk;
    fa = fa + (0.004 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.025*q1;
    rot = 0.003 + 0.01*q2;
    """
    p.pixel = "zoom = zoom - 0.012*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.3*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="0.6", g="0.62", b="0.66")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="0.75", r="0.7", g="0.13", b="0.12")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.975, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.3, 0.36) + GetBlur3(uv)*0.1;
""" + final(1.3) + "\n}"
    return p


def moire_de_ceniza():
    """Moire de interferencia: tres fuentes de anillos finos que derivan lentas; las bandas
    gruesas son petroleo y gris, el bajo enciende las crestas en rojo apagado."""
    p = nuevo("Moire de Ceniza")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.01*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.05*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.35*sin(fa*0.7); q11 = 0.18*cos(fa*0.9);
    q12 = 0.35*sin(fa*0.5 + 2.1); q13 = 0.2*cos(fa*0.6 + 1.3);
    q14 = 0.3*sin(fa*0.4 + 4.0); q15 = 0.15*cos(fa*0.8 + 3.0);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float r3 = length(d - float2(q14, q15));
    float v = sin(r1*70.0 - q5) + sin(r2*66.0 - q5*0.8) + sin(r3*74.0 + q5*0.6);
    float suave = 0.5 + 0.5*sin(v*0.9 + q4);
    float fino = pow(abs(sin(v*1.6)), 12.0);
    float3 col = lerp(float3(0.06, 0.38, 0.46), float3(0.56, 0.58, 0.62), suave)*(0.12 + 0.3*suave*suave);
    col += float3(0.62, 0.12, 0.11)*fino*(0.25 + 1.0*q1) + float3(0.6, 0.62, 0.66)*fino*0.3*q3;
    float3 c = col + tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.4) + "\n}"
    return p


def caleidoscopio_turbio():
    """Feedback liquido: un remolino per_pixel arrastra una lissajous gris y roja; el comp lo
    dobla en seis pliegues cuyo centro deambula despacio."""
    p = nuevo("Caleidoscopio Turbio")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = 0.04*sin(time*0.17); q11 = 0.03*cos(time*0.13);
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    rot = 0.05*sin(rad*5 - q4)*(0.6 + q2);
    dx = 0.004*sin(y*8 + q4);
    dy = 0.004*cos(x*7 - q4*1.3);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.25*sin(t*3 + q4) + value1*0.05)*q19;
    y = 0.5 + (0.22*sin(t*2 - q4*0.7))*q19;
    r = 0.55 + 0.2*q1; g = 0.2 + 0.4*(1 - q1); b = 0.22 + 0.4*(1 - q1); a = 0.6 + 0.4*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.98, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float s = 1.0472;
    a = abs(a - s*floor(a/s + 0.5));
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*0.85 + GetBlur1(m)*float3(0.05, 0.2, 0.24);
    c = float3(c.r*0.9, c.g, c.b*1.05);
""" + final(1.3) + "\n}"
    return p


def recursion_sombria():
    """Recursion: un poligono de contorno fino (rojo apagado) se repite hacia adentro al infinito
    por zoom < 1 y giro del feedback; cada eco vira a petroleo y gris al envejecer."""
    p = nuevo("Recursion Sombria")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.965 - 0.02*q1;
    rot = 0.03 + 0.04*q2;
    """
    p.figuras.append(Figura(lados=5, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                            borde_r=0.7, borde_g=0.14, borde_b=0.12, borde_a=1.0, por_cuadro="""
    sides = 5 + (q6 % 3);
    rad = 0.85 + 0.08*q1;
    ang = q4;
    border_r = 0.6 + 0.3*q1; border_g = 0.12 + 0.3*q3; border_b = 0.12 + 0.3*q3;
    border_a = 0.8 + 0.2*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 e = float3(c.r*0.86 + c.g*0.02, c.g*0.96 + c.r*0.06, c.b*0.97 + c.r*0.07);
    ret = e*0.992 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.25, 0.3);
""" + final(1.5) + "\n}"
    return p


def vortice_de_tinta():
    """Dos vortices que orbitan y enroscan polvo de luz (petroleo y gris) en filamentos espirales;
    el bajo los aprieta y tine de rojo apagado, los agudos sueltan mas polvo."""
    p = nuevo("Vortice de Tinta")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.012*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;  q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;  q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.006*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2);
    zoom = 1.003 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(equal(k, 0), 0.6, 0.05) + 0.4*q1; g = if(equal(k, 0), 0.6, 0.36); b = if(equal(k, 0), 0.62, 0.42);
    a = 0.7 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.99, 0.992) - 0.0025;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*float3(0.9, 0.85, 0.8) + GetBlur2(uv)*float3(0.08, 0.22, 0.25);
    float l = dot(c, float3(0.33, 0.33, 0.34));
    c += float3(0.62, 0.12, 0.11)*l*q1*0.6;
""" + final(1.4) + "\n}"
    return p


PRESETS = [tinta_que_desciende, humo_en_espejo, pozo_lento, espirografo_velado,
           moire_de_ceniza, caleidoscopio_turbio, recursion_sombria, vortice_de_tinta]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
