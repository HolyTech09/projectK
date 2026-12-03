"""Genera los presets projectK de Electronica (house, techno, trance, EDM, drum and bass).

Ejecutar:  python herramientas/presets/gen_electronica.py
Escribe en presets_projectK/Electronica. Todos son ABSTRACTOS / psicodelicos (nada figurativo).
Cada uno usa una tecnica distinta:
  1. Respiracion Hipnotica   - lissajous en espejo de 4 pliegues con estela de feedback que respira.
  2. Tunel de Fase           - tunel infinito procedural (1/r, angulo) que se tuerce, en shader comp.
  3. Caleido Acido           - feedback liquido (remolino per_pixel fuerte) doblado en 8-10 pliegues
                               cuyo centro deambula.
  4. Curvas de Nivel         - contornos de un plasma dibujados en el warp: estela torcida, paleta
                               cian / magenta / ultravioleta.
  5. Vortice de Chispas      - chispas en dos vortices excentricos; cada 8 golpes se tragan y se
                               escupen (zoom < 1 / > 1).
  6. Moire Ultravioleta      - interferencia de tres fuentes de anillos que se cruzan.
  7. Recursion Infinita      - poligonos finos anidados al infinito por zoom+giro con deriva de tono.
  8. Espirografo Doble       - dos hipotrocoides no enteros que cruzan el centro, descentrados.

El genero se expresa por paleta (neon cian, magenta, lima, ultravioleta), por la repeticion
hipnotica y por la respuesta al bombo en negras (four-on-the-floor): caidas cortas.

Sincronia comun (ver ritmo()): q1 = envolvente de graves (caida corta), q2 = medios,
q3 = agudos, q4 = contador de golpes 0..3 (cambia el neon en cada bombo), q5 = fase que avanza
mas rapido con la energia (sin limite: solo ecuaciones), q6 = destello del golpe,
q12 = energia sostenida, q13 = pulso largo de "drop", q14 = cuenta de golpes,
q15 = q5 envuelto para shaders.

Coordenadas: las olas corrigen el aspecto (unidades del ancho; en 16:9 la y visible es
aprox. 0.5 +- 0.28). En los shaders el aspecto sale de texsize.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(AQUI))
CARPETA = os.path.join(RAIZ, "presets_projectK", "Electronica")
PREFIJO = "projectK - Electronica - "
DOSPI20 = 125.663706


def ritmo(caida=0.80, umbral=1.18, refractario=0.22):
    """Bloque per_frame con las envolventes de sincronia (caida corta para 120-175 BPM)."""
    return f"""
        eb = max(0, bass - bass_att*0.92);
        em = max(0, mid - mid_att*0.92);
        et = max(0, treb - treb_att*0.92);
        q1 = min(1.6, max(q1*{caida}, eb*2.2));
        q2 = min(1.6, max(q2*{caida + 0.06:.2f}, em*2.0));
        q3 = min(1.6, max(q3*{caida - 0.10:.2f}, et*2.0));
        pulso = above(bass, bass_att*{umbral})*above(time, tgolpe + {refractario});
        tgolpe = if(pulso, time, tgolpe);
        cuenta = cuenta + pulso;
        q4 = cuenta % 4;
        q14 = cuenta;
        q6 = max(q6*0.82, pulso);
        fase = fase + (0.012 + 0.03*q1 + 0.012*q2)*60/max(fps, 20);
        q5 = fase;
        q15 = fase - int(fase/{DOSPI20})*{DOSPI20};
        lento = if(below(lento, 0.01), max(bass_att, 0.5), lento + (bass_att - lento)*0.25/max(fps, 20));
        q12 = min(1.5, max(0, bass_att - 0.6));
        drop = above(bass_att, lento*1.3)*above(time, tdrop + 4);
        tdrop = if(drop, time, tdrop);
        q13 = max(q13*0.985, drop);
    """


# Neon: 0 cian, 1 magenta, 2 lima, 3 ultravioleta.
TABLA_NEON = [(0.0, 1.0, 1.0), (1.0, 0.0, 0.85), (0.45, 1.0, 0.0), (0.45, 0.1, 1.0)]


def neon(var, base="q4"):
    """Asigna {var}r, {var}g, {var}b = color neon segun el indice 0..3."""
    c = f"({base})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{TABLA_NEON[i][k]}" for i in range(4) if TABLA_NEON[i][k]]
        comps.append(" + ".join(partes) if partes else "0")
    return f"{var}r = {comps[0]}; {var}g = {comps[1]}; {var}b = {comps[2]};"


# --------------------------------------------------------------------------- 1
def respiracion():
    """Lissajous 3:4 que se tuerce, dibujado en 4 copias espejo (mariposa de 4 alas).
    El feedback hace zoom hacia afuera con giro lento: las estelas respiran con el bombo."""
    p = Preset(PREFIJO + "Respiracion Hipnotica")
    p.base.update(decay=0.95, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        zoom = 1.015 + 0.06*q1;
        rot = 0.012*sin(time*0.21) + 0.02*q2*sign(sin(time*0.13));
        q7 = 3 + int(q14/16) % 3;
        h = time*0.15 + q4*0.25;
        q8 = 0.5 + 0.5*sin(h*6.28);
    """
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        p.olas.append(Ola(samples=360, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
            t = sample*6.28318;
            tor = 0.6*sin(q5*0.7) + 0.5*q2;
            px = sin(q7*t + q5*0.5) * (0.16 + 0.07*q1);
            py = sin((q7+1)*t + tor) * (0.11 + 0.05*q1) + 0.03*value1*q3;
            px = px + 0.05*sin(t*7 + q5)*q2;
            x = 0.5 + {sx}*px;
            y = 0.5 + {sy}*py;
            k = 0.5 + 0.5*sin(t*2 + q5);
            r = q8*0.9 + 0.1; g = (1 - q8)*0.9*k + 0.1; b = 1;
            a = 0.35 + 0.35*q1;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.94 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv);
    ret = c*(0.75 + 0.5*q1) + g*(0.2 + 0.7*q1);
}"""
    return p


# --------------------------------------------------------------------------- 2
def tunel_fase():
    """Tunel infinito: coordenadas (1/r, angulo) con franjas finas que se tuercen; el bombo
    empuja el viaje y abre el centro. Los medios cambian el numero de brazos del giro."""
    p = Preset(PREFIJO + "Tunel de Fase")
    p.base.update(decay=0.5, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        viaje = viaje + (0.5 + 2.2*q1 + 0.6*q13)/max(fps, 20);
        viaje = viaje - int(viaje/40)*40;
        q7 = viaje;
        q8 = 0.12*sin(time*0.31) + 0.05*sin(time*0.77);
        q9 = 0.08*cos(time*0.27);
        q10 = time*0.05 - int(time*0.05);
        tw = tw + (0.2 + 0.8*q2)/max(fps, 20)*sign(sin(time*0.09) + 0.01);
        tw = tw - int(tw/62.83)*62.83;
        q11 = tw;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q8, q9);
    d.x *= asp;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.25/r + q7;
    float aa = a + q11 + z*0.35;
    float anillos = pow(abs(sin(z*6.28318)), 18.0);
    float rayos = pow(abs(sin(aa*4.0)), 40.0)*saturate(r*4.0);
    float cruce = pow(abs(sin(z*3.14159 + aa*3.0)), 30.0);
    float lum = (anillos*0.8 + rayos*0.7 + cruce*1.1)*saturate(r*3.0 - 0.05);
    float t = frac(z*0.15 + q10 + q4*0.25);
    float3 pal = 0.5 + 0.5*cos(6.28318*(t + float3(0.5, 0.83, 0.17)));
    pal = pal*float3(0.8, 0.6, 1.0) + float3(0.0, 0.05, 0.15);
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float3 c = pal*lum*(0.75 + 0.9*q1) + viejo*0.35;
    c += float3(0.6, 0.1, 1.0)*0.25*q1*saturate(0.15/r - 0.3);
    ret = saturate(c);
}"""
    return p


# --------------------------------------------------------------------------- 3
def caleido():
    """Feedback liquido: un remolino per_pixel fuerte (rot y zoom con senos de rad y ang) tuerce
    un trazo fino de espectro; el comp lo dobla en 8-10 pliegues espejo cuyo centro deambula con
    la fase (nunca una estrella fija en medio)."""
    p = Preset(PREFIJO + "Caleido Acido")
    p.base.update(decay=0.95, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        q7 = q15*0.15;
        q8 = 0.12*sin(q15*0.31) + 0.05*sin(time*0.23);
        q9 = 0.09*cos(q15*0.27) + 0.04*cos(time*0.19);
        q10 = 8 + 2*(int(q14/16) % 2);
        zoom = 1.03 + 0.05*q1;
    """
    p.pixel = """
        rot = 0.08*sin(rad*9 - time*1.7) + 0.07*q2*cos(ang*3 + time) + 0.02*sin(ang*2 - time*0.4);
        zoom = zoom + 0.06*sin(rad*14 - time*3)*(0.4 + q1);
        dx = 0.006*sin(y*11 + time*1.3);
        dy = 0.006*cos(x*9 - time*1.1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
        t = sample*6.28318;
        rr = 0.2 + 0.08*value1*(0.5 + q1) + 0.06*sin(t*3 + q5*2);
        x = 0.5 + 0.08*sin(q5*0.4) + rr*cos(t + q5)*1.2;
        y = 0.5 + 0.06*cos(q5*0.33) + rr*sin(t*2 + q5);
        """ + neon("", "(q4 + int(sample*4)) % 4") + """
        a = 0.85;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
        t = sample*6.28318;
        x = 0.5 + (0.26 + 0.05*value1)*cos(t*3 - q5)*sin(t + q5*0.2);
        y = 0.5 + (0.18 + 0.05*value1)*sin(t*2 + q5*0.7);
        sel = (q4 + 1 + int(sample*3)) % 4;
        """ + neon("", "sel") + """
        a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.1;
    ret = saturate(c*0.96 - 0.005);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q8, q9);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q7;
    float seg = 6.28318/q10;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p + float2(q8, q9)*0.5;
    float3 c = tex2D(sampler_main, u).xyz;
    float3 g = GetBlur1(u);
    ret = c*(1.0 + 0.5*q1) + g*(0.2 + 0.6*q1);
}"""
    return p


# --------------------------------------------------------------------------- 4
def curvas_nivel():
    """Lineas de contorno finas de un plasma que hierve, dibujadas en el shader WARP: el
    feedback (giro per_pixel que se tuerce) las arrastra y cada linea deja estela torcida.
    Paleta restringida a cian / magenta / ultravioleta; cada bombo salta la fase."""
    p = Preset(PREFIJO + "Curvas de Nivel")
    p.base.update(decay=0.9, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        f = f + (0.25 + 1.2*q1 + 0.4*q2)/max(fps, 20);
        f = f - int(f/62.83)*62.83;
        q7 = f;
        q8 = 3.2 + 1.2*q12;
        q9 = time*0.04 - int(time*0.04);
        zoom = 1.012 + 0.03*q1;
    """
    p.pixel = """
        rot = 0.025*sin(rad*6 - time*0.9) + 0.02*q2*sin(ang*2 + time*0.5);
        zoom = zoom + 0.01*sin(ang*3 + time*0.7);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*0.86 - 0.006;
    float asp = texsize.x/texsize.y;
    float esc = clamp(texsize.y/600.0, 0.45, 1.0);
    float2 p = (uv - 0.5)*float2(asp, 1.0)*3.0;
    float v = sin(p.x*1.7 + q7) + sin(p.y*2.1 - q7*0.7)
            + sin((p.x + p.y)*1.3 + q7*0.5) + sin(length(p - float2(sin(q7*0.3), cos(q7*0.4)))*2.5 - q7);
    float k = v*q8*esc;
    float lin = pow(abs(sin(k)), 26.0);
    float lin2 = pow(abs(sin(k*0.5 + 0.8)), 30.0);
    float t = frac(v*0.1 + q9);
    float s = 0.5 + 0.5*sin(t*6.28318);
    float3 cian = float3(0.0, 0.95, 1.0);
    float3 mag = float3(1.0, 0.05, 0.8);
    float3 uvc = float3(0.45, 0.1, 1.0);
    float3 pal = lerp(lerp(uvc, cian, s), mag, saturate(sin(t*12.566 + 1.0)));
    float3 col = pal*lin*(0.45 + 0.7*q1) + float3(1.0, 0.3, 1.0)*lin2*(0.2 + 0.6*q3);
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(0.9 + 0.4*q1) + GetBlur1(uv)*(0.2 + 0.5*q1);
}"""
    return p


# --------------------------------------------------------------------------- 5
def vortice():
    """Dos vortices excentricos que deambulan: chispas sembradas desde el centro hasta el borde
    en brazos que ocupan todo el ancho. Cada 8 golpes el feedback se traga la espiral hacia
    adentro (zoom < 1) y los 8 siguientes la escupe hacia afuera con cada bombo."""
    p = Preset(PREFIJO + "Vortice de Chispas")
    p.base.update(decay=0.97, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        q7 = 0.6 + 0.6*q1 + 0.2*q13;
        q8 = sign(sin(time*0.11) + 0.2);
        q9 = 0.5 + 0.22*sin(time*0.17 + q15*0.1);
        q10 = 0.5 + 0.14*cos(time*0.13);
        q11 = 1 - 2*above(q14 % 16, 7);
        cx = q9; cy = q10;
    """
    p.pixel = """
        ddx = x - q9; ddy = y - q10;
        dd = sqrt(ddx*ddx*1.8 + ddy*ddy);
        rot = q8*(0.05 + 0.05*q2)*(1.1 - dd);
        zoom = 1 + q11*(0.012 + 0.04*q1) - 0.01*dd;
        dx = 0.005*sin(y*12 + time*2)*(0.5 + q3);
        dy = 0.005*cos(x*10 - time*1.6)*(0.5 + q3);
    """
    for i, fase in enumerate((0.0, 1.7)):
        p.olas.append(Ola(samples=400, puntos=True, grueso=True, aditiva=True, smoothing=0.0,
                          por_punto=f"""
            n = sample*400;
            an = n*2.39996 + q5*{0.6 + i*0.5} + {fase};
            u = n*0.61803 - int(n*0.61803);
            rr = 0.42*sqrt(u)*q7 + 0.01*value1;
            ox = {'0.5 + 0.2*sin(q5*0.21)' if i == 0 else '0.5 - 0.22*cos(q5*0.17)'};
            oy = {'0.5 + 0.08*cos(q5*0.3)' if i == 0 else '0.5 + 0.09*sin(q5*0.23)'};
            x = ox + rr*cos(an)*1.5;
            y = oy + rr*sin(an)*0.75;
            sel = (q4 + {i*2} + int(u*2)) % 4;
            {neon("", "sel")}
            a = 0.3 + 0.4*q1*(1 - u*0.5) + 0.3*q3*u;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.97 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(1.1 + 0.5*q1) + GetBlur1(uv)*(0.4 + 0.7*q1);
}"""
    return p


# --------------------------------------------------------------------------- 6
def moire():
    """Interferencia: tres fuentes de ondas circulares que deambulan; la suma se afila en
    franjas de moire lima/ultravioleta. El bombo comprime la longitud de onda."""
    p = Preset(PREFIJO + "Moire Ultravioleta")
    p.base.update(decay=0.5, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        q7 = 0.25*sin(time*0.23); q8 = 0.18*cos(time*0.31);
        q9 = 0.25*sin(time*0.19 + 2); q10 = 0.18*cos(time*0.17 + 1);
        q11 = 0.2*sin(time*0.13 + 4); q16 = 0.15*cos(time*0.29 + 3);
        ph = ph + (1.5 + 6*q1)/max(fps, 20);
        ph = ph - int(ph/62.83)*62.83;
        q17 = ph;
        q18 = 38 + 10*q1;
        q19 = time*0.03 - int(time*0.03);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q18*clamp(texsize.y/600.0, 0.5, 1.0);
    float d1 = length(p - float2(q7, q8));
    float d2 = length(p - float2(q9, q10));
    float d3 = length(p - float2(q11, q16));
    float v = sin(d1*fq - q17) + sin(d2*fq - q17*1.1) + sin(d3*fq*0.7 + q17*0.8);
    float m = pow(saturate(abs(v)/3.0), 3.0)*3.0;
    float fino = pow(abs(sin(v*1.5708)), 24.0);
    float t = frac(v*0.08 + q19 + d1*0.3);
    float3 uvc = float3(0.5, 0.1, 1.0);
    float3 lima = float3(0.5, 1.0, 0.05);
    float3 col = lerp(uvc, lima, smoothstep(0.55, 0.95, sin(t*6.28318)));
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float3 c = col*(m*0.45 + fino*0.9)*(0.6 + 0.9*q1) + float3(1.0, 0.1, 0.8)*fino*(0.25 + 0.5*q3);
    ret = saturate(c + viejo*0.3);
}"""
    return p


# --------------------------------------------------------------------------- 7
def recursion():
    """Dos poligonos de contorno fino que giran en sentidos opuestos; el comp los repite en 6
    copias anidadas (cada una mas chica, girada y con el tono corrido): recursion infinita.
    El bombo separa las capas (cambia la escala entre copias) y los medios tuercen el giro."""
    p = Preset(PREFIJO + "Recursion Infinita")
    p.base.update(tex_wrap=0, decay=0.8, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        zoom = 1.025 + 0.06*q1;
        rot = 0.015*sign(sin(time*0.2) + 0.1);
        q7 = 1.45 + 0.35*q1;
        tw = tw + (0.15 + 0.6*q2)/max(fps, 20)*sign(sin(time*0.2) + 0.1);
        tw = tw - int(tw/62.83)*62.83;
        q8 = 0.25*sin(tw);
        q9 = cos(q8); q10 = sin(q8);
    """
    p.figuras.append(Figura(lados=4, rad=0.4, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
        sides = 3 + q4;
        rad = 0.95 + 0.1*q1;
        ang = q5*0.4;
        """ + neon("border_") + """
        border_a = 0.9;
    """))
    p.figuras.append(Figura(lados=6, rad=0.3, a=0.0, a2=0.0, borde_a=0.7, borde_grueso=False,
                            por_cuadro="""
        sides = 4 + (q4 + 1) % 3;
        rad = 0.7 + 0.12*q3;
        ang = -q5*0.7;
        sel = (q4 + 2) % 4;
        """ + neon("border_", "sel") + """
        border_a = 0.5 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.012;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float2x2 m = float2x2(q9, -q10, q10, q9);
    float3 acc = float3(0.0, 0.0, 0.0);
    float w = 1.0;
    float3 c0 = tex2D(sampler_main, uv).xyz;
    acc += c0;
    d = mul(m, d)*q7; w *= 0.85;
    float2 u1 = 0.5 + d/float2(asp, 1.0);
    float3 c1 = tex2D(sampler_main, u1).xyz*saturate((0.5 - abs(u1.x - 0.5))*25.0)*saturate((0.5 - abs(u1.y - 0.5))*25.0);
    acc += c1.gbr*w;
    d = mul(m, d)*q7; w *= 0.85;
    float2 u2 = 0.5 + d/float2(asp, 1.0);
    float3 c2 = tex2D(sampler_main, u2).xyz*saturate((0.5 - abs(u2.x - 0.5))*25.0)*saturate((0.5 - abs(u2.y - 0.5))*25.0);
    acc += c2.brg*w;
    d = mul(m, d)*q7; w *= 0.85;
    float2 u3 = 0.5 + d/float2(asp, 1.0);
    float3 c3 = tex2D(sampler_main, u3).xyz*saturate((0.5 - abs(u3.x - 0.5))*25.0)*saturate((0.5 - abs(u3.y - 0.5))*25.0);
    acc += c3*w;
    d = mul(m, d)*q7; w *= 0.85;
    float2 u4 = 0.5 + d/float2(asp, 1.0);
    float3 c4 = tex2D(sampler_main, u4).xyz*saturate((0.5 - abs(u4.x - 0.5))*25.0)*saturate((0.5 - abs(u4.y - 0.5))*25.0);
    acc += c4.gbr*w;
    d = mul(m, d)*q7; w *= 0.85;
    float2 u5 = 0.5 + d/float2(asp, 1.0);
    float3 c5 = tex2D(sampler_main, u5).xyz*saturate((0.5 - abs(u5.x - 0.5))*25.0)*saturate((0.5 - abs(u5.y - 0.5))*25.0);
    acc += c5.brg*w;
    ret = saturate(acc*(0.8 + 0.6*q1) + GetBlur1(uv)*(0.4 + 0.6*min(q1, 1.0)));
}"""
    return p


# --------------------------------------------------------------------------- 8
def espirografo():
    """Dos hipotrocoides de razon no entera (k en 2.2..5.5) con brazo mayor que el radio
    (q8 > k-1), asi que cruzan el centro en vez de dejar un hueco; las dos curvas van
    descentradas y el feedback las tuerce hacia fuera. Eco de video en espejo horizontal."""
    p = Preset(PREFIJO + "Espirografo Doble")
    p.base.update(decay=0.93, zoom=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = ritmo() + """
        zoom = 1.0 + 0.05*q1;
        rot = 0.03*sin(time*0.3) + 0.04*q2;
        warp = 0.3 + 0.8*q3;
        q7 = 3.85 + 1.65*sin(time*0.05);
        q9 = 1.15 + 0.25*sin(time*0.08);
    """
    p.pixel = """
        rot = rot + 0.03*sin(rad*7 - time*1.3)*(0.5 + q2);
        zoom = zoom + 0.012*rad;
    """
    for i in range(2):
        ox, oy = ((0.05, -0.03), (-0.05, 0.035))[i]
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
            t = sample*6.28318*{7 + i*4} + q5*{0.3 + i*0.2};
            k = q7 + {i*0.6};
            d = (k - 1)*q9;
            s = (0.24 + 0.06*q1)*{1.0 - i*0.15}*k/(k - 1 + d);
            px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
            py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
            x = 0.5 + {ox} + px*(1 + 0.15*value1)*1.25 + 0.06*sin(t*0.37 + q5);
            y = 0.5 + {oy} + py*(1 + 0.15*value1) + 0.05*cos(t*0.29 - q5*0.7);
            sel = (q4 + {i*1 + 1}) % 4;
            {neon("", "sel")}
            a = 0.14 + 0.25*q1;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.008;
}"""
    return p


PRESETS = [respiracion, tunel_fase, caleido, curvas_nivel, vortice, moire, recursion, espirografo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(PREFIJO) and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for hacer in PRESETS:
        print(hacer().guardar(CARPETA))


if __name__ == "__main__":
    main()
