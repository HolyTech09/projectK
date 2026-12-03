"""Genera los presets projectK del genero Clasica (orquestal, piano, bandas sonoras).

Version ABSTRACTA / psicodelica: nada figurativo. Curvas de luz, feedback, simetrias,
flujos liquidos, interferencias y recursion. El genero se expresa por la paleta (marfil,
oro viejo, cobalto, burdeos, salvia) y por el caracter del movimiento: elegante, fluido,
con crescendos lentos (q6) y golpes suaves (caida larga). Sin cortes bruscos.

Capas de sincronia (ver envolventes()):
  q1 graves (escala/zoom/brillo), q2 medios (giro/forma), q3 agudos (destellos finos),
  q4 nivel suave, q5 fase que acelera con los medios, q6 crescendo muy lento.

Notas tecnicas:
- frac() NO existe en las ecuaciones (per_frame/olas/figuras): usar v - int(v). En HLSL si existe.
- ns-eel no distingue mayusculas: no usar R, G, B, X... como variables propias en olas/figuras.
- En el comp uv.y = 0 es arriba; en olas y figuras y = 0 es abajo.
- Acumuladores envueltos para sesiones largas: q5 (fase) se envuelve en 200*pi, asi que
  sin(q5*k) es continuo siempre que k tenga como mucho 2 decimales. Las fases que van a
  shaders como coordenada de textura o fase de seno se envuelven en su propio periodo.
- aspect.xy en los shaders: multiplicador para cuadrar uv (pantalla ancha: x=1, y<1).

Uso:  python gen_clasica.py   -> regenera presets_projectK/Clasica/*.milk
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "presets_projectK", "Clasica")
GENERO = "Clasica"


def envolventes(kb=0.88, km=0.92, kt=0.86, vel=0.25):
    """q1 graves, q2 medios, q3 agudos: envolventes de golpe con caida sobre niveles relativos.
    q4 nivel suave, q5 fase que acelera con los medios (envuelta), q6 crescendo lento."""
    return f"""
    dt = 1/max(fps,15);
    nb = max(bass-1.0,0); eb = max(eb*{kb}, nb); q1 = min(eb,1.4);
    nm = max(mid-1.0,0); em = max(em*{km}, nm); q2 = min(em,1.4);
    nt = max(treb-1.0,0); et = max(et*{kt}, nt); q3 = min(et,1.4);
    lv = lv*0.97 + 0.03*min((bass_att+mid_att+treb_att)/3,2); q4 = lv;
    fase = fase + dt*({vel} + 0.8*q2); fase = fase - 628.3185*int(fase/628.3185); q5 = fase;
    sube = sube*0.996 + 0.004*min(max((q4 - 0.8)*1.4, 0), 1.2);
    q6 = min(max(0.2 + 0.7*sube + 0.1*sin(time*0.045), 0.05), 1.0);
    """


# ---------------------------------------------------------------------------------------------
def p_arabesco():
    """Curvas finas de marfil y oro reflejadas como mariposa/rorschach que se retuercen con la musica."""
    p = Preset(f"projectK - {GENERO} - Arabesco de Marfil")
    p.base.update(decay=0.95, wave_mode=0, wave_alpha=0.0, zoom=1.0)
    p.frame = envolventes(0.87, 0.92, 0.85) + """
    zoom = 1.0 + 0.03*q1;
    rot = 0.0;
    """
    p.pixel = """
    dy = 0.004*sin(x*7 + q5*1.3) + 0.002*q2*cos(rad*12 - q5);
    dx = 0.003*sin(y*9 - q5)*(x-0.5)*2;
    """
    # dos curvas, cada una con su gemela reflejada: alas simetricas
    curvas = [((1.0, 0.95, 0.85), 3.0, 2.0, 0.0), ((0.95, 0.70, 0.30), 5.0, 3.0, 1.7)]
    for (r, g, b), fa, fb, ph in curvas:
        for lado in (1, -1):
            p.olas.append(Ola(samples=400, grueso=False, aditiva=True, smoothing=0.5, r=r, g=g, b=b, a=0.9,
                por_cuadro=f"""
                t1 = q5*0.7 + {ph}; t2 = q5*0.45 + {ph}*2;
                t3 = 0.20 + 0.10*q1 + 0.06*q6;
                t4 = 0.30 + 0.55*min(q1*1.5 + 0.2, 1);
                """,
                por_punto=f"""
                s = sample*6.2832;
                u = sin(s*{fa} + t1)*t3 + value1*0.06;
                v = sin(s*{fb} + t2 + sin(s + t1)*0.8)*0.36;
                tw = v*1.6*sin(t1*0.6);
                x = 0.5 + {lado}*abs(u*cos(tw) - v*0.25*sin(tw));
                y = 0.5 + v;
                a = t4;
                """))
    p.warp = """shader_body
{
    float2 u = uv;
    u.x = 0.5 + abs(uv.x - 0.5);
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*0.90 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv)*0.2 + GetBlur2(uv)*0.1;
    float3 tinte = lerp(float3(0.30, 0.40, 1.0), float3(0.70, 0.18, 0.30), q6);
    ret = c*(0.85 + 0.45*q1) + g*tinte;
}"""
    return p


def p_espiral():
    """Recursion infinita: arcos de oro que, con zoom y giro dependiente del radio, trazan una
    espiral logaritmica; lo viejo y tenue se enfria a cobalto."""
    p = Preset(f"projectK - {GENERO} - Espiral Aurea")
    p.base.update(decay=0.97, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.88, 0.93, 0.85) + """
    zoom = 1.02 + 0.03*q1 + 0.01*q6;
    rot = 0.0;
    """
    p.pixel = "rot = 0.02 + (0.09 + 0.04*q2)*(1 - rad);"
    p.olas.append(Ola(samples=360, grueso=True, aditiva=True, smoothing=0.5, r=1.0, g=0.80, b=0.38, a=1.0,
        por_cuadro="t1 = q5; t2 = 0.06 + 0.015*q1; t3 = 0.55 + 0.45*min(q1*1.5+0.2,1);",
        por_punto="""
        s = sample*6.2832;
        rr = t2*(1 + 0.10*sin(s*2 + t1) + value1*0.12);
        x = 0.5 + rr*cos(s)*0.5625; y = 0.5 + rr*sin(s);
        a = t3*(0.08 + 0.92*pow(0.5 + 0.5*sin(s*2 - t1*1.5), 6));
        """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, r=0.25, g=0.40, b=1.0, a=0.5,
        por_cuadro="t1 = -q5*1.3; t2 = 0.02 + 0.02*q3;",
        por_punto="""
        s = sample*6.2832;
        rr = t2*(1 + 0.2*sin(s*2 + t1));
        x = 0.5 + rr*cos(s)*0.5625; y = 0.5 + rr*sin(s);
        a = 0.5 + 0.5*pow(0.5 + 0.5*sin(s*2 + t1), 2);
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.33, 0.34));
    float3 frio = c*float3(0.78, 0.90, 1.18);
    c = lerp(c, frio, 0.10*(1.0 - saturate(l*2.0)));
    ret = c*0.968 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.4, 0.4, 0.2));
    float3 oro = c*float3(1.1, 0.85, 0.45);
    float3 cob = l*float3(0.25, 0.40, 1.10);
    ret = lerp(cob, oro, saturate(l*2.5))*(0.9 + 0.4*q1) + GetBlur1(uv)*float3(0.18, 0.14, 0.08);
}"""
    return p


def p_marmol():
    """Marmoleado liquido lento: hilos de luz arrastrados por remolinos suaves; fondo cobalto oscuro
    y vetas finas de marfil y oro."""
    p = Preset(f"projectK - {GENERO} - Vals de Cobalto")
    p.base.update(decay=0.985, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.87, 0.93, 0.85, vel=0.15) + "zoom = 1.0 + 0.01*q1;"
    p.pixel = """
    dx = 0.0035*sin(y*11 + q5) + 0.002*sin(y*23 - q5*1.7) ;
    dy = 0.0035*cos(x*9 - q5*0.8) + 0.002*cos(x*19 + q5*1.3);
    rot = 0.01*sin(rad*8 - q5)*(1 + 0.5*q1);
    """
    for i, y0 in enumerate((0.3, 0.5, 0.7)):
        p.olas.append(Ola(samples=256, grueso=False, aditiva=True, smoothing=0.7, r=1, g=1, b=1, a=0.9,
            por_cuadro=f"t1 = q5*{1.0 + 0.3*i:.2f}; t2 = 0.55 + 0.35*min(q1*1.5+0.2,1);",
            por_punto=f"""
            x = sample;
            y = {y0} + 0.08*sin(sample*{5 + 2*i} + t1) + value1*0.08;
            a = t2*sin(sample*3.1416);
            """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.03;
    ret = c*0.968 - 0.004;
}"""
    p.comp = """shader_body
{
    float l = dot(tex2D(sampler_main, uv).xyz, float3(0.4, 0.4, 0.2)) + dot(GetBlur1(uv), float3(0.1, 0.1, 0.05));
    float3 c0 = float3(0.01, 0.015, 0.05);
    float3 c1 = float3(0.07, 0.16, 0.62);
    float3 c2 = float3(0.92, 0.90, 0.82);
    float3 c3 = float3(0.92, 0.66, 0.22);
    float3 col = lerp(c0, c1, saturate(l*1.6));
    float veta = saturate(l*4.0 - 2.8);
    col = lerp(col, c2, veta*0.7);
    float oro = saturate(l*4.0 - 2.9);
    col = lerp(col, c3, oro*0.85);
    col += c3*oro*0.5*q1 + c2*veta*0.15*q1;
    ret = col;
}"""
    return p


def p_fuga():
    """Caleidoscopio de 6 pliegues sobre un buffer de curvas finas de oro y marfil; los anillos del
    caleidoscopio fluyen hacia afuera y su escala late con los graves."""
    p = Preset(f"projectK - {GENERO} - Fuga Hexagonal")
    p.base.update(decay=0.95, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.88, 0.92, 0.85) + """
    zoom = 0.99 + 0.03*q1;
    rot = 0.01 + 0.02*q2;
    q7 = 0.8 - 0.2*q1;
    dr = dr + dt*(0.04 + 0.10*q1); dr = dr - int(dr); q8 = dr;
    """
    p.pixel = "dx = 0.004*sin(y*13 + q5); dy = 0.004*cos(x*11 - q5);"
    p.olas.append(Ola(samples=300, grueso=False, aditiva=True, smoothing=0.5, r=0.95, g=0.70, b=0.28, a=1.0,
        por_cuadro="t1 = q5; t2 = 0.55 + 0.45*min(q1*1.5+0.3,1);",
        por_punto="""
        s = sample*6.2832;
        x = 0.5 + 0.30*sin(s*2 + t1)*cos(s*3 - t1*0.7);
        y = 0.5 + 0.30*sin(s*3 + t1*0.6) + value1*0.05;
        a = t2;
        """))
    p.olas.append(Ola(samples=300, grueso=False, aditiva=True, smoothing=0.5, r=1.0, g=0.93, b=0.80, a=0.8,
        por_cuadro="t1 = -q5*0.8; t2 = 0.4 + 0.4*min(q3*1.5+0.2,1);",
        por_punto="""
        s = sample*6.2832;
        x = 0.5 + 0.24*cos(s*4 + t1) + value1*0.04;
        y = 0.5 + 0.24*sin(s*5 - t1);
        a = t2;
        """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.90 - 0.005;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)*aspect.xy;
    float r = length(d);
    float rs = 0.34*abs(frac(r*q7*2.2 - q8)*2.0 - 1.0);
    float a = atan2(d.y, d.x) + time*0.06 + r*(2.0 + 1.5*sin(q5*0.2));
    float seg = 1.0472;
    float f = frac(a/seg);
    float k = abs(f - 0.5)*seg;
    float2 s = float2(cos(k), sin(k))*rs;
    float2 u = 0.5 + s/aspect.xy;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*0.2;
    float3 fondo = float3(0.09, 0.01, 0.03)*(1.0 - r);
    ret = fondo + c*float3(1.0, 0.9, 0.75)*(0.62 + 0.3*q1);
}"""
    return p


def p_interferencia():
    """Interferencia de dos fuentes de ondas concentricas: franjas de moire salvia, marfil y oro
    que se separan y se densifican con el crescendo."""
    p = Preset(f"projectK - {GENERO} - Crescendo Interferente")
    p.base.update(decay=0.9, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.86, 0.93, 0.85) + """
    fa2 = fa2 + dt*(0.6 + 2.0*q1); fa2 = fa2 - 6.2832*int(fa2/6.2832); q7 = fa2;
    q8 = (0.12 + 0.16*q6)*sin(q5*0.31); q9 = (0.10 + 0.12*q6)*cos(q5*0.23);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)*aspect.xy;
    float2 dd = d + 0.025*sin(d.yx*7.0 + float2(q5*0.4, -q5*0.3));
    float2 p1 = float2(q8, q9);
    float2 p2 = float2(-q8*0.8, -q9 + 0.05*sin(q5*0.2));
    float k = 24.0 + 26.0*q6;
    float v = sin(length(dd - p1)*k - q7) + sin(length(dd - p2)*k*1.07 - q7 + 1.3);
    float w = sin(atan2(d.y, d.x)*3.0 + length(d)*14.0 - q5*0.3);
    float lin = exp(-abs(v)*(5.0 - 1.5*q1));
    float lin2 = exp(-abs(v - 1.3)*9.0);
    float lin3 = exp(-abs(v + 1.3)*9.0);
    float3 salvia = float3(0.55, 0.65, 0.50);
    float3 marfil = float3(1.0, 0.94, 0.80);
    float3 oro = float3(0.88, 0.64, 0.26);
    float3 col = salvia*lin*(0.55 + 0.45*w) + oro*lin*(0.45 - 0.45*w) + marfil*lin2*0.7 + oro*lin3*0.45;
    float r = length(d);
    float3 fondo = float3(0.16, 0.02, 0.05)*(0.6 - 0.5*r);
    ret = fondo + col*1.25*(0.9 + 0.4*q1)*(1.35 - r*0.8);
}"""
    return p


def p_filigrana():
    """Espirografo (hipotrocoide de razon no entera) dorado que muta despacio, cruzado por una
    segunda curva cobalto, con un eco invertido teñido."""
    p = Preset(f"projectK - {GENERO} - Filigrana Orbital")
    p.base.update(decay=0.93, wave_mode=0, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.0, echo_orient=0)
    p.frame = envolventes(0.87, 0.92, 0.85) + """
    zoom = 1.0 + 0.03*q1;
    rot = 0.004 + 0.01*q2;
    q7 = 1.12 + 0.12*q1;
    """
    p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.3, r=1.0, g=0.78, b=0.35, a=0.6,
        por_cuadro="""
        t1 = q5*0.4; t2 = 3.5 + 1.2*sin(q5*0.07);
        t3 = 0.35 + 0.25*min(q1*1.5+0.3,1);
        """,
        por_punto="""
        s = sample*6.2832*4;
        bigr = 0.25; rr = bigr/t2*1.3; dd = 0.12 + 0.05*sin(t1*0.7) + value1*0.03;
        xx = (bigr - rr)*cos(s + t1) + dd*cos((bigr - rr)/rr*s - t1);
        yy = (bigr - rr)*sin(s + t1) - dd*sin((bigr - rr)/rr*s - t1);
        x = 0.5 + 0.10*sin(q5*0.13) + xx*0.5625*1.1*(1 + 0.3*sin(q5*0.09)); y = 0.5 + 0.08*cos(q5*0.11) + yy*1.1*(1 - 0.25*sin(q5*0.09));
        a = t3;
        """))
    p.olas.append(Ola(samples=400, grueso=False, aditiva=True, smoothing=0.3, r=0.30, g=0.45, b=1.0, a=0.5,
        por_cuadro="t1 = -q5*0.6;",
        por_punto="""
        s = sample*6.2832*3;
        xx = 0.17*cos(s + t1) + 0.07*cos(s*3.7 - t1*2);
        yy = 0.17*sin(s*1.3 + t1) - 0.07*sin(s*3.7 - t1*2);
        x = 0.5 + xx*0.5625*1.2; y = 0.5 + yy*1.2;
        a = 0.45;
        """))
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float2 e = 0.5 + (0.5 - uv)/q7;
    float le = dot(tex2D(sampler_main, e).xyz, float3(0.33, 0.33, 0.34));
    float3 eco = le*lerp(float3(0.20, 0.32, 0.90), float3(0.75, 0.55, 0.22), 0.5 + 0.5*sin(q5*0.2));
    ret = c*(0.6 + 0.3*q1) + eco*0.35 + GetBlur1(uv)*float3(0.45, 0.32, 0.15)*0.5;
}"""
    return p


def p_nervaduras():
    """Reaccion-difusion fina: patrones dendriticos que crecen solos; solo sus bordes se dibujan
    como venas de oro sobre burdeos muy oscuro."""
    p = Preset(f"projectK - {GENERO} - Nervaduras de Oro")
    p.base.update(decay=1.0, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.86, 0.92, 0.85) + """
    zoom = 1.004 + 0.02*q1;
    rot = 0.003*sin(q5*0.3);
    """
    p.pixel = "dx = 0.0015*sin(y*6 + q5); dy = 0.0015*cos(x*5 - q5);"
    p.olas.append(Ola(samples=200, grueso=True, aditiva=True, smoothing=0.5, r=1, g=1, b=1, a=1.0,
        por_cuadro="t1 = q5; t2 = 0.12 + 0.12*q1;",
        por_punto="""
        s = sample*6.2832;
        rr = t2*(1 + 0.3*sin(s*6 + t1) + value1*0.5);
        x = 0.5 + rr*cos(s)*0.5625; y = 0.5 + rr*sin(s);
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.18;
    float2 nuv = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, nuv).xyz - 0.5)*0.03;
    float l = dot(c, float3(0.33, 0.33, 0.34));
    ret = saturate(lerp(c, float3(l, l, l), 0.3)) - 0.01;
}"""
    p.comp = """shader_body
{
    float b1 = GetBlur1(uv).x;
    float e = exp(-abs(b1 - 0.5)*16.0);
    e = e*(0.55 + 0.6*q1);
    float3 fondo = float3(0.07, 0.008, 0.025);
    ret = fondo + float3(0.90, 0.64, 0.22)*e + float3(1.0, 0.94, 0.82)*e*e*0.5;
}"""
    return p


def p_seda():
    """Cuatro cintas de luz de la paleta que se pliegan sobre si mismas y dejan velos de feedback."""
    p = Preset(f"projectK - {GENERO} - Pliegues de Seda")
    p.base.update(decay=0.97, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.87, 0.92, 0.85, vel=0.3) + "zoom = 1.0;"
    p.pixel = """
    dy = -0.004 - 0.012*q1*(1-abs(x-0.5)*1.5);
    dx = 0.006*sin(y*8 + q5*1.2)*(0.5 + q2);
    sx = 1.0 + 0.004*sin(q5);
    """
    # (color, ganancia de alfa): el oro un poco mas presente
    cols = [((0.95, 0.90, 0.78), 0.85), ((0.88, 0.62, 0.20), 1.2), ((0.15, 0.30, 0.95), 1.0),
            ((0.40, 0.62, 0.42), 1.0)]
    for i, ((r, g, b), ga) in enumerate(cols):
        p.olas.append(Ola(samples=256, grueso=True, aditiva=True, smoothing=0.7, r=r, g=g, b=b, a=0.5,
            por_cuadro=f"t1 = q5*{0.8 + 0.2*i:.2f} + {i*1.6:.2f}; t2 = {ga}*(0.2 + 0.4*min(q1*1.5+0.2,1));",
            por_punto=f"""
            s = sample;
            x = 0.5 + 0.42*sin(s*3.1416*{1.5 + 0.5*i} + t1)*cos(s*2 + t1*0.3);
            y = 0.15 + 0.7*s + 0.06*sin(s*11 + t1*2) + value1*0.04;
            a = t2*sin(s*3.1416);
            """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.96 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(0.65 + 0.45*q1) + GetBlur2(uv)*0.3;
}"""
    return p


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    presets = [p_arabesco(), p_espiral(), p_marmol(), p_fuga(), p_interferencia(), p_filigrana(),
               p_nervaduras(), p_seda()]
    for p in presets:
        print(p.guardar(CARPETA))


if __name__ == "__main__":
    main()
