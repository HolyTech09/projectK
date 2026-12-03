"""Genera los presets projectK del genero Jazz (jazz, blues, soul, bossa, swing).

Uso: python gen_jazz.py      -> escribe presets_projectK/Jazz/*.milk (borra antes los .milk viejos)

Estilo: ABSTRACTO / PSICODELICO (nada figurativo). El genero se expresa por la paleta (azul
profundo, ambar, cobre, crema, verde botella), por un movimiento fluido, organico e impredecible
(nada de cortes secos) y por como responde: envolventes con caida lenta, un reloj con swing
(largo-corto) que mueve las fases, el contrabajo (graves) empuja y respira, el ride (agudos)
da un brillo fino, los medios (vientos, piano) tuercen y desvian.

Envolventes (per_frame):
    q1 = graves, q2 = agudos, q3 = medios, q4 = contador de golpes (0..63),
    q11 = reloj con swing, q5..q10 = fases propias de cada preset,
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

CARPETA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "presets_projectK", "Jazz")
GENERO = "Jazz"

AZUL, AMBAR, COBRE = (0.06, 0.16, 0.48), (1.0, 0.64, 0.18), (0.86, 0.42, 0.22)
CREMA, VERDE = (1.0, 0.92, 0.74), (0.10, 0.42, 0.28)
PAL = [AZUL, COBRE, AMBAR, CREMA, VERDE]


def hlsl(c):
    return f"float3({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f})"


PALETA_HLSL = f"""    float3 azul = {hlsl(AZUL)};
    float3 ambar = {hlsl(AMBAR)};
    float3 cobre = {hlsl(COBRE)};
    float3 crema = {hlsl(CREMA)};
    float3 verde = {hlsl(VERDE)};
    float asp = texsize.x*texsize.w;"""


def mapa_hlsl(l, var="mc", frio="azul"):
    """Mapa de luminancia l (0..1+) -> negro, <frio>, cobre, ambar, crema (como un viraje)."""
    return f"""    float {var}l = saturate({l});
    float3 {var} = lerp(float3(0.0, 0.0, 0.0), {frio}, smoothstep(0.0, 0.22, {var}l));
    {var} = lerp({var}, cobre, smoothstep(0.22, 0.5, {var}l));
    {var} = lerp({var}, ambar, smoothstep(0.5, 0.75, {var}l));
    {var} = lerp({var}, crema, smoothstep(0.75, 1.0, {var}l));"""


def pal_eel(h, pref="", colores=None):
    """Color ciclico (lerp) entre los colores dados para h (cualquier real) -> r, g, b."""
    cols = colores or [COBRE, AMBAR, CREMA, AMBAR]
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
    """


def wx(X):
    return f"(0.5 + (({X}) - 0.5)*q31)"


def wy(Y):
    return f"(0.5 + (({Y}) - 0.5)*q32)"


def envolver(v, periodo):
    return f"{v} = {v} - int({v}/{periodo})*{periodo};"


def acum(q, nombre, vel, periodo=62.832):
    return f"{nombre} = {nombre} + ({vel})*dt; {envolver(nombre, periodo)} {q} = {nombre};"


def envolventes(caida_g=0.86, caida_a=0.82, caida_m=0.91):
    """Envolventes suaves (caida lenta) + reloj con swing (largo-corto) en q11.
    sw se envuelve en 200*pi: todas las fases q11*k con k*100 entero (0.9, 0.63, 0.37...) y el
    vaiven sin(sw*6) quedan continuos al envolver."""
    return f"""
        dt = min(1/max(fps, 10), 0.1);
        eg = max(eg*{caida_g}, min(max(bass - 1.0, 0)*1.5, 1.1));
        ea = max(ea*{caida_a}, min(max(treb - 1.0, 0)*1.6, 1.1));
        em = max(em*{caida_m}, min(max(mid - 1.0, 0)*1.4, 1.1));
        q1 = eg; q2 = ea; q3 = em;
        golpe = above(eg, 0.25)*below(eg_prev, 0.25); eg_prev = eg;
        cuenta = (cuenta + golpe) % 64; q4 = cuenta;
        tg = if(golpe, 0, min(tg + dt, 10));
        sw = sw + dt*(0.55 + 0.5*q3 + 0.3*q1); {envolver('sw', 628.31853)}
        q11 = sw + 0.13*sin(sw*6);
        q30 = aspecty/aspectx; q31 = 1/aspectx; q32 = 1/aspecty;
    """


def _sin_frac(codigo):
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
    p.init, p.frame, p.pixel = _sin_frac(p.init), _sin_frac(p.frame), _sin_frac(p.pixel)
    for o in p.olas:
        o.init, o.por_cuadro, o.por_punto = _sin_frac(o.init), _sin_frac(o.por_cuadro), _sin_frac(o.por_punto)
    for f in p.figuras:
        f.init, f.por_cuadro = _sin_frac(f.init), _sin_frac(f.por_cuadro)
    return p


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.base.update(wave_alpha=0.0, wave_mode=0, decay=0.97)
    return p


# ---------------------------------------------------------------------------
def tinta():
    """Fluido: el warp desplaza el feedback con el gradiente de una textura de ruido que deriva;
    tres gotas que pasean y una ola horizontal inyectan luz que se disuelve en volutas por todo el
    cuadro. Viraje azul-cobre-ambar-crema."""
    p = nuevo("Tinta que Improvisa")
    p.base.update(decay=1.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.03 + 0.05*q3', 1.0)}
        {acum('q6', 'fb', '0.021 + 0.03*q1', 1.0)}
    """
    p.figuras.append(Figura(lados=20, instancias=3, rad=0.03, a=0.4, a2=0.0, por_cuadro="""
        an = instance*2.0944 + q11*0.3;
        dist = 0.24 + 0.12*sin(q11*0.5 + instance*1.7);
        x = 0.5 + cos(an)*dist/q30*1.4;
        y = 0.5 + sin(an)*dist;
        rad = 0.035 + 0.035*min(q1, 1);
        r = 1; g = 1; b = 1; r2 = 1; g2 = 1; b2 = 1;
        a = 0.42 + 0.3*min(q1, 1);
    """))
    p.olas.append(Ola(samples=200, smoothing=0.7, grueso=False, por_punto=f"""
        x = {wx('0.04 + sample*0.92')};
        y = {wy('0.5 + 0.28*sin(sample*5 + q11*2) + 0.12*value1')};
        r = 1; g = 1; b = 1; a = 0.1 + 0.25*q2;
    """))
    p.warp = """shader_body
{
    float2 n = float2(q5, q6);
    float2 p1 = uv*0.12 + n;
    float2 p2 = uv*0.3 - n*2.0;
    float e = 0.004;
    float ax = tex2D(sampler_noise_lq, p1 + float2(e, 0.0)).x - tex2D(sampler_noise_lq, p1 - float2(e, 0.0)).x;
    float ay = tex2D(sampler_noise_lq, p1 + float2(0.0, e)).x - tex2D(sampler_noise_lq, p1 - float2(0.0, e)).x;
    float bx = tex2D(sampler_noise_lq, p2 + float2(e, 0.0)).y - tex2D(sampler_noise_lq, p2 - float2(e, 0.0)).y;
    float by = tex2D(sampler_noise_lq, p2 + float2(0.0, e)).y - tex2D(sampler_noise_lq, p2 - float2(0.0, e)).y;
    float2 d = (float2(ay, -ax)*0.012 + float2(by, -bx)*0.005)*(1.0 + 1.5*q3);
    d += (uv - 0.5)*(-0.004 - 0.01*q1);
    float3 c = tex2D(sampler_main, uv + d).xyz;
    c = lerp(c, GetBlur1(uv + d), 0.25);
    ret = c*0.985 - 0.002;
}"""
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float l = dot(tex2D(sampler_main, uv).xyz, float3(0.33, 0.34, 0.33));
    float lb = dot(GetBlur2(uv), float3(0.33, 0.34, 0.33));
{mapa_hlsl('l*1.0 + lb*0.45')}
    ret = mc*(0.9 + 0.3*q1) + azul*0.14 + verde*lb*0.25;
}}"""
    return p


def filamento():
    """Filamento de lissajous asimetrico (3:2 que deriva) movido por un reloj con swing; el
    feedback gira despacio y se desliza de lado al compas del swing, asi la madeja de hilos cobre
    y crema se desenreda en vez de apilarse. El centro se apaga para no quemar."""
    p = nuevo("Filamento en Swing")
    p.base.update(decay=0.955, zoom=0.997, rot=0.006)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.12 + 0.3*q3')}
        q6 = 0.004 + 0.012*sin(q11*0.37) + 0.02*q3;
        q7 = 0.004*sin(q11*0.37 + 1); q8 = 0.003*cos(q11*0.5);
        rot = q6;
        zoom = 0.996 + 0.012*q1;
    """
    p.pixel = "zoom = zoom + 0.004*sin(rad*5 - time*0.7); dx = q7; dy = q8;"
    p.olas.append(Ola(samples=400, smoothing=0.6, grueso=False, por_punto=f"""
        t = sample*6.2832;
        xx = sin((3 + 0.5*sin(q11*0.13))*t + q11*1.1)*(0.30 + 0.05*q1) + 0.04*value1;
        yy = sin(2*t + q5*0.5)*(0.34 + 0.06*q1) + 0.04*value2;
        x = {wx('0.5 + xx/q30*1.2')};
        y = {wy('0.5 + yy')};
        {pal_eel('sample + q11*0.095493')}
        a = (0.35 + 0.4*min(q1, 1))*min(sqrt(xx*xx + yy*yy)*4, 1);
    """))
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    float3 fondo = lerp(azul*0.20, verde*0.12, saturate(length(d)*1.5));
    ret = c + fondo*(0.8 + 0.4*q1);
}}"""
    return p


def vortice():
    """Vortice por feedback: rotacion por pixel que crece hacia el centro y succion; tres brazos de
    espectro en puntos (el radio crece con la frecuencia) alimentan el remolino, que los enrosca
    en espirales cobre y ambar sobre azul."""
    p = nuevo("Vortice de Cobre")
    p.base.update(decay=0.965, zoom=0.98)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.4 + 0.8*q3')}
        q6 = 0.06 + 0.03*sin(q11*0.5) + 0.08*q3;
        zoom = 0.975 - 0.02*q1;
    """
    p.pixel = "rot = q6*0.2/(rad + 0.1); zoom = zoom + 0.005*sin(ang*3 + q5);"
    p.olas.append(Ola(samples=192, espectro=True, puntos=True, smoothing=0.3, por_punto=f"""
        brazo = int(sample*3); s = sample*3 - brazo;
        t = brazo*2.0944 + s*4.0 + q5;
        rr = 0.05 + 0.5*s + 0.06*value1;
        x = {wx('0.5 + cos(t)*rr/q30*1.3')};
        y = {wy('0.5 + sin(t)*rr')};
        {pal_eel('s*2 + q11*0.0477465')}
        a = 0.7 + 0.3*min(q1, 1);
    """))
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv)*0.7 + GetBlur3(uv)*0.25;
    float r = length(d);
    ret = c*(0.9 + 0.4*q1) + g + azul*0.14*saturate(1.0 - r*1.2) + float3(0.0, 0.01, 0.03);
}}"""
    return p


def venas():
    """Venas: el feedback se realza contra su propio desenfoque ancho y crece en filamentos
    ramificados (reaccion-difusion); solo las crestas se iluminan en ambar y cobre sobre azul casi
    negro. Gotas de luz lo alimentan con el contrabajo y todo respira lento."""
    p = nuevo("Venas de Ambar")
    p.base.update(decay=1.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.12 + 0.3*q3')}
        semilla = if(golpe, semilla + 1.618, semilla); semilla = semilla - int(semilla/100)*100; q9 = semilla;
        q10 = tg;
        q7 = 0.85 + 0.15*sin(q11*0.37) + 0.3*q1;
    """
    p.figuras.append(Figura(lados=16, instancias=5, rad=0.02, a=1.0, a2=0.0, por_cuadro="""
        h1 = frac(sin(instance*12.9898 + q9)*43758.5453);
        h2 = frac(sin(instance*78.233 + q9*1.7)*24634.6345);
        x = 0.15 + 0.7*h1; y = 0.15 + 0.7*h2;
        rad = (0.015 + 0.02*h2)*(0.4 + exp(-q10*2.5));
        r = 1; g = 1; b = 1; r2 = 1; g2 = 1; b2 = 1;
        a = 0.2 + 0.6*exp(-q10*2.5);
    """))
    p.olas.append(Ola(samples=200, smoothing=0.7, grueso=False, por_punto=f"""
        t = sample*6.2832;
        rr = 0.33 + 0.05*value1;
        x = {wx('0.5 + cos(t + q5)*rr/q30*1.3')};
        y = {wy('0.5 + sin(t*2 + q5)*rr*0.8')};
        r = 1; g = 1; b = 1; a = 0.15 + 0.3*q2;
    """))
    p.pixel = "rot = 0.005*sin(rad*4 - q5) + 0.002; zoom = 1.001 + 0.006*q1 + 0.003*sin(ang*2 + q5*0.5);"
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c = c + (c - b)*(0.14 + 0.06*q3);
    c += (tex2D(sampler_noise_lq, uv*1.2 + float2(q5*0.05, q5*0.03)).xyz - 0.5)*0.012;
    ret = saturate(c*0.99 - 0.003);
}"""
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float l = tex2D(sampler_main, uv).x;
    float lb = GetBlur2(uv).x;
    float cr = pow(saturate(1.0 - abs(l*2.0 - 1.0)), 2.0);
    float crb = pow(saturate(1.0 - abs(lb*2.0 - 1.0)), 3.0);
{mapa_hlsl('cr*q7*0.8 + crb*0.3', frio='azul')}
    ret = mc*(0.85 + 0.3*q1) + azul*(0.05 + lb*0.10);
}}"""
    return p


def corriente():
    """Campo de flujo: dx/dy por pixel con senos cruzados que cambian lento; un espectro de
    puntos crema y una ola ambar-verde se arrastran en corrientes y remolinos sobre verde botella."""
    p = nuevo("Corriente Verde Botella")
    p.base.update(decay=0.962)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.2 + 0.5*q3')}
        {acum('q6', 'fb', '0.13 + 0.3*q1')}
        q7 = 0.004 + 0.008*q1;
    """
    p.pixel = """
        dx = q7*sin(y*9 + q5) + 0.003*sin(y*23 - q6*2);
        dy = q7*cos(x*7 - q6) + 0.003*cos(x*19 + q5*1.5);
    """
    p.olas.append(Ola(samples=160, espectro=True, puntos=True, smoothing=0.3, por_punto=f"""
        x = {wx('0.05 + sample*0.9')};
        y = {wy('0.5 + 0.3*sin(sample*7 + q5) + 0.2*value1')};
        r = 1; g = 0.84; b = 0.55; a = 0.25 + 0.4*min(q1 + q2, 1);
    """))
    p.olas.append(Ola(samples=200, smoothing=0.6, por_punto=f"""
        x = {wx('0.5 + 0.35*sin(sample*4 + q6)')};
        y = {wy('0.08 + sample*0.84')};
        x = x + 0.06*value1;
        r = 0.08; g = 0.36; b = 0.22; a = 0.07 + 0.12*min(q1, 1);
    """))
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv)*0.6 + GetBlur2(uv)*0.4;
    float onda = 0.5 + 0.5*sin(uv.y*12.0 + uv.x*5.0 - time*0.4);
    ret = c*(0.85 + 0.35*q1) + g*float3(0.5, 0.45, 0.32) + lerp(verde*0.08, azul*0.12, onda);
}}"""
    return p


def reflejo():
    """Espejo tipo rorschach hecho en el comp: dos osciloscopios en espiral (ambar y azul), puestos
    a un lado, se reflejan sobre el eje vertical, el horizontal o ambos (cambia cada 16 golpes);
    el reflejo respira con el contrabajo."""
    p = nuevo("Reflejo Modal")
    p.base.update(decay=0.94, zoom=1.0)
    p.frame = envolventes() + f"""
        {acum('q5', 'fa', '0.3 + 0.8*q3')}
        modo = int(q4/16) % 3;
        q12 = bnot(equal(modo, 1)); q13 = above(modo, 0.5);
        q14 = 1.0 + 0.04*sin(q11*0.3) + 0.06*q1;
        zoom = 1.006 + 0.02*q1;
        rot = 0.004*sin(q11*0.2);
    """
    p.pixel = "zoom = zoom + 0.01*sin(rad*7 - q5);"
    for col, fase in [("r = 1; g = 0.62; b = 0.2;", 0.0), ("r = 0.3; g = 0.5; b = 1;", 2.1)]:
        p.olas.append(Ola(samples=300, smoothing=0.7, por_punto=f"""
            t = sample*6.2832;
            x = {wx(f'0.40 + (0.16*sin(t*2 + q5 + {fase}) + 0.05*value1)/q30*1.4')};
            y = {wy(f'0.52 + 0.30*sin(t*3 + {fase*1.7:.3f} + q11*0.3) + 0.05*value2')};
            {col} a = 0.14 + 0.26*min(q1, 1);
        """))
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float3 c = tex2D(sampler_main, uv).xyz;
    float2 um = float2(lerp(uv.x, 1.0 - uv.x, q12), lerp(uv.y, 1.0 - uv.y, q13));
    um = 0.5 + (um - 0.5)/q14;
    float3 cm = tex2D(sampler_main, um).xyz;
    float3 g = GetBlur1(uv)*0.3 + GetBlur1(um)*0.2 + GetBlur3(uv)*0.06;
    ret = c*0.7 + cm*0.55 + g*float3(0.6, 0.45, 0.34) + azul*0.12;
}}"""
    return p


def caminata():
    """Una linea abierta y ondulada (no una figura cerrada) camina: con cada nota del contrabajo
    da un paso en direccion al azar y gira hacia ella; el feedback la succiona hacia el centro y la
    enrosca, dejando un rastro de hilos cobre y crema sobre azul."""
    p = nuevo("Caminata Cromatica")
    p.base.update(decay=0.975, zoom=0.993)
    p.frame = envolventes() + f"""
        h = frac(sin(cuenta*12.9898 + 3.3)*43758.5453);
        dir = if(golpe, h*6.2832, dir);
        px0 = px0 + golpe*cos(dir)*0.14; py0 = py0 + golpe*sin(dir)*0.10;
        px0 = px0*0.995; py0 = py0*0.995;
        px0 = min(max(px0, -0.2), 0.2); py0 = min(max(py0, -0.15), 0.15);
        cxs = cxs*0.8 + px0*0.2; cys = cys*0.8 + py0*0.2;
        q7 = 0.5 + cxs; q8 = 0.5 + cys;
        ux = ux*0.9 + cos(dir)*0.1; uy = uy*0.9 + sin(dir)*0.1;
        ln = sqrt(ux*ux + uy*uy) + 0.001; q12 = ux/ln; q13 = uy/ln;
        {acum('q5', 'fa', '0.3 + 0.9*q3')}
        zoom = 0.993 + 0.04*q1;
    """
    p.pixel = "rot = 0.02*sin(rad*5 - time*0.6) + 0.008; zoom = zoom - 0.006*rad;"
    p.olas.append(Ola(samples=300, smoothing=0.5, por_punto=f"""
        s = sample - 0.5;
        al = s*0.8;
        pe = (0.05 + 0.05*min(q1, 1))*sin(sample*14 + q5*2) + 0.06*value1*min(q1 + 0.3, 1);
        xx = q12*al - q13*pe; yy = q13*al + q12*pe;
        x = {wx('q7 + xx/q30')};
        y = {wy('q8 + yy')};
        {pal_eel('sample*2 + q5*0.0477465', colores=[COBRE, CREMA, AMBAR, CREMA])}
        a = (0.28 + 0.55*min(q1, 1))*sin(sample*3.1416);
    """))
    p.olas.append(Ola(samples=200, smoothing=0.5, grueso=False, por_punto=f"""
        s = sample - 0.5;
        al = s*0.45;
        pe = 0.04*sin(sample*21 - q5*3) + 0.04*value2;
        xx = -q13*al + q12*pe; yy = q12*al + q13*pe;
        x = {wx('q7 + xx/q30')};
        y = {wy('q8 + yy')};
        r = 1; g = 0.9; b = 0.72; a = (0.12 + 0.45*min(q2, 1))*sin(sample*3.1416);
    """))
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv)*0.5 + GetBlur2(uv)*0.1;
    float v = 0.5 + 0.5*sin(length(d)*9.0 - q5);
    ret = c + g*float3(1.0, 0.7, 0.45) + azul*(0.12 + 0.05*v);
}}"""
    return p


def julia():
    """Fractal de Julia por feedback: el warp aplica z^2 + c a la imagen previa y el
    parametro c pasea (y lo desvian los medios); un anillo de osciloscopio la alimenta."""
    p = nuevo("Julia de Medianoche")
    p.base.update(decay=1.0)
    p.frame = envolventes() + f"""
        {acum('q7', 'fa', '0.07 + 0.08*q3')}
        q5 = -0.74 + 0.18*sin(q7) + 0.04*q3;
        q6 = 0.16 + 0.12*cos(q7*1.3) + 0.04*q1;
    """
    p.olas.append(Ola(samples=200, smoothing=0.6, por_punto=f"""
        t = sample*6.2832;
        rr = 0.12 + 0.05*value1 + 0.05*min(q1, 1);
        x = {wx('0.5 + cos(t)*rr/q30*1.6')};
        y = {wy('0.5 + sin(t)*rr')};
        {pal_eel('sample*2 + q7*0.095493', colores=[AMBAR, CREMA, COBRE])}
        a = 0.35 + 0.5*min(q1, 1);
    """))
    p.olas.append(Ola(samples=120, smoothing=0.6, grueso=False, por_punto=f"""
        x = {wx('0.2 + sample*0.6')};
        y = {wy('0.5 + 0.08*value1')};
        r = 0.35; g = 0.55; b = 1; a = 0.2 + 0.5*q2;
    """))
    p.warp = """shader_body
{
    float asp = texsize.x*texsize.w;
    float2 esc = float2(asp, 1.0)*2.4;
    float2 z = (uv - 0.5)*esc;
    z = float2(z.x*z.x - z.y*z.y, 2.0*z.x*z.y) + float2(q5, q6);
    float2 u2 = z/esc + 0.5;
    float dentro = step(abs(u2.x - 0.5), 0.5)*step(abs(u2.y - 0.5), 0.5);
    float3 c = tex2D(sampler_main, u2).xyz*dentro;
    ret = c*0.9 + tex2D(sampler_main, uv).xyz*0.06;
}"""
    p.comp = f"""shader_body
{{
{PALETA_HLSL}
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.4, 0.4, 0.2));
    float lb = dot(GetBlur1(uv), float3(0.4, 0.4, 0.2));
{mapa_hlsl('l*0.9 + lb*0.4')}
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    ret = mc*(0.9 + 0.4*q1) + azul*(0.30 + 0.25*saturate(1.0 - length(d)) + 0.4*lb) + float3(0.0, 0.01, 0.03);
}}"""
    return p


PRESETS = [tinta, filamento, vortice, venas, corriente, reflejo, caminata, julia]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fn in PRESETS:
        print(preparar(fn()).guardar(CARPETA))


if __name__ == "__main__":
    main()
