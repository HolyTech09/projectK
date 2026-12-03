"""Genera los presets projectK de Metal (heavy, thrash, death, black, metalcore).

Version ABSTRACTA / PSICODELICA: nada figurativo (sin fuego literal, armas, escenarios ni
objetos). El genero se expresa solo por la paleta (negro, rojo sangre, naranja fuego,
gris acero, blanco frio en los golpes) y por el caracter del movimiento: agresion, caos
controlado, fractura y sacudida con cada golpe de bombo; las guitarras (medios) retuercen,
los platillos esparcen esquirlas finas.

Capas de sincronia (caidas y fases normalizadas por fps, calibradas a 60 fps):
  q1 = bombo (graves, caida corta: el doble bombo es muy rapido)
  q2 = guitarras (medios)
  q3 = platillos (agudos, caida muy corta)
  q4 = fase que acelera con los medios
  q5 = fase lenta (vida en calma)
  q6 = acumulador de "empuje" que avanza con cada golpe de bombo
  q9 = nivel suave de graves

Seguridad (fotosensibilidad): con doble bombo hay 12-15 golpes/s. Los golpes encienden
lineas, grietas y particulas (elementos locales); el fondo nunca destella a pantalla
completa en blanco y los eventos grandes tienen separacion minima.

Uso: python gen_metal.py   (regenera todos los .milk en presets_projectK/Metal)
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Figura  # noqa: E402
from milk import Ola as _Ola  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(AQUI))
CARPETA = os.path.join(RAIZ, "presets_projectK", "Metal")
GENERO = "Metal"

CORRIGE_Y = "y = 0.5 + (y - 0.5)*0.5625;"


def Ola(**kw):
    kw["por_punto"] = (kw.get("por_punto") or "") + chr(10) + CORRIGE_Y
    return _Ola(**kw)


def envolventes(c_bombo=0.70, c_medio=0.75, c_agudo=0.62, giro=0.05, empuje=0.05):
    return f"""
        ff = min(max(fps, 15), 144); dt = 1/ff; kf = 60*dt;
        eb = max(eb*pow({c_bombo}, kf), min(max(bass-0.95,0)*1.7, 1.4));
        em = max(em*pow({c_medio}, kf), min(max(mid-0.95,0)*1.7, 1.4));
        et = max(et*pow({c_agudo}, kf), min(max(treb-0.95,0)*2.0, 1.4));
        fase = fase + (0.01 + {giro}*em)*kf;
        lenta = lenta + 0.005*kf;
        emp = emp + (0.004 + {empuje}*eb)*kf;
        niv = niv + (min(bass_att, 1.8) - niv)*min(1, 0.05*kf);
        q1 = eb; q2 = em; q3 = et; q4 = fase; q5 = lenta; q6 = emp; q9 = niv;
    """


def evento(nombre, umbral=0.45, separacion=0.15):
    """Detecta un golpe de bombo (flanco de subida de q1) con separacion minima en segundos."""
    return f"""
        d_{nombre} = d_{nombre} + dt;
        {nombre} = above(q1, {umbral})*above(q1, p_{nombre} + 0.1)*above(d_{nombre}, {separacion});
        p_{nombre} = q1; d_{nombre} = if({nombre}, 0, d_{nombre});
    """


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.init = "niv = 1;"
    p.base.update(wave_alpha=0.0, wave_mode=0, zoom=1.0, warp=0.0, decay=1.0)
    return p


# Tono-mapeo suave comun para no quemar. El fondo es casi negro (piso <= 0.02): la imagen
# en pantalla sale de las estelas, el resplandor y el contenido, no de un velo de color.
TONO = "ret = 1.0 - exp(-col*1.4);"


# ---------------------------------------------------------------------------
# 1. Fractura Radial: cada golpe (como mucho 5 por segundo) elige un punto de impacto
#    nuevo y parte el feedback en 11 gajos irregulares alrededor de el; los gajos saltan
#    hacia afuera 0.1-0.2 de pantalla y QUEDAN desplazados en el feedback, asi la imagen
#    se va astillando y despues se vuelve a soldar. Las grietas del impacto destellan en
#    blanco frio un instante. La alimentan una trama de lineas finas cruzadas (acero y
#    sangre) y unas ondas horizontales naranja que se encienden con las guitarras.
# ---------------------------------------------------------------------------
def fractura():
    p = nuevo("Fractura Radial")
    p.frame = envolventes() + evento("gk", 0.45, 0.2) + """
        nk = (nk + gk) % 97; q10 = nk;
        fr = max(fr*pow(0.6, kf), gk); q11 = fr;
        q12 = if(gk, 0.25 + rand(500)*0.001, q12);
        q13 = if(gk, 0.25 + rand(500)*0.001, q13);
    """
    p.init = "niv = 1; q12 = 0.5; q13 = 0.5;"
    p.pixel = "zoom = 1.004 + 0.01*q1; rot = 0.003*sin(q4);"
    p.warp = """shader_body
{
    float2 o = float2(q12, q13);
    float2 p = (uv - o) * aspect.xy;
    float a = atan2(p.y, p.x);
    float r = length(p);
    float sh = floor((a + 3.1416)/6.2832*11.0 + 0.35*sin(r*9.0 + q10));
    float h = frac(sin(sh*12.9898 + q10*7.31)*43758.55);
    float2 dir = float2(cos(a), sin(a)) / aspect.xy;
    float2 tg = float2(-sin(a), cos(a)) / aspect.xy;
    float2 u2 = uv - (dir*(0.3 + h)*0.06 + tg*(h - 0.5)*0.04)*q11;
    float l1 = pow(abs(sin((uv.x*1.78 + uv.y)*17.0 + time*0.4)), 120.0);
    float l2 = pow(abs(sin((uv.x*1.78 - uv.y*1.3)*12.0 - time*0.3 + 0.4*sin(uv.y*5.0 + q4))), 120.0);
    float l3 = pow(abs(sin(uv.y*9.0 + 0.6*sin(uv.x*4.0 - time*0.5))), 160.0);
    float3 trama = float3(0.6, 0.64, 0.75)*l1 + float3(0.9, 0.08, 0.05)*l2 + float3(1.0, 0.35, 0.06)*l3*(0.3 + q2);
    ret = tex2D(sampler_main, u2).xyz * float3(0.95, 0.9, 0.9) - 0.006 + trama*0.08;
}"""
    p.comp = """shader_body
{
    float2 o = float2(q12, q13);
    float2 p = (uv - o) * aspect.xy;
    float a = atan2(p.y, p.x);
    float r = length(p);
    float fa = frac((a + 3.1416)/6.2832*11.0 + 0.35*sin(r*9.0 + q10));
    float grieta = smoothstep(0.03, 0.0, min(fa, 1.0 - fa)) * q11 * saturate(r*4.0) * saturate(1.2 - r*1.5);
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 col = c*1.0 + GetBlur1(uv).xyz*float3(0.9, 0.15, 0.08)*0.45 + GetBlur3(uv).xyz*float3(0.5, 0.05, 0.04)*0.15;
    col += float3(0.75, 0.82, 1.0)*grieta*0.9;
    col += float3(0.02, 0.005, 0.006);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 2. Onda de Choque: cada golpe de bombo dispara un frente de onda dentado desde un punto
#    distinto de la pantalla (se guardan los 4 ultimos, cada uno con su centro y su edad).
#    El frente nace fino en acero frio, se tine de naranja fuego y se enfria a rojo; el
#    feedback deja detras una estela que se desvanece. Cada frente arrastra un tren de
#    ondulaciones rojas tenues; con doble bombo los trenes se cruzan y forman interferencias.
# ---------------------------------------------------------------------------
def onda_choque():
    p = nuevo("Onda de Choque")
    p.frame = envolventes(c_bombo=0.62) + evento("gk", 0.4, 0.18) + """
        nx = 0.2 + rand(600)*0.001; ny = 0.2 + rand(600)*0.001;
        k4 = if(gk, k3, k4); k3 = if(gk, k2, k3); k2 = if(gk, k1, k2); k1 = if(gk, time, k1);
        x4 = if(gk, x3, x4); x3 = if(gk, x2, x3); x2 = if(gk, x1, x2); x1 = if(gk, nx, x1);
        y4 = if(gk, y3, y4); y3 = if(gk, y2, y3); y2 = if(gk, y1, y2); y1 = if(gk, ny, y1);
        q11 = min(time - k1, 5); q12 = min(time - k2, 5); q13 = min(time - k3, 5); q14 = min(time - k4, 5);
        q15 = x1; q16 = y1; q17 = x2; q18 = y2; q19 = x3; q20 = y3; q21 = x4; q22 = y4;
    """
    p.init = ("niv = 1; k1 = -10; k2 = -10; k3 = -10; k4 = -10; x1 = 0.5; y1 = 0.5; x2 = 0.3; y2 = 0.6;"
              " x3 = 0.7; y3 = 0.4; x4 = 0.5; y4 = 0.3;")
    p.pixel = "zoom = 1.0 + 0.03*q1; rot = 0.004*sin(q4);"
    anillo = """
    float2 d{i} = (uv - float2({cx}, {cy})) * aspect.xy;
    float an{i} = atan2(d{i}.y, d{i}.x);
    float e{i} = length(d{i}) - 0.03 - 0.75*(1.0 - exp(-{age}*4.0)) + 0.01*sin(an{i}*{n}.0 + {age}*20.0);
    float3 t{i} = lerp(lerp(sangre, fuego, exp(-{age}*2.5)), frio, exp(-{age}*9.0));
    acum += t{i} * exp(-e{i}*e{i}*12000.0) * exp(-{age}*1.6) * saturate({age}*12.0) * (0.9 + 1.1*q1);
    rip += sin(length(d{i})*55.0 - {age}*28.0) * exp(-{age}*0.9);"""
    anillos = "".join(anillo.format(i=i, cx=cx, cy=cy, age=age, n=n) for i, (cx, cy, age, n) in
                      enumerate([("q15", "q16", "q11", 13), ("q17", "q18", "q12", 11), ("q19", "q20", "q13", 9),
                                 ("q21", "q22", "q14", 15)]))
    p.warp = """shader_body
{
    float3 frio = float3(0.85, 0.9, 1.0);
    float3 fuego = float3(1.0, 0.42, 0.06);
    float3 sangre = float3(0.9, 0.06, 0.04);
    float3 acum = float3(0.0, 0.0, 0.0);
    float rip = 0.0;
""" + anillos + """
    float3 prev = tex2D(sampler_main, uv).xyz * float3(0.84, 0.78, 0.78) - 0.01;
    ret = prev + acum*0.2;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5);
    float k = 0.004 + 0.012*q2;
    float3 col;
    col.r = tex2D(sampler_main, uv + p*k).x;
    col.g = tex2D(sampler_main, uv).y;
    col.b = tex2D(sampler_main, uv - p*k).z;
    col = col*1.3 + GetBlur1(uv).xyz*float3(1.0, 0.3, 0.12)*0.5 + GetBlur3(uv).xyz*float3(0.6, 0.05, 0.03)*0.2;
    float3 frio = float3(0.85, 0.9, 1.0);
    float3 fuego = float3(1.0, 0.42, 0.06);
    float3 sangre = float3(0.9, 0.06, 0.04);
    float3 acum = float3(0.0, 0.0, 0.0);
    float rip = 0.0;
""" + anillos + """
    col += acum;
    col += float3(0.75, 0.07, 0.04)*pow(saturate(0.5 + 0.35*rip), 4.0)*(0.5 + 0.5*q1);
    col += float3(0.02, 0.005, 0.006);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 3. Vortice Sangrante: un remolino que traga todo hacia un centro negro, torcido por
#    capas (gira mas rapido cerca del centro). Un anillo de espectro en el borde alimenta
#    filamentos que se enroscan; el bombo aprieta la espiral, las guitarras la aceleran.
# ---------------------------------------------------------------------------
def vortice():
    p = nuevo("Vortice Sangrante")
    p.frame = envolventes()
    p.pixel = """
        zoom = 0.93 + 0.05*rad - 0.035*q1;
        rot = 0.10*(1 - rad) + 0.02 + 0.04*q2;
    """
    p.olas.append(Ola(samples=480, smoothing=0.2, grueso=True, r=1, g=0.2, b=0.1, a=1,
                      por_cuadro="t1 = q4; t2 = q1; t3 = q3;",
                      por_punto="""s = sample*6.2832;
                                   rr = 0.52 + 0.12*value1 + 0.05*t2;
                                   x = 0.5 + rr*cos(s - t1); y = 0.5 + rr*sin(s - t1);
                                   r = 1; g = 0.15 + 0.4*t3*abs(value1); b = 0.06; a = 0.8;"""))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz * float3(0.985, 0.9, 0.86) - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv).xyz*0.5;
    float l = dot(c, float3(0.6, 0.3, 0.1));
    float3 col = float3(saturate(l*2.0), saturate(l*1.6 - 0.5)*0.6, saturate(l*1.5 - 1.0)*0.5);
    col += float3(0.75, 0.8, 0.95)*pow(saturate(l - 0.75), 2.0)*q1;
    col *= smoothstep(0.0, 0.12, rad);
    col += float3(0.05, 0.01, 0.01)*smoothstep(0.05, 0.3, rad);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 4. Acero Hirviente: un campo liquido que llena toda la pantalla (dominio deformado dos
#    veces) mapeado como metal pulido: negro profundo, reflejos rojo sangre y crestas
#    gris acero que se vuelven blanco frio. El bombo hace hervir la deformacion (y acelera
#    su fase), las guitarras giran el campo; los filos se encienden en naranja con el golpe.
# ---------------------------------------------------------------------------
def acero():
    p = nuevo("Acero Hirviente")
    p.frame = envolventes() + """
        hv = hv + (0.35 + 2.4*eb)*dt; q10 = hv;
        q11 = 0.25*sin(lenta*0.8) + 0.5*sin(fase*0.15);
    """
    p.comp = """shader_body
{
    float2 p = (uv - 0.5) * aspect.xy * 2.2;
    float cs = cos(q11); float sn = sin(q11);
    p = float2(p.x*cs - p.y*sn, p.x*sn + p.y*cs);
    float2 w = p + 0.4*float2(sin(p.y*2.6 + q10*0.7), cos(p.x*2.2 - q10*0.5));
    w += (0.18 + 0.22*q1)*float2(sin(w.y*5.1 - q10*1.3), sin(w.x*4.6 + q10*1.1));
    float f = sin(w.x*3.3 + w.y*2.1 + q10) + 0.8*sin(length(w)*5.0 - q10*1.7) + 0.5*sin(w.y*6.0 - w.x*1.5);
    float c = 0.5 + 0.5*cos(f*4.5);
    float rj = 0.5 + 0.5*cos(f*4.5 + 1.2);
    float3 col = float3(0.6, 0.02, 0.015)*pow(rj, 3.0)*1.2;
    col += float3(0.6, 0.64, 0.72)*pow(c, 14.0)*1.5;
    col += float3(1.0, 0.4, 0.06)*pow(c, 40.0)*q1*1.2;
    col *= 0.85 + 0.15*sin(f*7.0);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 5. Filo Sostenido: dos curvas polares de puntas rectas y afiladas (7 y 11 puntas, onda
#    triangular) que giran en sentidos contrarios, mas rapido con las guitarras. El
#    feedback se espeja en cuatro cuadrantes y se contrae, asi las puntas se multiplican en
#    una simetria dentada que no se queda quieta; cada golpe sacude y estira las puntas,
#    que nacen naranja/blanco frio y se enfrian a rojo sangre.
# ---------------------------------------------------------------------------
def filo():
    p = nuevo("Filo Sostenido")
    p.frame = envolventes() + """
        q10 = 0.68 + 0.1*sin(lenta*1.1 + fase*0.2);
        q11 = 0.16 + 0.12*cos(lenta*0.8 - fase*0.15);
        q12 = 0.006*q1*sin(time*41); q13 = 0.006*q1*cos(time*37);
    """
    p.pixel = """
        zoom = 0.99 + 0.04*q1;
        rot = 0.012*sin(q4*0.8);
        dx = q12; dy = q13;
    """
    pua = """
        s = sample*6.2832;
        v = s*{k}/6.2832 + t1; v = v - int(v); tri = abs(2*v - 1);
        pe = pow(tri, 3);
        rr = 0.04 + (0.26 + 0.14*t2)*pe + 0.03*value1;
        x = t4 + rr*cos(s + t3); y = t5 + rr*sin(s + t3);
    """
    p.olas.append(Ola(samples=512, smoothing=0.0, grueso=False, r=1, g=0.5, b=0.1, a=0.6,
                      por_cuadro="t1 = 0; t2 = q1; t3 = q5 + q4*1.5; t4 = q10; t5 = q11;",
                      por_punto=pua.format(k=7) + "r = 1; g = 0.35 + 0.6*pe*min(t2, 1); b = 0.08 + 0.85*pe*min(t2, 1);"))
    p.olas.append(Ola(samples=512, smoothing=0.0, grueso=False, r=1, g=0.2, b=0.1, a=0.5,
                      por_cuadro="t1 = 0; t2 = q2; t3 = -q5*1.5 - q4*2.2; t4 = q10; t5 = q11;",
                      por_punto=pua.format(k=11) + "r = 0.9; g = 0.12 + 0.6*pe*t2; b = 0.1 + 0.7*pe*t2;"))
    p.warp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    ret = tex2D(sampler_main, m).xyz * float3(0.91, 0.8, 0.76) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float3 c = tex2D(sampler_main, m).xyz;
    float3 col = c*1.1 + GetBlur1(m).xyz*float3(1.0, 0.3, 0.1)*0.35 + GetBlur3(m).xyz*float3(0.6, 0.05, 0.04)*0.12;
    col += float3(0.02, 0.005, 0.006);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 6. Abismo Recursivo: el feedback se copia en cuatro mosaicos de si mismo cada cuadro
#    (sistema de funciones iteradas), asi una curva dentada se vuelve un fractal; cada
#    nivel mas hondo pierde color y queda en gris acero, el mas nuevo es rojo sangre. La
#    proporcion de la curva cambia con las guitarras y cada golpe gira la reticula.
# ---------------------------------------------------------------------------
def abismo():
    p = nuevo("Abismo Recursivo")
    p.frame = envolventes() + evento("gk", 0.45, 0.25) + """
        ox = if(gk, rand(100)*0.01, ox); oy = if(gk, rand(100)*0.01, oy);
        sx2 = sx2 + (ox - sx2)*min(1, 0.25*kf); sy2 = sy2 + (oy - sy2)*min(1, 0.25*kf);
        gm = gm + gk*0.45; gr = gr + (gm - gr)*min(1, 0.2*kf);
        q10 = 0.12*sin(q4*0.4) + gr; q11 = sx2; q12 = sy2;
        sm = sm + (min(q2, 1) - sm)*min(1, 0.03*kf); q13 = 3 + 2*sm; q14 = 4 + sin(lenta*0.7);
    """
    p.olas.append(Ola(samples=360, smoothing=0.2, grueso=True, r=1, g=0.2, b=0.1, a=1,
                      por_cuadro="t1 = q4; t2 = q1; t3 = q13; t4 = q14;",
                      por_punto="""s = sample*6.2832;
                                   x = 0.5 + 0.16*sin(s*t3 + t1) + 0.025*value1;
                                   y = 0.5 + 0.16*sin(s*t4) + 0.025*value1;
                                   r = 0.85 + 0.15*min(t2, 1); g = 0.08 + 0.3*min(t2, 1); b = 0.06 + 0.2*min(t2, 1);
                                   a = 0.4 + 0.3*min(t2, 1);"""))
    p.warp = """shader_body
{
    float2 c = uv - 0.5;
    float cs = cos(q10); float sn = sin(q10);
    float2 rc = float2(c.x*cs - c.y*sn, c.x*sn + c.y*cs);
    float2 u1 = frac(rc*2.0 + 0.5 + float2(q11, q12));
    float3 a = tex2D(sampler_main, u1).xyz;
    float g = dot(a, float3(0.4, 0.4, 0.2));
    a = lerp(a, g*float3(0.85, 0.9, 1.0), 0.35);
    float3 b = tex2D(sampler_main, 0.5 + c*0.985).xyz;
    ret = (a*0.9 + b*0.06) * 0.96 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = saturate(tex2D(sampler_main, uv).xyz - 0.02);
    float3 col = c*2.0 + GetBlur1(uv).xyz*float3(0.8, 0.12, 0.08)*0.9 + GetBlur2(uv).xyz*float3(0.7, 0.14, 0.1)*1.0;
    col += float3(0.02, 0.005, 0.006);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 7. Lluvia de Esquirlas: cada golpe (como mucho 4 por segundo) estalla en un punto
#    distinto de la pantalla (en calma, uno cada 0.9 s): 64 esquirlas diminutas salen
#    disparadas y el feedback se expande desde ese punto, asi dejan estelas largas y finas
#    que nacen acero frio y se enfrian a rojo. La imagen se ve en espejo de punto (cada
#    estallido tiene su gemelo girado 180 grados). Los platillos encienden polvo frio.
# ---------------------------------------------------------------------------
def esquirlas():
    p = nuevo("Lluvia de Esquirlas")
    p.frame = envolventes() + evento("gk", 0.45, 0.25) + """
        gk = bor(gk, above(time - tk, 0.9));
        nk = (nk + gk) % 97; tk = if(gk, time, tk);
        q10 = min(time - tk, 3); q11 = nk;
        q12 = if(gk, 0.2 + rand(600)*0.001, q12);
        q13 = if(gk, 0.2 + rand(600)*0.001, q13);
    """
    p.init = "niv = 1; q12 = 0.5; q13 = 0.5;"
    p.pixel = "cx = q12; cy = q13; zoom = 1.035 + 0.03*q1; rot = 0.008*sin(q5*2);"
    p.figuras.append(Figura(lados=3, instancias=64, rad=0.006, aditiva=True,
                            r=0.85, g=0.9, b=1.0, a=1.0, r2=1.0, g2=0.3, b2=0.1, a2=0.6,
                            por_cuadro="""h = sin(instance*12.9898 + q11*3.71)*43758.5; h = abs(h - int(h));
                                          h2 = sin(instance*7.233 + q11*1.37)*12731.7; h2 = abs(h2 - int(h2));
                                          dir = h*6.2832; dist = sqrt(q10)*(0.15 + 0.45*h2);
                                          x = q12 + cos(dir)*dist; y = q13 + sin(dir)*dist*1.78;
                                          vivo = max(0, 1 - q10*1.3);
                                          a = vivo; a2 = vivo*0.6;
                                          r = 0.85 + 0.15*(1 - vivo); g = 0.4 + 0.5*vivo; b = 0.3 + 0.7*vivo;
                                          rad = 0.007 + 0.012*h2; ang = dir + q10*8;"""))
    p.olas.append(_Ola(samples=160, puntos=True, grueso=False, smoothing=0, r=0.85, g=0.9, b=1, a=1,
                       por_cuadro="t1 = q3;",
                       por_punto="""x = rand(1000)*0.001; y = rand(1000)*0.001;
                                    a = min(t1, 1)*0.8;"""))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz * float3(0.978, 0.91, 0.89) - 0.0025;
}"""
    p.comp = """shader_body
{
    float2 u2 = 1.0 - uv;
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, u2).xyz);
    float3 g = max(GetBlur1(uv).xyz, GetBlur1(u2).xyz);
    float3 col = c*1.8 + g*float3(1.0, 0.3, 0.1)*1.0 + GetBlur3(uv).xyz*float3(0.6, 0.06, 0.04)*0.5;
    col += float3(0.02, 0.005, 0.006);
    """ + TONO + """
}"""
    return p


# ---------------------------------------------------------------------------
# 8. Grietas Vivas: red de grietas finas (crestas de ruido a dos escalas, con una
#    deformacion en zigzag que las quiebra) que se graba en el feedback y se apaga rapido,
#    dejando negro entre grietas. Cada bombo hace avanzar la red de golpe (desgarro) y
#    enciende en acero frio solo las crestas; las guitarras la tuercen.
# ---------------------------------------------------------------------------
def grietas():
    p = nuevo("Grietas Vivas")
    p.frame = envolventes() + "der = der + (0.1 + 1.6*eb)*dt; q10 = der - 100*int(der/100);"
    p.pixel = """
        zoom = 1.004 + 0.03*q1*(1 - rad);
        rot = 0.003*sin(q4*0.5) + 0.012*q2*(rad - 0.3);
    """
    p.warp = """shader_body
{
    float2 w = uv*float2(1.78, 1.0);
    w.x += 0.035*abs(frac(w.y*7.0 + q10*0.5) - 0.5);
    w.y += 0.035*abs(frac(w.x*6.0 - q10*0.3) - 0.5);
    float n1 = tex2D(sampler_noise_hq, w*0.35 + float2(q10*0.11, q10*0.07)).x;
    float n2 = tex2D(sampler_noise_hq, w*0.6 - float2(q10*0.05, q10*0.13)).y;
    float c1 = pow(saturate(1.0 - abs(n1 - 0.5)*2.0), 70.0);
    float c2 = pow(saturate(1.0 - abs(n2 - 0.5)*2.0), 90.0);
    float3 vena = float3(1.0, 0.12, 0.06)*c1*0.5 + float3(1.0, 0.35, 0.1)*c2*0.4;
    ret = tex2D(sampler_main, uv).xyz * float3(0.88, 0.8, 0.8) - 0.012 + vena*(0.9 + 1.2*q1);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv).xyz;
    float l = dot(c, float3(0.6, 0.3, 0.1));
    float3 col = c*2.1 + g*float3(0.9, 0.12, 0.06)*1.4;
    col += float3(0.6, 0.72, 0.9)*pow(saturate(l*1.8 - 0.4), 2.0)*q1;
    col += float3(0.02, 0.005, 0.006);
    """ + TONO + """
}"""
    return p


PRESETS = [fractura, onda_choque, vortice, acero, filo, abismo, esquirlas, grietas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in PRESETS:
        print(fn().guardar(CARPETA))


if __name__ == "__main__":
    main()
