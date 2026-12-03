"""Genera los presets projectK de Hip-Hop (rap, boom bap, trap, R&B).

Ejecutar:  python herramientas/presets/gen_hiphop.py
Escribe en presets_projectK/Hip-Hop. Todos son ABSTRACTOS / psicodelicos (nada figurativo).
Cada uno usa una tecnica distinta:
  1. Rorschach Dorado    - curvas finas que cruzan el eje, espejo vertical en el warp (el
                           feedback tambien es simetrico): mancha de tinta que se dobla.
  2. Golpe Seco          - flujo liquido per_pixel dibujado solo como lineas de contorno de
                           la luminancia; cada bombo corta la fase y cambia los colores.
  3. Nudo Giratorio      - nudo toroidal 3D proyectado, de linea fina con estela.
  4. Venas de Oro        - filamentos de ruido "ridged" que fluyen y se arrastran en feedback.
  5. Vaiven Sincopado    - filamentos de lado a lado; el pivote del giro del feedback salta de
                           un lado al otro y alterna sentido en cada golpe (swing en abanico).
  6. Onda Expansiva      - campo de chispas en toda la pantalla; cada 808 lanza un frente de
                           distorsion desde un origen que cambia en cada golpe.
  7. Espejo Cortado      - estallidos de puntos con el bombo replegados en mosaico de espejos
                           que solo cambia (salto seco) en el golpe.
  8. Plasma de Jarabe    - plasma lento y espeso, plegado en purpura y oro, con estela y cabeceo.

El genero se expresa por paleta (dorado, purpura, naranja, verde, alto contraste), por el
cabeceo (rebote vertical con el bombo), el golpe seco y el swing; caidas mas largas que en
Electronica (70-100 BPM).

Sincronia comun (ver ritmo()): q1 = bombo/808 (graves), q2 = tarola (medios), q3 = hi-hats
(agudos, caida muy corta), q4 = contador de golpes 0..3, q5 = fase con energia (sin limite:
solo ecuaciones), q6 = destello del golpe, q12 = 808 sostenido, q13 = cola larga del 808,
q14 = cuenta de golpes, q15 = q5 envuelto (para shaders).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(AQUI))
CARPETA = os.path.join(RAIZ, "presets_projectK", "Hip-Hop")
PREFIJO = "projectK - Hip-Hop - "
DOSPI20 = 125.663706


def ritmo(caida=0.88, umbral=1.2, refractario=0.3):
    return f"""
        eb = max(0, bass - bass_att*0.92);
        em = max(0, mid - mid_att*0.92);
        et = max(0, treb - treb_att*0.90);
        q1 = min(1.6, max(q1*{caida}, eb*2.2));
        q2 = min(1.6, max(q2*{caida - 0.04:.2f}, em*2.2));
        q3 = min(1.6, max(q3*0.70, et*2.4));
        pulso = above(bass, bass_att*{umbral})*above(time, tgolpe + {refractario});
        tgolpe = if(pulso, time, tgolpe);
        cuenta = cuenta + pulso;
        q4 = cuenta % 4;
        q14 = cuenta;
        q6 = max(q6*0.88, pulso);
        fase = fase + (0.008 + 0.02*q1 + 0.01*q2)*60/max(fps, 20);
        q5 = fase;
        q15 = fase - int(fase/{DOSPI20})*{DOSPI20};
        q12 = min(1.5, max(0, bass_att - 0.6));
        q13 = min(1.6, max(q13*0.965, eb*1.8));
    """


# Paleta: 0 dorado, 1 purpura, 2 naranja, 3 verde.
TABLA = [(1.0, 0.72, 0.05), (0.62, 0.12, 1.0), (1.0, 0.38, 0.0), (0.2, 1.0, 0.3)]


def color(var, base="q4"):
    """Asigna {var}r, {var}g, {var}b segun el indice 0..3 de la paleta hip-hop."""
    c = f"({base})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{TABLA[i][k]}" for i in range(4) if TABLA[i][k]]
        comps.append(" + ".join(partes) if partes else "0")
    return f"{var}r = {comps[0]}; {var}g = {comps[1]}; {var}b = {comps[2]};"


# --------------------------------------------------------------------------- 1
def rorschach():
    """Cuatro curvas finas (lissajous de razones distintas) que CRUZAN el eje vertical; el
    shader warp refleja la mitad derecha sobre la izquierda en cada cuadro, asi que tambien el
    feedback es simetrico: una mancha de tinta luminosa rosa / magenta / blanco / oro que se
    dobla con los medios, se abre con el bombo y cabecea. Sin hueco negro en el eje."""
    p = Preset(PREFIJO + "Rorschach Dorado")
    p.base.update(decay=0.95, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        zoom = 1.008 + 0.035*q1;
        q7 = 2 + int(q14/8) % 3;
        cy = 0.5 + 0.04*q1;
    """
    p.pixel = """
        ax = abs(x - 0.5);
        dy = 0.005*sin(ax*14 - time*1.3)*(0.5 + q1) - 0.002*q1;
        dx = 0.004*sin(y*9 + time*0.7)*(0.3 + q2);
    """
    cols = ["r = 1; g = 0.15 + 0.3*k2; b = 0.75;",          # magenta
            "r = 1; g = 0.75 + 0.2*k2; b = 0.95;",          # blanco rosado
            "r = 1; g = 0.7; b = 0.1 + 0.3*q3;",            # oro
            "r = 1; g = 0.35; b = 0.6 + 0.3*k2;"]           # rosa
    for i in range(4):
        p.olas.append(Ola(samples=360, grueso=False, aditiva=True, smoothing=0.2, por_punto=f"""
            t = sample*6.28318;
            k = q7 + {i % 2};
            px = (0.10 + 0.05*{i} + 0.06*q1)*sin(t*{1 + i % 3} + q5*{0.5 + 0.2*i} + {i*1.3})
                 + 0.04*sin(t*k*2 - q5)*(0.4 + q2);
            py = (0.20 - 0.025*{i})*sin(t*k + q5*{0.3 + 0.1*i}) + 0.05*cos(t*3 + q5*0.7)*(0.5 + q2);
            x = 0.5 + px + 0.01*value1;
            y = 0.5 + py - 0.03*q1;
            k2 = 0.5 + 0.5*sin(t*4 + q5);
            {cols[i]}
            a = 0.25 + 0.3*q1;
        """))
    p.warp = """shader_body
{
    float2 u = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*0.955 - 0.004;
}"""
    p.comp = """shader_body
{
    float2 u = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*(0.85 + 0.45*q1) + GetBlur1(u)*(0.12 + 0.45*q1);
}"""
    return p


# --------------------------------------------------------------------------- 2
def golpe_seco():
    """Flujo liquido (per_pixel con sin/cos de rad y ang) que arrastra una curva radial; el
    comp no rellena bloques: dibuja solo las LINEAS DE CONTORNO de la luminancia, en oro y
    purpura alternados sobre negro limpio. Cada bombo SALTA la fase del flujo y cambia de
    golpe que banda es oro y cual purpura (corte seco); la tarola invierte el giro."""
    p = Preset(PREFIJO + "Golpe Seco")
    p.base.update(decay=0.96, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        salto = salto + pulso*1.7;
        salto = salto - int(salto/62.83)*62.83;
        q7 = salto;
        sen = if(equal(sen, 0), 1, sen);
        vuelta = above(q2, 0.6)*above(time, tq + 1);
        sen = if(vuelta, -sen, sen);
        tq = if(vuelta, time, tq);
        q8 = sen;
        zoom = 1.0 + 0.04*q1;
        cy = 0.5 + 0.03*q1;
    """
    p.pixel = """
        rot = q8*(0.03*sin(rad*7 + q7) + 0.025*cos(ang*3 - q7*0.5));
        zoom = zoom + 0.025*sin(rad*11 - q7*2);
        dx = 0.006*sin(ang*2 + q7);
        dy = 0.006*cos(rad*9 - q7);
    """
    p.olas.append(Ola(samples=300, grueso=True, aditiva=True, smoothing=0.4, por_punto="""
        t = sample*6.28318;
        rr = 0.16 + 0.07*sin(t*3 + q7) + 0.05*value1 + 0.05*q1;
        x = 0.5 + rr*cos(t + q5*0.3)*1.3;
        y = 0.5 + rr*sin(t + q5*0.3);
        r = 1; g = 0.85; b = 0.5; a = 0.75;
    """))
    p.olas.append(Ola(samples=300, grueso=True, aditiva=True, smoothing=0.4, por_punto="""
        t = sample*6.28318;
        x = 0.5 + 0.42*sin(t*2 + q7*0.5);
        y = 0.5 + 0.26*sin(t*3 - q5*0.4) + 0.03*value1;
        r = 0.8; g = 0.5; b = 1; a = 0.5 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.965 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    float l = dot(c, float3(0.4, 0.45, 0.15));
    float n = l*6.0;
    float banda = floor(n);
    float borde = saturate(1.0 - abs(frac(n) - 0.5)*2.0);
    borde = pow(borde, 10.0)*step(0.06, l);
    float par = frac((banda + q4)*0.5)*2.0;
    float3 oro = float3(1.0, 0.72, 0.08);
    float3 pur = float3(0.62, 0.12, 1.0);
    float3 col = lerp(oro, pur, par);
    float3 relleno = col*saturate(l*1.5)*0.22;
    ret = col*borde*(1.2 + 0.6*q1) + relleno;
}"""
    return p


# --------------------------------------------------------------------------- 3
def nudo():
    """Nudo toroidal (p, q) en 3D que gira en dos ejes y se proyecta con perspectiva; linea
    fina con estela de feedback que se contrae. El bombo infla el nudo y la tarola lo tuerce."""
    p = Preset(PREFIJO + "Nudo Giratorio")
    p.base.update(decay=0.92, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        zoom = 1.02 + 0.04*q1;
        rot = 0.01*sin(time*0.2);
        q7 = 2 + (int(q14/8) % 2);
        q8 = 3 + 2*(int(q14/8) % 2);
        ga = ga + (0.25 + 0.5*q2)/max(fps, 20);
        gb = gb + (0.17 + 0.3*q1)/max(fps, 20);
        ga = ga - int(ga/62.83)*62.83;
        gb = gb - int(gb/62.83)*62.83;
        q9 = ga; q10 = gb;
    """
    for i in range(2):
        p.olas.append(Ola(samples=512, grueso=(i == 0), aditiva=True, smoothing=0.0, por_punto=f"""
            t = sample*6.28318;
            rt = 2 + cos(q8*t) + 0.25*value1*q2;
            x0 = rt*cos(q7*t); y0 = rt*sin(q7*t); z0 = -sin(q8*t)*(1 + 0.4*q1);
            ca = cos(q9 + {i*0.08}); sa = sin(q9 + {i*0.08}); cb = cos(q10); sb = sin(q10);
            y1 = y0*ca - z0*sa; z1 = y0*sa + z0*ca;
            x2 = x0*cb + z1*sb; z2 = -x0*sb + z1*cb;
            pr = (0.075 + 0.02*q1)/(1 + z2*0.12);
            x = 0.5 + x2*pr;
            y = 0.5 + y1*pr;
            fr = 0.5 - 0.5*z2/3.5;
            {'r = 1; g = 0.55 + 0.25*fr; b = 0.08;' if i == 0 else 'r = 0.6; g = 0.15; b = 1;'}
            a = (0.25 + 0.65*fr)*(0.6 + 0.4*q1);
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.95 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(0.9 + 0.5*q1) + GetBlur2(uv)*float3(0.9, 0.4, 1.0)*(0.3 + 0.9*q1);
}"""
    return p


# --------------------------------------------------------------------------- 4
def venas():
    """Ruido "ridged" (1 - |2n-1|) muy afilado: deja filamentos finos como venas de luz. El
    ruido se desplaza con un flujo que el bombo acelera; el warp los arrastra y difumina en
    feedback, asi que las venas dejan rastros de oro sobre purpura oscuro."""
    p = Preset(PREFIJO + "Venas de Oro")
    p.base.update(decay=0.95, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        fx = fx + (0.01 + 0.05*q1)/max(fps, 20);
        fy = fy + (0.007 + 0.02*q2)/max(fps, 20);
        fx = fx - int(fx); fy = fy - int(fy);
        q7 = fx; q8 = fy;
        q9 = 0.75 + 0.25*sin(time*0.11);
        zoom = 1.006 + 0.03*q1;
        rot = 0.004;
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float2 u = uv + float2(-d.y, d.x)*0.004;
    float3 viejo = tex2D(sampler_main, u).xyz*0.91;
    float2 p = (uv - 0.5)*float2(texsize.x/texsize.y, 1.0)*3.0;
    float t = q7*6.28318;
    p += 0.6*float2(sin(p.y*1.7 + t), cos(p.x*1.3 - q8*6.28318));
    p += 0.3*float2(sin(p.y*3.1 - t*0.7), cos(p.x*2.9 + t*0.5));
    float n = sin(p.x*1.9 + sin(p.y*1.1 + t))*cos(p.y*1.6 - t*0.6);
    float fil = pow(saturate(1.0 - abs(n)*5.0), 3.0);
    float3 oro = float3(1.0, 0.7, 0.1);
    float3 nar = float3(1.0, 0.45, 0.0);
    float3 rayo = lerp(float3(0.65, 0.15, 1.0), float3(0.2, 1.0, 0.35), step(1.5, q4));
    float3 col = lerp(lerp(nar, oro, q9), rayo, saturate(q6*0.9))*fil*(0.6 + 0.9*q1);
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv);
    float3 fondo = float3(0.25, 0.03, 0.4)*saturate(g.g*2.0)*saturate(1.0 - c.r*2.0);
    ret = c*(0.9 + 0.5*q1) + g*float3(0.9, 0.55, 0.1)*(0.4 + 0.7*q1) + fondo;
}"""
    return p


# --------------------------------------------------------------------------- 5
def vaiven():
    """Tres filamentos ondulados que cruzan todo el ancho; el feedback gira alrededor de un
    pivote que SALTA de un lado al otro en cada golpe y alterna el sentido del giro (swing):
    las estelas barren en abanico a un lado y luego al otro, como un cabeceo sincopado."""
    p = Preset(PREFIJO + "Vaiven Sincopado")
    p.base.update(decay=0.95, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        q8 = if(q14 % 2, 1, -1);
        rot = q8*(0.012 + 0.04*q1);
        cx = 0.5 + q8*0.32;
        cy = 0.5 + 0.12*sin(q15*0.4);
        zoom = 1.004 + 0.02*q1;
        q7 = 2 + int(q14/4) % 3;
    """
    for i in range(3):
        p.olas.append(Ola(samples=300, grueso=False, aditiva=True, smoothing=0.3, por_punto=f"""
            t = sample;
            env = sin(t*3.14159);
            x = t;
            y = 0.5 + {(i - 1)*0.07} + env*(0.09 + 0.06*q2)*sin(t*6.28318*(q7 + {i*0.5}) + q5*{1 + i*0.4})
                + 0.02*value1*env;
            sel = (q4 + {i}) % 4;
            {color('', 'sel')}
            a = 0.45 + 0.35*q1;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.955 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(0.9 + 0.4*q1) + GetBlur1(uv)*(0.2 + 0.4*q1);
}"""
    return p


# --------------------------------------------------------------------------- 6
def onda():
    """Reaccion-difusion en el feedback (se le suma la diferencia entre la imagen nitida y su
    desenfoque): crecen laberintos de franjas organicas. Cada 808 siembra un anillo que se
    expande desde un punto distinto y lanza un frente de distorsion (zoom y giro per_pixel en
    una banda que crece desde el golpe) que ondula el laberinto. El comp colorea la
    luminancia en purpura / oro con destello verde en el golpe."""
    p = Preset(PREFIJO + "Onda Expansiva")
    p.base.update(decay=0.98, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        h1 = q14*0.618034 - int(q14*0.618034);
        h2 = q14*0.381966 + 0.2 - int(q14*0.381966 + 0.2);
        q9 = min(1.2, (time - tgolpe)*0.7);
        q8 = 0.08*min(1, q13 + q1*0.5);
        q10 = if(pulso, 0.25 + 0.5*h1, q10); q11 = if(pulso, 0.35 + 0.3*h2, q11);
        q10 = if(equal(q10, 0), 0.5, q10); q11 = if(equal(q11, 0), 0.5, q11);
        q16 = min(2, (time - tgolpe)*0.5);
    """
    p.pixel = """
        cx = q10; cy = q11;
        ex = (x - q10)*1.7; ey = y - q11;
        dd = sqrt(ex*ex + ey*ey);
        banda = max(0, 1 - abs(dd - q9)*5);
        zoom = 1.002 + q8*banda*sin((dd - q9)*25);
        rot = 0.004*sin(ang*2 + time*0.3) + q8*0.5*banda;
        dx = 0.002*sin(y*7 + time*0.5);
    """
    p.olas.append(Ola(samples=256, grueso=True, aditiva=True, smoothing=0.5, por_punto="""
        t = sample*6.28318;
        rr = 0.03 + q16*0.4 + 0.03*value1;
        x = q10 + rr*cos(t);
        y = q11 + rr*sin(t);
        r = 1; g = 1; b = 1;
        a = max(0, 0.9 - q16*0.6);
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.3, por_punto="""
        t = sample;
        x = t;
        y = 0.5 + 0.18*sin(t*9.42 + q5) + 0.08*value1*(0.5 + q2);
        r = 1; g = 1; b = 1;
        a = 0.25 + 0.3*q2;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv);
    c += (c - b)*0.45;
    float n = frac(sin(dot(uv, float2(12.9898, 78.233)) + rand_frame.x*61.0)*43758.55) - 0.5;
    c += n*0.05;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    ret = saturate(l - 0.006)*float3(1.0, 1.0, 1.0);
}"""
    p.comp = """shader_body
{
    float l = tex2D(sampler_main, uv).x;
    float g = GetBlur1(uv).x;
    float3 pur = float3(0.55, 0.08, 0.95);
    float3 oro = float3(1.0, 0.68, 0.06);
    float3 ver = float3(0.2, 1.0, 0.35);
    float3 col = lerp(pur, oro, smoothstep(0.35, 0.75, g));
    col = lerp(col, ver, saturate(q6*0.7)*smoothstep(0.55, 0.85, g));
    float borde = saturate(abs(l - g)*3.0);
    ret = col*smoothstep(0.15, 0.55, l)*(0.75 + 0.5*q1) + float3(1.0, 0.85, 0.5)*borde*0.25*l + pur*g*0.12;
}"""
    return p


# --------------------------------------------------------------------------- 7
def espejo():
    """Trazos quebrados (zigzag de 12 vertices al azar) que se rehacen de golpe en cada bombo;
    el feedback los expande en estela y el comp repliega todo en un mosaico de espejos cuyo
    tamano y desplazamiento SOLO cambian en el golpe (salto seco, quieto entre golpes) y que
    cabecea hacia abajo con el bombo: esquirlas angulosas en vez de curvas."""
    p = Preset(PREFIJO + "Espejo Cortado")
    p.base.update(decay=0.9, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        q7 = 0.8 + 0.3*(int(q14/2) % 3);
        q8 = q14*0.37 - int(q14*0.37);
        q9 = min(0.5, (time - tgolpe)*0.9);
        q10 = 0.3 + 0.4*(q14*0.618 - int(q14*0.618));
        q11 = 0.35 + 0.3*(q14*0.382 - int(q14*0.382));
        zoom = 1.03 + 0.06*q1;
        rot = 0.015*sin(time*0.3);
    """
    for i in range(2):
        p.olas.append(Ola(samples=240, grueso=True, aditiva=True, smoothing=0.0, por_punto=f"""
            m = sample*11.999;
            j = int(m);
            f = m - j;
            s0 = (j + {i*17} + q14*13)*12.9898;
            s1 = (j + 1 + {i*17} + q14*13)*12.9898;
            h0 = sin(s0)*43758.55; h0 = h0 - int(h0);
            h1 = sin(s1)*43758.55; h1 = h1 - int(h1);
            g0 = sin(s0*1.37)*24634.6; g0 = g0 - int(g0);
            g1 = sin(s1*1.37)*24634.6; g1 = g1 - int(g1);
            x = 0.5 + (abs(h0) + (abs(h1) - abs(h0))*f - 0.5)*0.9;
            y = 0.5 + (abs(g0) + (abs(g1) - abs(g0))*f - 0.5)*0.55 + 0.01*value1;
            sel = (q4 + {i*2} + j) % 4;
            {color('', 'sel')}
            a = (0.35 + 0.35*q1)*(1 - 0.5*q9);
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.94 - 0.006;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q7 + float2(q8, q8*0.5 - 0.06*q1);
    float2 f = abs(frac(p*0.5 + 0.5)*2.0 - 1.0);
    float2 u = 0.5 + (f - 0.5)*float2(1.0/asp, 1.0)*1.1;
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*(0.65 + 0.4*q1) + GetBlur1(u)*(0.1 + 0.35*q1);
}"""
    return p


# --------------------------------------------------------------------------- 8
def plasma():
    """Plasma lento y espeso (suma de senos con dominio retorcido) plegado con abs(sin):
    bandas purpura / oro / verde con bordes negros. Se pinta en el WARP sobre el cuadro previo
    con un leve zoom, asi que deja estela; el bombo lo hace cabecear hacia abajo y lo ilumina,
    el 808 lo espesa."""
    p = Preset(PREFIJO + "Plasma de Jarabe")
    p.base.update(decay=0.96, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        f = f + (0.12 + 0.5*q1)/max(fps, 20);
        f = f - int(f/62.83)*62.83;
        q7 = f;
        q8 = 2.0 + 1.2*q12 + 0.8*q13;
        zoom = 1.012 + 0.02*q1;
        rot = 0.004*sin(time*0.2);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*2.2;
    p.y += 0.18*q1;
    p += 0.35*float2(sin(p.y*2.0 + q7), cos(p.x*1.7 - q7*0.8));
    float v = sin(p.x*2.3 + q7) + sin(p.y*2.9 - q7*1.3) + sin(length(p)*3.5 - q7*1.7);
    float pl = abs(sin(v*q8));
    float banda = smoothstep(0.15, 0.35, pl)*(1.0 - smoothstep(0.85, 1.0, pl)*0.6);
    float3 pur = float3(0.55, 0.08, 0.9);
    float3 oro = float3(1.0, 0.7, 0.08);
    float3 ver = float3(0.15, 0.9, 0.3);
    float s = sin(v*1.3 + q7*0.5);
    float3 col = lerp(pur, oro, saturate(s*1.5 + 0.5));
    col = lerp(col, ver, saturate(-s*2.0 - 1.2));
    col = col*banda*(0.55 + 0.6*q1);
    ret = lerp(col, viejo*0.97, 0.55);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*1.15;
}"""
    return p


PRESETS = [rorschach, golpe_seco, nudo, venas, vaiven, onda, espejo, plasma]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(PREFIJO) and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for hacer in PRESETS:
        print(hacer().guardar(CARPETA))


if __name__ == "__main__":
    main()
