"""Genera los presets projectK de Boom Bap (hip-hop clasico de los 90, beat a ~90 BPM).

Uso: python gen_boom_bap.py   -> regenera todo en presets_projectK/Boom Bap

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: cafe, mostaza, verde olivo y crema (tonos calidos y apagados, nunca neon);
- el caracter del movimiento: pesado, con cabeceo, sin prisa; todo gira sobre un bucle de
  cuatro tiempos a 90 BPM (q11, fase 0..1 que se repite como un sample en loop);
- la respuesta al ritmo: el BOOM (bombo, q7) empuja escala/zoom/brillo y el BAP (tarola, q10)
  da el latigazo de giro o torsion; q12 alterna +1 tras el bombo y -1 tras la tarola, asi el
  movimiento cabecea de un lado a otro con el patron boom-bap.

Capas: graves (q1) -> pulso/escala/zoom/brillo; medios (q2) -> giro/forma; agudos (q3) -> chispa
fina y grano. Envolventes con caida normalizada por fps (dt = 60/fps).

Los 8 presets (cada uno con una tecnica distinta):
  1. Bucle de Noventa   - espirografo doble cuya forma recorre exactamente un ciclo por bucle.
  2. Pozo Sepia         - tunel procedural (1/r, angulo) en el comp; el bombo empuja el viaje.
  3. Caleido Mostaza    - feedback liquido doblado en seis pliegues espejo (caleidoscopio).
  4. Moire Olivo        - interferencia de dos fuentes de anillos finos que se separan con el bombo.
  5. Isolineas de Cafe  - curvas de nivel de un plasma dibujadas en el warp, con estela torcida.
  6. Recursion Crema    - poligono que el feedback encoge y gira al infinito; la tarola invierte el giro.
  7. Remolino Alterno   - chispas en dos vortices: el boom las traga, el bap las escupe.
  8. Estratos en Bucle  - historia de la forma de onda que se abre en capas desde la linea media.

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va
con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9; q18 estira en formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Boom Bap")
GENERO = "Boom Bap"
DOSPI = 6.2832

# Paleta: cafe, mostaza, olivo, crema (como texto float3 para shaders)
CAFE = "float3(0.42, 0.24, 0.10)"
MOSTAZA = "float3(0.88, 0.64, 0.14)"
OLIVO = "float3(0.46, 0.50, 0.16)"
CREMA = "float3(0.97, 0.90, 0.72)"


def ritmo(kb=0.86, km=0.86, kt=0.78, refr=0.25, umbral=1.22):
    """Bloque per_frame comun (boom bap: caidas medias, tempo lento).

    q1 graves, q2 medios, q3 agudos (lo que pasa del nivel normal, con caida),
    q6 contador de bombos (0..239), q7 envolvente del BOOM, q10 envolvente del BAP (tarola:
    salto de medios+agudos que no coincide con el bombo), q11 fase del bucle de 4 tiempos a
    90 BPM (0..1), q12 cabeceo suavizado (+1 tras boom, -1 tras bap),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt.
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
    mt = (mid + treb)*0.5;
    mta = (mid_att + treb_att)*0.5;
    bap = above(mt, max(1.15, mta*1.2))*above(time, tp + {refr})*above(time, tg + 0.12);
    tp = if(bap, time, tp);
    vg = if(golpe, 1, vg*pow({kb}, dt));
    vp = if(bap, 1, vp*pow(0.82, dt));
    lado = if(golpe, 1, if(bap, -1, lado));
    lad = lad + (lado - lad)*min(0.15*dt, 1);
    bucle = bucle + dt/(60*2.6667);
    bucle = bucle - int(bucle);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = vp; q11 = bucle; q12 = lad;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.4):
    """Cierre del comp: pulso de brillo con el bombo y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q7*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def bucle_de_noventa():
    """Espirografo doble: la forma depende de la fase del bucle (q11), asi se repite exacta en
    cada ciclo de cuatro tiempos como un sample en loop; el boom la agranda y el bap la tuerce."""
    p = nuevo("Bucle de Noventa")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2 + 0.05*q10)*dt*q12;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    q5 = q11*6.2832;
    zoom = 1.01 + 0.04*q1;
    rot = 0.01*q12;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*3;
    dd = 0.7 + 0.35*sin(q5) + 0.2*q10;
    px = cos(t) + dd*cos(t*{k} + q4*{s} + q5);
    py = sin(t) - dd*sin(t*{k} - q4*{s});
    sc = (0.34 + 0.08*q1 + 0.06*q7 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g} + 0.15*q3; b = {b}; a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="2.5", s="1", r="0.95", g="0.66", b="0.15")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="4.33", s="-1", r="0.6", g="0.62", b="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.93, 0.85) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.12, 0.08, 0.03);
    c += float3(0.03, 0.017, 0.006);
""" + final(1.3) + "\n}"
    return p


def pozo_sepia():
    """Tunel procedural: anillos y brazos en coordenadas (1/r, angulo). El boom empuja el viaje y
    abre el centro; el bap tuerce los brazos hacia el lado que marque el cabeceo."""
    p = nuevo("Pozo Sepia")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.008 + 0.05*q1 + 0.03*q7)*dt;
    {acota("via", 40)}
    tw = tw + (0.003 + 0.02*q2 + 0.04*q10)*dt*q12;
    {acota("tw", DOSPI*10)}
    q4 = via; q5 = tw;
    q13 = 0.08*sin(q11*6.2832); q14 = 0.05*cos(q11*6.2832*2);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q14);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.3;
    float anillos = pow(abs(sin(z*6.2832)), 10.0);
    float brazos = pow(abs(sin(aa*3.0)), 16.0);
    float cruce = pow(abs(sin(z*3.1416 - aa*2.0)), 20.0);
    float lum = (anillos*0.8 + brazos*0.5 + cruce*0.7)*saturate(r*3.0 - 0.04);
    float t = 0.5 + 0.5*sin(z*0.9 + q11*6.2832);
    float3 pal = lerp(float3(0.50, 0.29, 0.11), float3(0.90, 0.66, 0.16), t);
    pal = lerp(pal, float3(0.97, 0.90, 0.72), cruce*0.5);
    float3 c = pal*lum*(0.55 + 0.6*q7 + 0.3*q1) + tex2D(sampler_main, uv).xyz*0.3;
    c += float3(0.46, 0.50, 0.16)*0.4*q3*pow(abs(sin(aa*9.0 + z*2.0)), 30.0);
    c += float3(0.05, 0.03, 0.01);
""" + final(1.4) + "\n}"
    return p


def caleido_mostaza():
    """Caleidoscopio: un remolino per_pixel tuerce trazos de espectro con feedback y el comp lo
    dobla en seis pliegues espejo cuyo centro deambula con el bucle."""
    p = nuevo("Caleido Mostaza")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2 + 0.05*q10*q12)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q13 = 0.06*sin(q11*6.2832); q14 = 0.04*cos(q11*6.2832);
    zoom = 1.02 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.06*sin(rad*8 - q4*2) + 0.05*q2*cos(ang*3 + q4);
    zoom = zoom + 0.04*sin(rad*12 - q4*3)*(0.4 + q1);
    dx = 0.004*sin(y*10 + q4);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.07*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + rr*cos(t + q4)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    r = 0.92; g = 0.66 + 0.2*q3; b = 0.15; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.2 + 0.05*value1)*cos(t*3 - q4)*sin(t + q4*0.2)*q19*1.5;
    y = 0.5 + (0.16 + 0.05*value1)*sin(t*2 + q4*0.7)*q19;
    r = 0.5; g = 0.55; b = 0.18; a = 0.4 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.96, 0.94, 0.88) - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q14);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 pp = float2(cos(m), sin(m))*r*aspect.yx;
    float2 u = 0.5 + pp;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*(0.2 + 0.4*q7);
    c = c*float3(1.0, 0.85, 0.6) + float3(0.04, 0.025, 0.008);
""" + final(1.3) + "\n}"
    return p


def moire_olivo():
    """Moire: dos fuentes de anillos muy finos interfieren; el boom separa las fuentes (las
    franjas se reorganizan de golpe) y el bap las hace orbitar en el sentido del cabeceo."""
    p = nuevo("Moire Olivo")
    p.base.update(decay=0.7, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.015*q2 + 0.04*q10)*dt*q12;
    {acota("orb", DOSPI*10)}
    fa = fa + (0.03 + 0.1*q1)*dt;
    {acota("fa", DOSPI*10)}
    sep = 0.1 + 0.08*q7 + 0.04*sin(q11*6.2832);
    q4 = sep*cos(orb); q5 = sep*sin(orb); q13 = fa;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q4, q5));
    float r2 = length(d + float2(q4, q5));
    float w1 = sin(r1*70.0 - q13);
    float w2 = sin(r2*70.0 + q13*0.7);
    float m = w1*w2;
    float fino = saturate(m*1.6);
    float otro = saturate(-m*1.6);
    float3 c = float3(0.46, 0.50, 0.16)*fino*(0.6 + 0.5*q7) + float3(0.42, 0.24, 0.10)*otro*0.7;
    c += float3(0.97, 0.90, 0.72)*pow(fino, 6.0)*(0.3 + 0.7*q3);
    c *= 1.0 - saturate(length(d)*0.6);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.5) + "\n}"
    # brillo de bajo nivel en el feedback para dar estela al cambio de franjas
    p.olas.append(Ola(samples=128, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.08 + 0.05*q1)*cos(t)*q19;
    y = 0.5 + (0.08 + 0.05*q1)*sin(t)*q19;
    r = 0.9; g = 0.65; b = 0.15; a = 0.3 + 0.5*q7;
    """))
    return p


def isolineas_de_cafe():
    """Curvas de nivel de un plasma lento dibujadas en el warp: el feedback las arrastra con un
    giro per_pixel y cada linea deja estela torcida; el boom salta la fase del plasma."""
    p = nuevo("Isolineas de Cafe")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    f = f + (0.004 + 0.02*q1 + 0.008*q2)*dt;
    {acota("f", DOSPI*10)}
    q4 = f;
    q5 = 3.0 + 0.8*sin(q11*6.2832);
    zoom = 1.01 + 0.03*q1;
    """
    p.pixel = """
    rot = 0.02*sin(rad*6 - q4*3)*q12 + 0.03*q10*sin(ang*2 + q4);
    zoom = zoom + 0.01*sin(ang*3 + q4*2);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*0.88 - 0.006;
    float2 pp = (uv - 0.5)/aspect.yx*3.0;
    float v = sin(pp.x*1.6 + q4) + sin(pp.y*2.0 - q4*0.7)
            + sin((pp.x + pp.y)*1.2 + q4*0.5) + sin(length(pp - float2(sin(q4*0.3), cos(q4*0.4)))*2.4 - q4);
    float k = v*q5;
    float lin = pow(abs(sin(k)), 24.0);
    float lin2 = pow(abs(sin(k*0.5 + 0.8)), 30.0);
    float s = 0.5 + 0.5*sin(v*0.8 + q11*6.2832);
    float3 pal = lerp(float3(0.55, 0.32, 0.12), float3(0.88, 0.64, 0.14), s);
    float3 col = pal*lin*(0.5 + 0.6*q1 + 0.3*q7) + float3(0.97, 0.90, 0.72)*lin2*(0.15 + 0.6*q3);
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.2, 0.08);
    c += float3(0.035, 0.02, 0.006);
""" + final(1.3) + "\n}"
    return p


def recursion_crema():
    """Recursion: un poligono grande de borde fino se dibuja cada cuadro y el feedback lo
    encoge y lo gira hacia el centro, dejando copias anidadas al infinito (tunel de poligonos);
    el boom aprieta el encogimiento y el bap invierte el sentido del giro."""
    p = nuevo("Recursion Crema")
    p.base.update(decay=1.0, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + f"""
    zoom = 0.93 - 0.03*q7;
    rot = (0.03 + 0.04*q2 + 0.04*q10)*q12;
    """
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    sides = 4 + int(q11*3);
    rad = 0.42 + 0.06*q1;
    ang = q11*6.2832*0.25;
    t = q11*6.2832;
    s = 0.5 + 0.5*sin(t);
    border_r = 0.97 - 0.45*s; border_g = 0.88 - 0.36*s; border_b = 0.70 - 0.52*s;
    border_a = 0.8 + 0.2*q1;
    r = border_b; g = border_r*0.6; b = border_g*0.3;
    r2 = border_r; g2 = border_g; b2 = border_b;
    a = 0.10 + 0.08*q1; a2 = 0.02;
    """))
    p.figuras.append(Figura(lados=3, aditiva=True, borde_grueso=False, a=0.0, a2=0.0, borde_a=0.0,
                            por_cuadro="""
    rad = 0.3 + 0.05*q3;
    ang = -q11*6.2832*0.5;
    border_r = 0.88; border_g = 0.64; border_b = 0.14;
    border_a = 0.2 + 0.7*q3;
    a = 0; a2 = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.9) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.25, 0.1);
    c += float3(0.05, 0.035, 0.012);
""" + final(1.9) + "\n}"
    return p


def remolino_alterno():
    """Dos vortices que orbitan: el boom los aprieta hacia dentro (se tragan las chispas) y el
    bap los abre hacia fuera (las escupen), el giro sigue el cabeceo."""
    p = nuevo("Remolino Alterno")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q13 = 0.5 + 0.2*cos(orb)*q8;  q14 = 0.5 + 0.2*sin(orb)*q9;
    q15 = 0.5 - 0.2*cos(orb)*q8;  q16 = 0.5 - 0.2*sin(orb)*q9;
    q17 = (0.004 + 0.004*q1 + 0.003*q2)*q12;
    q20 = 0.03*q7 - 0.03*q10;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q13; ay = y - q14; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q15; by = y - q16; d2 = bx*bx + by*by + 0.006;
    dx = q17*(-ay/d1 - by/d2);
    dy = q17*(ax/d1 + bx/d2);
    zoom = 1.003 - q20 + 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.9, 0.5); g = if(k % 2, 0.65, 0.52); b = if(k % 2, 0.15, 0.17);
    a = (0.4 + 0.5*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.97; g = 0.9; b = 0.72; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.95, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c = c*float3(1.0, 0.85, 0.6) + float3(0.05, 0.03, 0.01);
""" + final(1.5) + "\n}"
    return p


def estratos_en_bucle():
    """Historia de la onda: la forma de onda se dibuja en la linea media y el feedback la estira
    hacia arriba y abajo cada cuadro, dejando estratos ondulados; el boom los separa, el bap dobla
    las capas hacia el lado del cabeceo y el comp refleja izquierda/derecha."""
    p = nuevo("Estratos en Bucle")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    sy = 1.018 + 0.02*q1 + 0.01*q7;
    dx = 0.008*sin(y*12 + q4)*(0.5 + q2) + 0.012*q10*q12*abs(y - 0.5);
    sx = 1.0 - 0.004*q7;
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    x = sample;
    y = 0.5 + value1*(0.16 + 0.08*q1)*q19 + 0.01*sin(sample*25 + q4*3);
    t = 0.5 + 0.5*sin(sample*6.2832 + q11*6.2832);
    r = 0.55 + 0.4*t; g = 0.4 + 0.25*t + 0.1*q3; b = 0.12 + 0.05*t; a = 0.9;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = sample;
    y = 0.5 + value2*0.08*q19;
    r = 0.6; g = 0.62; b = 0.2; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*0.012;
    ret = c*float3(0.99, 0.975, 0.94) - 0.002;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.5, 0.35, 0.12) + GetBlur2(m)*float3(0.2, 0.12, 0.05);
    c += float3(0.035, 0.02, 0.008);
""" + final(1.5, 0.5) + "\n}"
    return p


PRESETS = [bucle_de_noventa, pozo_sepia, caleido_mostaza, moire_olivo,
           isolineas_de_cafe, recursion_crema, remolino_alterno, estratos_en_bucle]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
