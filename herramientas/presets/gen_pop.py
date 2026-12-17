"""Genera los presets projectK del genero Pop (pop, pop latino, K-pop, disco, funk, synthpop).

Uso: python gen_pop.py      -> escribe presets_projectK/Pop/*.milk (borra antes los .milk viejos)

Estilo: ABSTRACTO / PSICODELICO (nada figurativo). El genero se expresa solo por la paleta
(rosa, turquesa, lila, amarillo pastel saturado), por un movimiento chispeante y juguetón y por
como responde al pulso bailable de 100-130 BPM: el bombo da saltos de escala/brillo con caida
rapida, los medios (bajo funky, coros) giran y doblan las formas, los agudos dan destellos.

Envolventes (per_frame):
    q1 = graves, q2 = agudos, q3 = medios, q4 = contador de golpes (0..63),
    q5..q12 = acumuladores propios de cada preset (fases que avanzan con dt),
    q30 = aspecty/aspectx, q31 = 1/aspectx, q32 = 1/aspecty.

Notas tecnicas:
  * Las olas se colocan con wx()/wy() (coordenadas de pantalla 0..1 -> coordenadas de ola).
  * El lenguaje de ecuaciones no tiene frac(): preparar() lo traduce a abs(E)-int(abs(E)).
  * Los acumuladores se envuelven con un periodo sin saltos visibles y avanzan con dt = 1/fps.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "presets_projectK", "Pop")
GENERO = "Pop"

# Paleta pop (rgb 0..1): rosa, turquesa, lila, amarillo.
ROSA, TURQ, LILA, AMAR = (1.0, 0.36, 0.72), (0.25, 0.95, 0.88), (0.70, 0.50, 1.0), (1.0, 0.88, 0.35)
PAL = [ROSA, TURQ, LILA, AMAR]


def hlsl(c):
    return f"float3({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f})"


PALETA_HLSL = f"""    float3 rosa = {hlsl(ROSA)};
    float3 turq = {hlsl(TURQ)};
    float3 lila = {hlsl(LILA)};
    float3 amar = {hlsl(AMAR)};
    float asp = texsize.x*texsize.w;"""


def pal_hlsl(h, var="pc"):
    """Declara float3 <var> = color ciclico de la paleta para h en 0..1 (rosa-turq-lila-amar-rosa)."""
    return f"""    float {var}h = frac({h});
    float3 {var} = lerp(rosa, turq, smoothstep(0.0, 0.25, {var}h));
    {var} = lerp({var}, lila, smoothstep(0.25, 0.5, {var}h));
    {var} = lerp({var}, amar, smoothstep(0.5, 0.75, {var}h));
    {var} = lerp({var}, rosa, smoothstep(0.75, 1.0, {var}h));"""


def pal_eel(h, pref="", sat=0.0, cols=None):
    """Color ciclico (lerp) entre cols (por defecto la paleta pop) para h (cualquier real) -> r, g, b."""
    cols = cols or PAL
    n = len(cols)

    def canal(i, idx):
        v = [c[i] for c in cols]
        e = f"{v[-1]}"
        for k in range(n - 2, -1, -1):
            e = f"if(equal({idx},{k}),{v[k]},{e})"
        return e
    return f"""
        ph = frac({h})*{n}; pi0 = int(ph); pf = ph - pi0; pi1 = (pi0 + 1) % {n};
        {pref}r = {canal(0, 'pi0')}*(1 - pf) + {canal(0, 'pi1')}*pf;
        {pref}g = {canal(1, 'pi0')}*(1 - pf) + {canal(1, 'pi1')}*pf;
        {pref}b = {canal(2, 'pi0')}*(1 - pf) + {canal(2, 'pi1')}*pf;
        pm = min({pref}r, min({pref}g, {pref}b))*{sat};
        {pref}r = {pref}r - pm; {pref}g = {pref}g - pm; {pref}b = {pref}b - pm;
    """


def wx(X):
    """x de pantalla (0..1) -> x de ola."""
    return f"(0.5 + (({X}) - 0.5)*q31)"


def wy(Y):
    """y de pantalla (0..1, desde abajo) -> y de ola."""
    return f"(0.5 + (({Y}) - 0.5)*q32)"


def envolver(v, periodo):
    return f"{v} = {v} - int({v}/{periodo})*{periodo};"


def acum(q, nombre, vel, periodo=62.832):
    """Fase que avanza vel por segundo, envuelta, copiada a q."""
    return f"{nombre} = {nombre} + ({vel})*dt; {envolver(nombre, periodo)} {q} = {nombre};"


def envolventes(caida_g=0.76, caida_a=0.70, caida_m=0.85):
    """Envolventes de golpe con caida rapida (pulso bailable)."""
    return f"""
        dt = min(1/max(fps, 10), 0.1);
        eg = max(eg*{caida_g}, min(max(bass - 1.0, 0)*1.6, 1.2));
        ea = max(ea*{caida_a}, min(max(treb - 1.0, 0)*1.8, 1.2));
        em = max(em*{caida_m}, min(max(mid - 1.0, 0)*1.5, 1.2));
        q1 = eg; q2 = ea; q3 = em;
        golpe = above(eg, 0.35)*below(eg_prev, 0.35); eg_prev = eg;
        cuenta = (cuenta + golpe) % 64; q4 = cuenta;
        tg = if(golpe, 0, min(tg + dt, 10));
        q30 = aspecty/aspectx; q31 = 1/aspectx; q32 = 1/aspecty;
    """


def _sin_frac(codigo):
    """El lenguaje de ecuaciones no tiene frac(): frac(E) -> (abs(E) - int(abs(E)))."""
    if not codigo:
        return codigo
    while "frac(" in codigo:
        i = codigo.index("frac(")
        j, nivel = i + 5, 1
        while nivel:
            nivel += {"(": 1, ")": -1}.get(codigo[j], 0)
            j += 1
        e = codigo[i + 5:j - 1]
        codigo = codigo[:i] + f"(abs({e}) - int(abs({e})))" + codigo[j:]
    return codigo


def preparar(p):
    """Traduce frac() en todas las ecuaciones (no en los shaders HLSL)."""
    p.init, p.frame, p.pixel = _sin_frac(p.init), _sin_frac(p.frame), _sin_frac(p.pixel)
    for o in p.olas:
        o.init, o.por_cuadro, o.por_punto = _sin_frac(o.init), _sin_frac(o.por_cuadro), _sin_frac(o.por_punto)
    for f in p.figuras:
        f.init, f.por_cuadro = _sin_frac(f.init), _sin_frac(f.por_cuadro)
    return p


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.base.update(wave_alpha=0.0, wave_mode=0, decay=0.95)
    return p


# ---------------------------------------------------------------------------
def simetria():
    """Rorschach: curvas finas tipo mariposa (r = e^cos t - k cos n t) dibujadas en espejo, que se
    retuercen con los medios y se abren con el bombo; el armonico n pasa por 4, 5 y 6 cada 8 golpes
    para que la silueta nunca se fije. Pareja exterior rosa/magenta, interior turquesa-lila."""
    p = nuevo("Simetria Fosforescente")
    p.base.update(decay=0.86, zoom=1.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.5 + 1.6*q3')}
        q6 = 0.7*sin(time*0.41) + 0.5*sin(time*0.23) + 1.4*q3;
        q7 = 1.6 + 0.9*min(q1, 1.1) + 0.45*sin(time*0.17);
        objetivo = 4 + (int(q4/8) + 1) % 3;
        kk = if(below(kk, 1), objetivo, kk*0.97 + objetivo*0.03); q8 = kk;
        q9 = 0.5 + 0.5*sin(time*0.21);
        zoom = 1.012 + 0.035*q1;
    """
    p.pixel = "zoom = zoom + 0.012*sin(ang)*rad + 0.01*cos(2*ang); dy = -0.002 - 0.004*q1*rad;"
    rosa = "r = 1; g = 0.18 + 0.4*q2; b = 0.80; a = 0.32 + 0.3*min(q1, 1);"
    frio = "r = 0.15 + 0.45*q9; g = 0.85 - 0.45*q9; b = 1; a = 0.30 + 0.4*min(q1, 1);"
    variantes = [  # (lado, escala, armonico, fase, color)
        (1, 0.105, "q8", 0.0, rosa), (-1, 0.105, "q8", 0.0, rosa),
        (1, 0.075, "(q8 - 1)", 1.3, frio), (-1, 0.075, "(q8 - 1)", 1.3, frio),
    ]
    for lado, esc, arm, fase, color in variantes:
        p.olas.append(Ola(samples=512, scaling=1.0, smoothing=0.7, por_punto=f"""
            t = sample*3.1416;
            rc = exp(cos(t)) - q7*cos({arm}*t + {fase} + 0.6*sin(q5)) + 0.5*value1;
            rr = rc*{esc};
            tw = q6*rr*3.5;
            px = sin(t)*rr; py = cos(t)*rr;
            xx = px*cos(tw) - py*sin(tw); yy = px*sin(tw) + py*cos(tw);
            x = {wx(f'0.5 + {lado}*xx/q30')};
            y = {wy('0.47 + yy*0.95')};
            {color}
        """))
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv)*0.55 + GetBlur2(uv)*0.4;
    float v = exp(-dot(d, d)*4.0);
    float3 fondo = lerp(float3(0.13, 0.02, 0.15), float3(0.03, 0.09, 0.15), 0.5 + 0.5*sin(time*0.3))*v*(0.7 + 0.5*q1);
    ret = c + g*float3(0.95, 0.55, 0.95) + fondo;
}}"""
    return p


def curvas_nivel():
    """Plasma de cuatro senos doblado en 6 gajos (caleidoscopio) y visto solo por sus curvas de
    nivel finas; las lineas se pintan en el feedback, que gira por radio y empuja hacia fuera:
    dejan estela y se retuercen. El bombo las engorda y acerca, los medios las tuercen."""
    p = nuevo("Fiebre Pastel")
    p.base.update(decay=0.9)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.45 + 1.2*q3')}
        {acum('q6', 'fb', '0.31 + 0.6*q2')}
        {acum('q7', 'fc', '0.05 + 0.15*q1', 1.0)}
        zoom = 1.008 + 0.025*q1;
    """
    p.pixel = "rot = 0.03*sin(rad*5 - q5)*(0.5 + q3); zoom = zoom - 0.012*rad;"
    p.warp = f"""shader_body
{{
{PALETA_HLSL}
    float2 p = (uv_orig - 0.5)*float2(asp, 1.0);
    float r = length(p);
    float a = atan2(p.y, p.x) + q5*0.1;
    float seg = 6.2832/6.0;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    p = float2(cos(a), sin(a))*r*(4.4 - 1.0*q1);
    float v = sin(p.x*1.1 + q5) + sin(p.y*1.4 - q5*0.8) + sin((p.x + p.y)*0.8 + q6);
    v += sin(length(p + float2(sin(q6), cos(q5*0.5)))*1.9 - q5*1.5);
    float l = pow(1.0 - abs(sin(v*3.1416*1.3)), 16.0 - 6.0*min(q1, 1.0));
    float l2 = pow(1.0 - abs(sin(v*3.1416*2.6 + 1.0)), 30.0);
{pal_hlsl('v*0.13 + q7')}
{pal_hlsl('v*0.13 + q7 + 0.5', 'pd')}
    float3 col = pc*l*(0.55 + 0.5*q1) + pd*l2*(0.2 + 0.6*q2);
    ret = tex2D(sampler_main, uv).xyz*0.89 + col*0.30 - 0.004;
}}"""
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*1.3 + GetBlur1(uv)*0.45 + lila*0.04;
}}"""
    return p


def tunel():
    """Tunel infinito en coordenadas log-polares: muchos anillos que corren hacia el centro y gajos
    torcidos en espiral; el bombo da un empujon de velocidad, los medios retuercen la espiral y
    hacen girar los gajos, el centro baila."""
    p = nuevo("Vertigo Azucarado")
    p.base.update(decay=0.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.6 + 3.5*q1', 50)}
        {acum('q6', 'fb', '0.35 + 0.5*q3')}
        q8 = 2.6 + 1.2*sin(time*0.27) + 2.2*q3*sin(time*1.3);
        {acum('q9', 'fd', '0.12 + 0.8*q3', 2.0)}
        {acum('q7', 'fc', '0.04', 1.0)}
    """
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float2 cc = float2(0.5 + 0.10*sin(q6), 0.5 + 0.07*cos(q6*1.5));
    float2 d = (uv - cc)*float2(asp, 1.0);
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float u = 0.22/r - 2.2*log(r) + q5;
    float w = a/6.2832*8.0 + log(r)*q8 + q9;
    float anillo = pow(1.0 - abs(sin(u*3.1416)), 7.0);
    float gajo = pow(1.0 - abs(sin(w*3.1416)), 8.0);
    float celda = 0.5 + 0.5*sin(u*3.1416)*sin(w*3.1416);
    float niebla = saturate(r*2.2);
{pal_hlsl('u*0.12 + q7')}
{pal_hlsl('u*0.12 + q7 + 0.4', 'pd')}
    float3 col = pc*anillo*(0.75 + 0.5*q1) + pd*gajo*(0.6 + 0.6*q3) + lila*celda*0.07;
    ret = col*niebla;
}}"""
    return p


def caleido():
    """Una ola de osciloscopio en colores ciclicos (rosa-turquesa-lila) se arremolina por feedback
    dentro de un caleidoscopio de 8 gajos aplicado en el warp (recursivo) y otra vez en el comp:
    mandala que gira con los medios y se expande y brilla con el bombo."""
    p = nuevo("Caleido Chispeante")
    p.base.update(decay=1.0, zoom=1.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.25 + 1.4*q3')}
        {acum('q7', 'fc', '0.08', 1.0)}
        zoom = 1.015 + 0.05*q1;
    """
    p.pixel = "rot = 0.03*sin(rad*9 - time*1.7)*(1 + 2*q3); zoom = zoom - 0.03*rad;"
    p.olas.append(Ola(samples=256, smoothing=0.5, por_punto=f"""
        dd = 0.03 + sample*0.47;
        an = 0.30*sin(sample*9 + q5*2) + (0.10 + 0.25*min(q1, 1.2))*value1;
        x = {wx('0.5 + cos(an)*dd/q30')};
        y = {wy('0.5 + sin(an)*dd')};
        {pal_eel('sample*1.5 + q7', sat=0.0, cols=[ROSA, TURQ, LILA])}
        a = 0.45;
    """))
    p.warp = """shader_body
{
    float asp = texsize.x*texsize.w;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d)*0.975;
    float a = atan2(d.y, d.x) + 0.02 + 0.06*q3;
    float seg = 6.2832/8.0;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 u2 = 0.5 + float2(cos(a), sin(a))*r/float2(asp, 1.0);
    ret = tex2D(sampler_main, u2).xyz*0.93 - 0.006;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x*texsize.w;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q5*0.1;
    float seg = 6.2832/8.0;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 u2 = 0.5 + float2(cos(a), sin(a))*r/float2(asp, 1.0);
    float3 c = tex2D(sampler_main, u2).xyz;
    float halo = 0.5 + 0.5*sin(r*30.0 - time*2.0);
    float3 tinte = lerp(float3(1.0, 0.30, 0.72), float3(0.20, 0.95, 0.88), 0.5 + 0.5*sin(r*9.0 - time*1.3));
    tinte = lerp(tinte, float3(0.70, 0.45, 1.0), 0.5 + 0.5*sin(r*5.0 + time*0.7));
    ret = (c*0.85 + GetBlur1(u2)*0.25)*(0.8 + 0.5*q1)*(0.3 + 1.0*tinte) + float3(0.025, 0.012, 0.035)*halo;
}"""
    return p


def espirografo():
    """Rosas polares y un hipotrocoide de linea fina; el numero de petalos cambia en sincopa (cuando
    pegan los medios o agudos entre bombos), el feedback hace zoom y gira multiplicando la figura.
    El centro se apaga para que no se queme."""
    p = nuevo("Espirografo Coqueto")
    p.base.update(decay=0.84, zoom=1.03, rot=0.03)
    p.frame = envolventes() + f"""
        sinc = above(em, 0.3)*below(em_p, 0.3) + above(ea, 0.3)*below(ea_p, 0.3)*below(eg, 0.3);
        em_p = em; ea_p = ea;
        np = (np + min(sinc, 1)) % 6;
        objetivo = 2 + np % 4 + 0.5*int(np/4);
        kk = if(below(kk, 1), objetivo, kk*0.85 + objetivo*0.15); q9 = kk;
        {acum('q5', 'fa', '0.4 + 1.5*q3')}
        {acum('q7', 'fc', '0.07', 1.0)}
        zoom = 1.025 + 0.05*q1;
        rot = 0.02 + 0.06*q3;
    """
    p.pixel = "zoom = zoom + 0.02*sin(rad*6 - time);"
    p.olas.append(Ola(samples=512, smoothing=0.5, grueso=False, por_punto=f"""
        t = sample*6.2832*2;
        rr = (0.30 + 0.07*min(q1, 1.2))*cos(q9*t + q5*0.3) + 0.03*value1;
        x = {wx('0.5 + cos(t + q5*0.2)*rr/q30')};
        y = {wy('0.5 + sin(t + q5*0.2)*rr')};
        {pal_eel('sample*1.5 + q7', sat=0.7)}
        a = (0.42 + 0.4*min(q1, 1))*min(abs(rr)*6, 1);
    """))
    p.olas.append(Ola(samples=512, smoothing=0.5, grueso=False, por_punto=f"""
        t = sample*6.2832*3;
        R = 0.22; rp = 0.22/(2.6 + 0.4*sin(q5*0.1)); dd = 0.09 + 0.05*q2;
        xx = (R - rp)*cos(t) + dd*cos((R - rp)/rp*t);
        yy = (R - rp)*sin(t) - dd*sin((R - rp)/rp*t);
        x = {wx('0.5 + xx/q30')};
        y = {wy('0.5 + yy')};
        {pal_eel('sample*3 + q7 + 0.5', sat=0.7)}
        a = (0.35 + 0.35*q2)*min(sqrt(xx*xx + yy*yy)*7, 1);
    """))
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*1.1 + GetBlur1(uv)*0.35;
}"""
    return p


def estallido():
    """Cada golpe de bombo dispara una explosion de chispas de colores desde el centro; el comp la
    dobla en 6 gajos espejo (mandala de rayos), el feedback la estira hacia fuera y separa los
    canales en flecos de color."""
    p = nuevo("Estallido en Cuatro Tiempos")
    p.base.update(decay=0.90, zoom=1.0)
    p.frame = envolventes() + f"""
        q10 = tg;
        semilla = if(golpe, semilla + 1.618, semilla); semilla = semilla - int(semilla/100)*100; q9 = semilla;
        {acum('q5', 'fa', '0.5 + 1.2*q3')}
        {acum('q7', 'fc', '0.1', 1.0)}
        zoom = 1.04 + 0.045*q1;
    """
    p.pixel = "zoom = zoom + 0.02*rad; rot = 0.02*sin(time*0.5)*rad;"
    p.figuras.append(Figura(lados=12, instancias=48, rad=0.02, a=1.0, a2=0.0, por_cuadro=f"""
        h1 = frac(sin(instance*12.9898 + q9)*43758.5453);
        h2 = frac(sin(instance*78.233 + q9*1.3)*24634.6345);
        an = h1*6.2832;
        dist = (0.06 + 0.6*h2)*(1 - exp(-q10*3.0));
        x = 0.5 + cos(an)*dist/q30;
        y = 0.5 + sin(an)*dist;
        rad = 0.012 + 0.02*h2 + 0.01*q2;
        {pal_eel('instance*0.25 + q7', sat=0.6)}
        r2 = r; g2 = g; b2 = b;
        a = min(exp(-q10*1.0)*1.6, 1);
    """))
    p.figuras.append(Figura(lados=16, instancias=10, rad=0.014, a=0.9, a2=0.0, por_cuadro=f"""
        an = instance/10*6.2832 + q5;
        dist = 0.16 + 0.06*sin(q5*2 + instance);
        x = 0.5 + cos(an)*dist/q30;
        y = 0.5 + sin(an)*dist;
        rad = 0.012 + 0.012*q3;
        {pal_eel('instance*0.1 + q7 + 0.5')}
        r2 = r; g2 = g; b2 = b;
    """))
    p.comp = """shader_body
{
    float asp = texsize.x*texsize.w;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d);
    float a = atan2(d.y, d.x) + q5*0.1;
    float seg = 6.2832/6.0;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 dir = float2(cos(a), sin(a))/float2(asp, 1.0);
    float k = 0.015 + 0.035*q1;
    float2 ur = 0.5 + dir*r*(1.0 - k);
    float2 ug = 0.5 + dir*r;
    float2 ub = 0.5 + dir*r*(1.0 + k);
    float rr = tex2D(sampler_main, ur).x + GetBlur1(ur).x*0.8;
    float gg = tex2D(sampler_main, ug).y + GetBlur1(ug).y*0.8;
    float bb = tex2D(sampler_main, ub).z + GetBlur1(ub).z*0.8;
    ret = float3(rr, gg, bb)*1.5;
}"""
    return p


def interferencia():
    """Dos sistemas de anillos concentricos que se cruzan y producen moire: los centros
    bailan con los medios, el bombo aprieta los anillos y aviva el brillo."""
    p = nuevo("Interferencia Lila")
    p.base.update(decay=0.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.35 + 1.3*q3')}
        {acum('q6', 'fb', '0.22 + 0.4*q2')}
        {acum('q7', 'fc', '0.9 + 2.5*q1')}
    """
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float2 c1 = float2(0.30*sin(q5), 0.16*cos(q5*1.3));
    float2 c2 = float2(-0.28*sin(q6*1.1 + 1.0), 0.18*sin(q6*0.9));
    float f = 38.0 + 8.0*q1;
    float m1 = sin(length(p - c1)*f - q7*3.0);
    float m2 = sin(length(p - c2)*f + q7*2.0);
    float mo = m1*m2;
    float claro = smoothstep(0.35, 0.95, mo);
    float oscuro = smoothstep(0.35, 0.95, -mo);
    float3 ca = lerp(lila, amar, 0.5 + 0.5*sin(length(p)*5.0 - q6*2.0));
    float3 col = ca*claro*(0.55 + 0.6*q1) + rosa*oscuro*(0.18 + 0.4*q2) + lila*0.03;
    ret = col;
}}"""
    return p


def torbellino():
    """Manchas pastel que orbitan a distancias cambiantes y se derriten en un torbellino liquido
    (rot por radio + corrientes dx/dy) con feedback largo y bordes realzados suaves: marmoleado
    que llena la pantalla, gira con los medios y se infla con el bombo."""
    p = nuevo("Torbellino Dulce")
    p.base.update(decay=0.99, zoom=1.0, warp=0.25)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '1.2 + 2.0*q3')}
        {acum('q6', 'fb', '0.4 + 0.8*q3')}
        {acum('q7', 'fc', '0.05', 1.0)}
        zoom = 0.997 + 0.02*q1;
    """
    p.pixel = """
        rot = 0.12*sin(rad*11 - q5)*(0.6 + q3) + 0.015;
        zoom = zoom + 0.01*cos(ang*3 + q6)*rad;
        dx = 0.004*sin(y*8 + q6) + 0.002*sin(y*17 - q5);
        dy = 0.004*cos(x*7 - q6) + 0.002*cos(x*15 + q5);
    """
    p.figuras.append(Figura(lados=24, instancias=8, rad=0.05, a=0.8, a2=0.0, aditiva=False, por_cuadro=f"""
        an = instance/8*6.2832 + q6;
        dist = 0.1 + 0.34*(0.5 + 0.5*sin(q6*1.7 + instance*2));
        x = 0.5 + cos(an)*dist/q30;
        y = 0.5 + sin(an)*dist;
        rad = 0.11 + 0.06*min(q1, 1.2);
        {pal_eel('instance/8 + q7', sat=0.6)}
        r2 = r; g2 = g; b2 = b;
        a = 0.7 + 0.3*min(q1, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.992 - 0.001;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv);
    float borde = saturate(length(c - b)*3.0);
    ret = c*(1.1 + borde*0.8) + GetBlur2(uv)*0.4 + GetBlur3(uv)*0.5 + float3(0.04, 0.025, 0.06);
}"""
    return p


PRESETS = [simetria, curvas_nivel, tunel, caleido, espirografo, estallido, interferencia, torbellino]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in PRESETS:
        print(preparar(fn()).guardar(CARPETA))


if __name__ == "__main__":
    main()
