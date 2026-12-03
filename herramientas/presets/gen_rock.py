"""Genera los presets projectK de Rock (rock clasico, en espanol, alternativo, indie, punk).

Version ABSTRACTA / PSICODELICA: nada figurativo (sin escenarios, objetos ni paisajes).
El genero se expresa solo por la paleta (ambar, rojo, blanco calido sobre negro), por el
caracter del movimiento (crudo, saturado, con empuje) y por como responde al ritmo:
el bombo empuja (zoom/escala/brillo), la tarola corta (cambios de forma/salto de fase),
las guitarras (medios) retuercen y giran, los platillos dan destellos finos.

Capas de sincronia (caidas y fases normalizadas por fps, calibradas a 60 fps):
  q1 = bombo (graves, caida corta)
  q2 = guitarras (medios)
  q3 = platillos (agudos, caida muy corta)
  q4 = fase que avanza mas rapido cuando hay medios (giros/barridos)
  q5 = fase lenta (para que en calma siga habiendo movimiento)
  q6 = numero de golpes de bombo detectados (con separacion minima)
  q7 = tarola (salto de medios/agudos sobre su promedio)
  q8 = numero de golpes de tarola detectados (separacion minima 0.22 s)
  q9 = nivel suave de graves (bass_att filtrado)

Uso: python gen_rock.py   (regenera todos los .milk en presets_projectK/Rock)
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Figura  # noqa: E402
from milk import Ola as _Ola  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(AQUI))
CARPETA = os.path.join(RAIZ, "presets_projectK", "Rock")
GENERO = "Rock"

# En projectM la "y" de las olas se estira por la proporcion de la ventana (16:9). Las olas
# "redondas" escriben y en fracciones del ancho y esta linea la corrige.
CORRIGE_Y = "y = 0.5 + (y - 0.5)*0.5625;"


def Ola(**kw):
    kw["por_punto"] = (kw.get("por_punto") or "") + chr(10) + CORRIGE_Y
    return _Ola(**kw)


def envolventes(c_bombo=0.80, c_medio=0.84, c_agudo=0.70, giro=0.03):
    """Envolventes de golpe con caida (independientes de fps) y eventos de bombo/tarola."""
    return f"""
        ff = min(max(fps, 15), 144); dt = 1/ff; kf = 60*dt;
        eb = max(eb*pow({c_bombo}, kf), min(max(bass-0.95,0)*1.6, 1.4));
        em = max(em*pow({c_medio}, kf), min(max(mid-0.95,0)*1.6, 1.4));
        et = max(et*pow({c_agudo}, kf), min(max(treb-0.95,0)*2.0, 1.4));
        st = max(mid - mid_att, 0) + 0.5*max(treb - treb_att, 0);
        es = max(es*pow(0.72, kf), min(st*2.2, 1.4));
        fase = fase + (0.008 + {giro}*em)*kf;
        lenta = lenta + 0.004*kf;
        niv = niv + (min(bass_att, 1.8) - niv)*min(1, 0.05*kf);
        desdeb = desdeb + dt; desdet = desdet + dt;
        evb = above(eb, 0.5)*above(eb, ebp + 0.12)*above(desdeb, 0.16);
        evt = above(es, 0.45)*above(es, esp + 0.1)*above(desdet, 0.22);
        desdeb = if(evb, 0, desdeb); desdet = if(evt, 0, desdet);
        nb = nb + evb; nt = nt + evt;
        ebp = eb; esp = es;
        q1 = eb; q2 = em; q3 = et; q4 = fase; q5 = lenta; q6 = nb; q7 = es; q8 = nt; q9 = niv;
    """


INIT = "niv = 1;"


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.init = INIT
    p.base.update(wave_alpha=0.0, wave_mode=0, zoom=1.0, warp=0.0, decay=1.0)
    return p



# ---------------------------------------------------------------------------
# 1. Alas de Distorsion: dos curvas de Lissajous finas, ambar y blanco calido, en espejo
#    izquierda/derecha (rorschach) sobre negro. El feedback tambien se espeja, asi las
#    estelas forman alas que se doblan; las guitarras retuercen las curvas y el bombo las
#    abre (alcance de las curvas, no el brillo de la pantalla).
# ---------------------------------------------------------------------------
def alas():
    p = nuevo("Alas de Distorsion")
    p.frame = envolventes() + "q10 = 2 + (q8 % 3);"
    p.pixel = """
        zoom = 1.010 + 0.03*q1*(1 - rad) + 0.006*sin(rad*7 - q5*5);
        rot = 0.012*sin(q4*0.7)*(1 - rad);
        dy = -0.002 - 0.004*q2*y;
    """
    curva = """
        s = sample*6.2832;
        k = 0.85 + 0.35*value1 + 0.5*t2;
        xx = sin(s*{a} + t1)*0.30*k;
        yy = sin(s*t3 + t1*0.6)*cos(s + t1*{f})*0.32*k;
        x = 0.5 + xx; y = 0.5 + yy;
    """
    p.olas.append(Ola(samples=512, smoothing=0.6, grueso=False, r=1.0, g=0.9, b=0.7, a=0.9,
                      por_cuadro="t1 = q4; t2 = q1; t3 = q10;",
                      por_punto=curva.format(a=3, f=0.3) + "r = 1; g = 0.8 + 0.2*sin(s*2); b = 0.55; a = 0.7 + 0.3*min(t2, 1);"))
    p.olas.append(Ola(samples=512, smoothing=0.6, grueso=False, r=1.0, g=0.3, b=0.1, a=0.8,
                      por_cuadro="t1 = -q4*1.3 + 1.7; t2 = q1; t3 = q10 + 1;",
                      por_punto=curva.format(a=2, f=0.5) + "r = 1; g = 0.35 + 0.2*q2; b = 0.08;"))
    p.warp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    ret = tex2D(sampler_main, m).xyz * float3(0.91, 0.84, 0.74) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float3 c = tex2D(sampler_main, m).xyz;
    float3 g1 = GetBlur1(m).xyz;
    float3 g3 = GetBlur3(m).xyz;
    float3 col = c*1.2 + g1*float3(1.0, 0.5, 0.2)*0.35 + g3*float3(0.9, 0.2, 0.05)*0.25;
    col += float3(0.02, 0.005, 0.002);
    ret = 1.0 - exp(-col*1.3);
}"""
    return p


# ---------------------------------------------------------------------------
# 2. Garganta Infinita: tunel infinito de lineas finas en coordenadas polares; el bombo
#    acelera la caida hacia el fondo, las guitarras tuercen las paredes y la tarola
#    cambia el numero de espirales.
# ---------------------------------------------------------------------------
def garganta():
    p = nuevo("Garganta Infinita")
    p.frame = envolventes() + """
        prof = prof + (0.35 + 2.2*eb)*dt;
        q10 = prof;
        q11 = 2 + (q8 % 3);
        q12 = 0.07*sin(lenta*1.3) + 0.03*sin(fase*0.7);
        q13 = 0.05*cos(lenta*0.9);
        q14 = sin(fase*0.5)*1.5;
    """
    p.comp = """shader_body
{
    float2 p = (uv - 0.5 - float2(q12, q13)) * aspect.xy;
    p += 0.02*q2*sin(p.yx*14.0 + time*3.0);
    float r = length(p) + 0.002;
    float a = atan2(p.y, p.x);
    float z = 0.16/r + q10;
    float l1 = pow(0.5 + 0.5*sin(z*7.0 + a*q11 + q14*sin(z*0.6)), 14.0);
    float l2 = pow(0.5 + 0.5*sin(z*11.0 - a*(q11 + 2.0)), 22.0);
    float aro = pow(0.5 + 0.5*sin(z*3.0 - 1.0), 30.0);
    float fondo = smoothstep(0.0, 0.32, r);
    float3 colA = lerp(float3(1.0, 0.18, 0.04), float3(1.0, 0.62, 0.18), 0.5 + 0.5*sin(z*0.9));
    float3 col = colA*l1*1.2 + float3(1.0, 0.85, 0.65)*l2*0.9 + float3(1.0, 0.4, 0.1)*aro*0.8;
    col *= fondo * (0.85 + 0.35*q1);
    col += float3(0.08, 0.018, 0.006)*fondo*(0.7 + 0.3*sin(z*2.0 + a*2.0));
    ret = 1.0 - exp(-col*1.4);
}"""
    return p


# ---------------------------------------------------------------------------
# 3. Marea de Medios: remolinos liquidos por per_pixel (sin/cos de rad y ang) que arrastran
#    un anillo de osciloscopio; la luminancia se mapea a una rampa negro-rojo-ambar-blanco
#    con bandas de contorno que ciclan.
# ---------------------------------------------------------------------------
def marea():
    p = nuevo("Marea de Medios")
    p.frame = envolventes(giro=0.05)
    p.pixel = """
        rot = 0.045*sin(rad*9 - q5*6)*(0.5 + q2);
        zoom = 1.0 + 0.025*sin(ang*4 + q4) + 0.05*q1*(0.3 + rad);
        dx = 0.004*sin(y*9 + q5*3);
        dy = 0.004*cos(x*7 - q5*2);
    """
    p.olas.append(Ola(samples=400, smoothing=0.5, grueso=True, r=1, g=1, b=1, a=1,
                      por_cuadro="t1 = q4; t2 = q1;",
                      por_punto="""s = sample*6.2832;
                                   rr = 0.12 + 0.07*value1 + 0.08*t2;
                                   x = 0.5 + rr*cos(s + t1); y = 0.5 + rr*sin(s + t1);
                                   r = 1; g = 1; b = 1; a = 0.8;"""))
    p.warp = """shader_body
{
    float2 n = tex2D(sampler_noise_lq, uv*0.6 + float2(time*0.01, -time*0.013)).xy - 0.5;
    ret = tex2D(sampler_main, uv + n*0.004).xyz * 0.972 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv).xyz*0.6;
    float l = dot(c, float3(0.4, 0.4, 0.2));
    l = l + 0.12*sin(l*22.0 - time*2.5);
    float3 col = float3(saturate(l*2.4), saturate(l*2.0 - 0.45)*0.8, saturate(l*1.8 - 1.0)*0.65);
    col *= 0.85 + 0.3*q1;
    col += float3(0.05, 0.01, 0.004)*(0.6 + 0.4*sin(uv.x*6.0 + uv.y*4.0 + time*0.4));
    ret = 1.0 - exp(-col*1.5);
}"""
    return p



# ---------------------------------------------------------------------------
# 4. Caleidoscopio Crudo: el feedback se pliega en N gajos (5, 6 u 8; cambia con cada
#    tarola) alrededor de un origen que respira con las guitarras. Lo alimentan dos
#    curvas finas; las estelas se oscurecen rapido para que quede negro entre gajos.
# ---------------------------------------------------------------------------
def caleido():
    p = nuevo("Caleidoscopio Crudo")
    p.frame = envolventes(giro=0.04) + """
        sel = q8 % 3; ng = if(equal(sel, 0), 6, if(equal(sel, 1), 5, 8));
        q10 = q4*0.35;
        q11 = 0.05*sin(q5*2) + 0.06*q2;
        q12 = 6.2832/ng;
        q13 = 0.5 + 0.07*sin(q5*1.3) + 0.05*q2*sin(q4*2.1);
        q14 = 0.5 + 0.06*cos(q5*0.9) + 0.04*q2*cos(q4*1.7);
    """
    p.olas.append(Ola(samples=400, smoothing=0.3, grueso=False, r=1, g=0.85, b=0.6, a=1,
                      por_cuadro="t1 = q4; t2 = q1; t3 = q13; t4 = q14;",
                      por_punto="""s = sample*6.2832;
                                   rr = 0.05 + (0.22 + 0.12*t2)*sample + 0.03*value1;
                                   x = t3 + rr*cos(s*3 + t1); y = t4 + rr*sin(s*2 - t1*0.7);
                                   r = 1; g = 0.85 - 0.4*sample; b = 0.6 - 0.45*sample;"""))
    p.olas.append(Ola(samples=300, smoothing=0.3, grueso=False, r=1, g=0.35, b=0.1, a=1,
                      por_cuadro="t1 = q4; t2 = q2; t3 = q13; t4 = q14;",
                      por_punto="""s = sample*6.2832;
                                   rr = 0.12 + 0.18*sin(s*5 + t1*1.5) + 0.05*value1;
                                   x = t3 + rr*cos(s - t1); y = t4 + rr*sin(s - t1);
                                   r = 1; g = 0.3 + 0.3*t2; b = 0.06;"""))
    p.warp = """shader_body
{
    float2 o = float2(q13, q14);
    float2 p = (uv - o) * aspect.xy;
    float r = length(p);
    float seg = q12;
    float a = atan2(p.y, p.x) + q10*0.1 + q11*r*4.0;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 k = r*(0.975 - 0.035*q1)*float2(cos(a), sin(a));
    float2 u2 = k/aspect.xy + o;
    ret = tex2D(sampler_main, u2).xyz * float3(0.915, 0.84, 0.74) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 o = float2(q13, q14);
    float2 p = (uv - o) * aspect.xy;
    float r = length(p);
    float seg = q12;
    float a = atan2(p.y, p.x) + q10;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 u2 = r*float2(cos(a), sin(a))/aspect.xy + o;
    float3 c = tex2D(sampler_main, u2).xyz;
    float3 col = c*1.15 + GetBlur1(u2).xyz*float3(1.0, 0.5, 0.2)*0.5 + GetBlur3(u2).xyz*float3(0.9, 0.2, 0.05)*0.2;
    col += float3(0.015, 0.004, 0.002);
    ret = 1.0 - exp(-col*1.4);
}"""
    return p


# ---------------------------------------------------------------------------
# 5. Espirografo Ardiente: dos hipotrocoides cuya proporcion se desliza hacia un valor
#    nuevo con cada tarola. El feedback abre las estelas hacia afuera desde un centro que
#    viaja con las guitarras y gira en un sentido u otro segun la tarola: encaje de luz
#    que se enfria de blanco a ambar y a rojo.
# ---------------------------------------------------------------------------
def espirografo():
    p = nuevo("Espirografo Ardiente")
    p.frame = envolventes() + """
        sel = q8 % 4;
        meta = if(equal(sel,0), 0.3, if(equal(sel,1), 0.375, if(equal(sel,2), 0.4286, 0.2857)));
        prop = prop + (meta - prop)*min(1, 0.04*kf); q10 = prop;
        sg = if(q8 % 2, 1, -1); giro = giro + (sg - giro)*min(1, 0.06*kf);
        q11 = 0.5 + 0.16*sin(fase*0.6) + 0.04*sin(lenta*2.3);
        q12 = 0.5 + 0.10*cos(fase*0.45 + 1) + 0.03*cos(lenta*1.7);
        q13 = giro;
    """
    p.init = INIT + " prop = 0.3; giro = 1;"
    p.pixel = """
        cx = q11; cy = q12;
        zoom = 1.02 + 0.03*q1;
        rot = 0.02*q13*(1 + q2);
    """
    hipo = """
        s = sample*6.2832*{vueltas};
        rr = t3; R = 1;
        d = 0.6 + 0.35*t2 + 0.15*value1;
        xx = (R - rr)*cos(s + t1) + d*rr*cos((R - rr)/rr*s);
        yy = (R - rr)*sin(s + t1) - d*rr*sin((R - rr)/rr*s);
        x = t4 + xx*{esc}; y = t5 + yy*{esc};
    """
    p.olas.append(Ola(samples=512, smoothing=0.0, grueso=False, r=1, g=0.9, b=0.75, a=0.9,
                      por_cuadro="t1 = q4; t2 = q1; t3 = q10; t4 = q11; t5 = q12;",
                      por_punto=hipo.format(vueltas=9, esc=0.3) + "r = 1; g = 0.85; b = 0.6; a = 0.55;"))
    p.olas.append(Ola(samples=512, smoothing=0.0, grueso=False, r=1, g=0.5, b=0.2, a=0.7,
                      por_cuadro="t1 = -q4*0.8; t2 = q2; t3 = 1 - q10; t4 = q11; t5 = q12;",
                      por_punto=hipo.format(vueltas=6, esc=0.19) + "r = 1; g = 0.45; b = 0.1; a = 0.5;"))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz * float3(0.93, 0.85, 0.72) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 col = c*1.0 + GetBlur1(uv).xyz*0.5*float3(1.0, 0.55, 0.25) + GetBlur3(uv).xyz*float3(0.8, 0.16, 0.04)*0.12;
    col += float3(0.02, 0.005, 0.002);
    ret = 1.0 - exp(-col*1.4);
}"""
    return p


# ---------------------------------------------------------------------------
# 6. Interferencia Saturada: moire de dos familias de anillos concentricos cuyos centros
#    bailan con las guitarras. Valles negros y crestas en rampa rojo-ambar-blanco; el
#    bombo comprime los anillos y cada tarola salta la frecuencia (el patron se reacomoda).
# ---------------------------------------------------------------------------
def interferencia():
    p = nuevo("Interferencia Saturada")
    p.frame = envolventes() + """
        q10 = 0.5 + 0.22*sin(fase*0.9) + 0.05*sin(lenta*3);
        q11 = 0.5 + 0.18*cos(fase*0.7 + 1);
        q12 = 0.5 + 0.22*sin(fase*0.8 + 3.1);
        q13 = 0.5 + 0.18*cos(fase*1.1 + 2);
        ph = ph + (0.5 + 3*eb)*dt; q14 = ph;
        sel = q8 % 3; meta = if(equal(sel,0), 62, if(equal(sel,1), 44, 84));
        fr = fr + (meta - fr)*min(1, 0.35*kf); q15 = fr;
    """
    p.init = INIT + " fr = 62;"
    p.comp = """shader_body
{
    float2 a1 = (uv - float2(q10, q11)) * aspect.xy;
    float2 a2 = (uv - float2(q12, q13)) * aspect.xy;
    float d1 = length(a1);
    float d2 = length(a2);
    float fr = q15 - 12.0*q1;
    float m = sin(d1*fr - q14*6.0) * sin(d2*fr + q14*4.0);
    float m2 = sin((d1 - d2)*30.0 + q14*2.0);
    float v = saturate(0.5 + 0.6*m);
    float l = pow(v, 2.4);
    float3 col = float3(saturate(l*2.6), saturate(l*2.6 - 0.9)*0.75, saturate(l*2.6 - 1.8)*0.7);
    col += float3(1.0, 0.55, 0.15)*pow(0.5 + 0.5*m2, 40.0)*0.45;
    ret = 1.0 - exp(-col*1.5);
}"""
    return p


# ---------------------------------------------------------------------------
# 7. Desgarro en Espejo: filamentos de osciloscopio que corren de lado a lado, arrastrados
#    por un flujo que los ondula. Cada tarola desgarra la imagen en franjas diagonales
#    desplazadas (quedan grabadas en el feedback) y el bombo escala la trama. La pantalla
#    se ve en espejo doble (como el eco de video en ambos ejes), sin centro fijo.
# ---------------------------------------------------------------------------
def desgarro():
    p = nuevo("Desgarro en Espejo")
    p.frame = envolventes() + """
        tg = max(tg*pow(0.6, kf), evt); q11 = tg;
        q10 = nt % 97;
    """
    p.pixel = """
        zoom = 1.0 + 0.035*q1;
        dx = 0.0035*sin(y*12 + q5*3)*(0.6 + q2);
        dy = 0.0025*sin(x*9 - q4*0.7);
    """
    for i, (yy, col, f) in enumerate([(0.32, (1.0, 0.85, 0.6), 7), (0.5, (1.0, 0.35, 0.08), 5),
                                      (0.68, (1.0, 0.6, 0.2), 9)]):
        p.olas.append(_Ola(samples=256, smoothing=0.4, grueso=False, r=col[0], g=col[1], b=col[2], a=1,
                           por_cuadro="t1 = q4; t2 = q2; t3 = q1;",
                           por_punto=f"""x = sample;
                                         y = {yy} + value1*(0.08 + 0.1*t2) + 0.06*sin(sample*{f} + t1*{1 + 0.3*i:.1f});
                                         a = 0.6 + 0.4*min(t3, 1);"""))
    p.warp = """shader_body
{
    float d = uv.x*1.3 + uv.y;
    float band = floor(d*9.0);
    float h = frac(sin(band*78.233 + q10*3.17)*43758.5453);
    float2 dir = float2(0.6, -0.8);
    float2 u2 = uv + dir*(h - 0.5)*0.09*q11;
    ret = tex2D(sampler_main, u2).xyz * float3(0.955, 0.9, 0.82) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 u1 = uv;
    float2 u2 = 1.0 - uv;
    float3 c = max(tex2D(sampler_main, u1).xyz, tex2D(sampler_main, u2).xyz);
    float3 g = GetBlur1(u1).xyz + GetBlur1(u2).xyz;
    float3 col = c*1.3 + g*float3(1.0, 0.45, 0.15)*0.45;
    col += float3(0.015, 0.004, 0.002);
    ret = 1.0 - exp(-col*1.5);
}"""
    return p


# ---------------------------------------------------------------------------
# 8. Venas de Corriente: polvo de luz que un campo de flujo arrastra; un realce de bordes
#    suave en el feedback lo convierte en filamentos y venas finas ambar sobre negro. El
#    bombo hincha el flujo, los platillos siembran chispas blancas.
# ---------------------------------------------------------------------------
def venas():
    p = nuevo("Venas de Corriente")
    p.frame = envolventes()
    p.pixel = """
        dx = 0.0065*sin(y*11 + q5*2.2 + sin(x*5 + q4)) * (0.6 + q2);
        dy = 0.0065*cos(x*9 - q5*1.7 + sin(y*6)) * (0.6 + q2);
        zoom = 1.0 + 0.03*q1*(1 - rad);
    """
    # El polvo nace alrededor de 8 emisores que viajan despacio; el flujo arrastra sus
    # estelas y las convierte en venas que se ramifican.
    p.olas.append(_Ola(samples=240, puntos=True, grueso=True, smoothing=0, r=1, g=0.7, b=0.3, a=1,
                       por_cuadro="t1 = q5; t2 = q1; t3 = q3; t4 = q4;",
                       por_punto="""k = int(sample*8);
                                    ex = 0.5 + 0.38*sin(t1*(0.7 + 0.13*k) + k*1.9 + 0.3*sin(t4*0.5 + k));
                                    ey = 0.5 + 0.36*cos(t1*(0.5 + 0.11*k) + k*2.7);
                                    j = 0.006 + 0.02*t2;
                                    x = ex + (rand(1000)*0.001 - 0.5)*j; y = ey + (rand(1000)*0.001 - 0.5)*j*1.7;
                                    r = 1; g = 0.55 + 0.4*t3; b = 0.2 + 0.5*t3;
                                    a = 0.25 + 0.35*min(t2, 1);"""))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv).xyz;
    ret = (c + (c - b)*0.08) * 0.982 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.5, 0.35, 0.15))*1.6 + GetBlur1(uv).x*0.35;
    float3 col = float3(saturate(l*2.2), saturate(l*1.9 - 0.35)*0.75, saturate(l*1.7 - 0.9)*0.6);
    col += float3(0.8, 0.2, 0.04)*GetBlur2(uv).x*1.1 + float3(0.012, 0.003, 0.001);
    ret = 1.0 - exp(-col*1.5);
}"""
    return p


PRESETS = [alas, garganta, marea, caleido, espirografo, interferencia, desgarro, venas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in PRESETS:
        print(fn().guardar(CARPETA))


if __name__ == "__main__":
    main()
