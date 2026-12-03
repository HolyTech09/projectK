"""Genera los presets projectK del genero Ambient (ambient, lo-fi, chill, baladas lentas).

Version ABSTRACTA / psicodelica: nada figurativo. Curvas polares que respiran, plasma de ruido,
cortinas de luz boreal, tuneles, moire, esporas con estelas, prismas y vortices. El genero se
expresa por la paleta (azules, turquesa, lavanda, rosa suave, verde aurora) y por el movimiento:
deriva lenta, respiracion, nunca cortes. El ritmo (si lo hay) se traduce en respiraciones
de tamano/brillo con caida larga; en calma todo sigue vivo con su propia deriva.

Capas de sincronia (ver envolventes()):
  q1 graves (respiracion/escala/brillo), q2 medios (deriva/giro), q3 agudos (chispas finas),
  q4 nivel suave, q5 fase lenta que acelera un poco con los medios (envuelta en 200*pi),
  q6 la misma fase envuelta en 100 (para coordenadas de textura de ruido, periodicas en 1).

Notas tecnicas:
- frac() NO existe en las ecuaciones (per_frame/olas/figuras): usar v - int(v). En HLSL si existe.
- ns-eel no distingue mayusculas: no usar R, G, B, X... como variables propias en olas/figuras.
- En el comp uv.y = 0 es arriba; en olas y figuras y = 0 es abajo.
- sin(q5*k) es continuo al envolver si k tiene como mucho 2 decimales; q6*k en texturas es
  continuo si k*100 es entero. Lo que se dibuja en el comp NO deja estela: para feedback,
  dibujar en el warp y mostrar en el comp.

Uso:  python gen_ambient.py   -> regenera presets_projectK/Ambient/*.milk
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "presets_projectK", "Ambient")
GENERO = "Ambient"


def envolventes(kb=0.90, km=0.94, kt=0.88, vel=0.15):
    """q1 graves, q2 medios, q3 agudos (envolventes de golpe con caida larga);
    q4 nivel suave; q5 fase lenta (envuelta en 200*pi); q6 fase de textura (envuelta en 100)."""
    return f"""
    dt = 1/max(fps,15);
    nb = max(bass-1.0,0); eb = max(eb*{kb}, nb); q1 = min(eb,1.3);
    nm = max(mid-1.0,0); em = max(em*{km}, nm); q2 = min(em,1.3);
    nt = max(treb-1.0,0); et = max(et*{kt}, nt); q3 = min(et,1.3);
    lv = lv*0.97 + 0.03*min((bass_att+mid_att+treb_att)/3,2); q4 = lv;
    paso = dt*({vel} + 0.4*q2);
    fase = fase + paso; fase = fase - 628.3185*int(fase/628.3185); q5 = fase;
    ftx = ftx + paso; ftx = ftx - 100*int(ftx/100); q6 = ftx;
    """


# ---------------------------------------------------------------------------------------------
def p_polar():
    """Curvas polares de razon cambiante (5/3 a 7/3) turquesa y rosa: la figura se deshace y se
    rehace mientras respira con el bajo; halos que se retuercen con un giro que cambia de signo."""
    p = Preset(f"projectK - {GENERO} - Respiracion Polar")
    p.base.update(decay=0.96, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.90, 0.94, 0.88) + """
    zoom = 1.008 + 0.03*q1;
    rot = 0.0;
    q7 = 0.014*sin(q5*0.3);
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*5 + q5)*rad; rot = q7*(1.2 - rad);"
    for i, (r, g, b, ph) in enumerate([(0.25, 0.95, 0.85, 0.0), (0.98, 0.60, 0.82, 2.0)]):
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.5, r=r, g=g, b=b, a=0.9,
            por_cuadro=f"""
            t1 = q5*{0.35 + 0.15*i:.2f} + {ph}; t2 = 0.18 + 0.05*sin(q5*0.4 + {ph}) + 0.08*q1;
            t3 = 0.25 + 0.4*min(q1*1.5 + 0.2, 1);
            t4 = 2.0 + 0.3333*sin(q5*0.11 + {ph});
            t5 = 6*sin(q5*0.17 + {ph}) + 3*q2;
            """,
            por_punto="""
            s = sample*6.2832*3;
            rr = t2*cos(t4*s) + value1*0.03;
            tw = s + t1 + rr*t5;
            x = 0.5 + rr*cos(tw)*0.5625; y = 0.5 + rr*sin(tw);
            a = t3;
            """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 g = GetBlur1(uv)*0.2 + GetBlur2(uv)*0.1;
    ret = c*float3(0.8, 0.85, 0.95)*(0.7 + 0.35*q1) + g*float3(0.5, 0.4, 0.9)*0.8;
}"""
    return p


def p_plasma():
    """Plasma de ruido con dominio deformado, dibujado en el warp con un rastro de feedback:
    filamentos turquesa, lavanda y rosa que se derriten y dejan estela al expandirse."""
    p = Preset(f"projectK - {GENERO} - Deriva de Plasma")
    p.base.update(decay=0.9, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.89, 0.94, 0.88) + "q7 = 0.6 + 0.9*q1; zoom = 1.008 + 0.01*q1;"
    p.pixel = "rot = 0.004*sin(q5*0.2 + rad*3);"
    p.warp = """shader_body
{
    float2 d = (uv_orig - 0.5)*aspect.xy;
    float t = q6*0.05;
    float n1 = tex2D(sampler_noise_hq, d*0.12 + float2(t*0.4, 0.13)).x;
    float n2 = tex2D(sampler_noise_hq, d*0.18 + float2(-t*0.2, t*0.4) + n1*0.25).y;
    float n3 = tex2D(sampler_noise_hq, d*0.30 + n2*0.20 + float2(0.37, -t*0.6)).z;
    float v = n1*0.3 + n2*0.4 + n3*0.3;
    float fil = 1.0 - abs(sin(v*24.0 + q5*0.6));
    fil = pow(fil, 5.0);
    float3 tur = float3(0.12, 0.72, 0.85);
    float3 lav = float3(0.60, 0.45, 0.95);
    float3 ros = float3(0.95, 0.55, 0.75);
    float h = frac(v*2.0 + q6*0.02);
    float3 col = lerp(tur, lav, saturate(h*2.0));
    col = lerp(col, ros, saturate(h*2.0 - 1.0));
    float3 nuevo = col*0.10*(0.4 + v) + col*fil*q7;
    float3 viejo = tex2D(sampler_main, uv).xyz;
    ret = nuevo*0.75 + viejo*0.32;
}"""
    p.comp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*1.05;
}"""
    return p


def p_boreal():
    """Cortinas de luz: lineas onduladas con vetas verticales finas en verde aurora que el feedback
    arrastra hacia arriba a velocidades distintas; al envejecer, la estela vira a rosa suave."""
    p = Preset(f"projectK - {GENERO} - Velo Boreal")
    p.base.update(decay=0.97, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.90, 0.94, 0.88) + "zoom = 1.0;"
    p.pixel = """
    dy = -(0.003 + 0.0045*(0.5 + 0.5*sin(x*7 + q5*0.4)) + 0.004*q1);
    dx = 0.0015*sin(y*5 + q5*0.3);
    """
    cols = [(0.25, 1.0, 0.55, 0.18, 0.0), (0.30, 0.95, 0.75, 0.34, 2.1), (0.80, 0.45, 0.70, 0.26, 4.0)]
    for i, (r, g, b, y0, ph) in enumerate(cols):
        p.olas.append(Ola(samples=400, grueso=True, aditiva=True, smoothing=0.6, r=r, g=g, b=b, a=1.0,
            por_cuadro=f"""
            t1 = q5*{0.5 + 0.2*i:.2f} + {ph}; t2 = 0.7 + 0.3*min(q1*1.5 + 0.2, 1);
            """,
            por_punto=f"""
            x = sample;
            y = {y0} + 0.08*sin(sample*5 + t1) + 0.04*sin(sample*13 - t1*1.3) + value1*0.02;
            a = t2*(0.25 + 0.75*pow(0.5 + 0.5*sin(sample*{70 + 17*i} + t1*3), 3))*sin(sample*3.1416);
            """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = float3(c.x*0.965 + c.y*0.009, c.y*0.972, c.z*0.972 + c.y*0.008);
    ret = c - 0.0015;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(0.85 + 0.35*q1) + GetBlur1(uv)*float3(0.3, 0.6, 0.45)*0.6;
}"""
    return p


def p_tunel():
    """Tunel infinito de bruma: el espacio se mapea en polar (1/r) y viaja hacia el centro."""
    p = Preset(f"projectK - {GENERO} - Tunel de Bruma")
    p.base.update(decay=0.9, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.90, 0.94, 0.88) + """
    viaje = viaje + dt*(0.08 + 0.35*q1); viaje = viaje - 2*int(viaje/2); q7 = viaje;
    q8 = 0.05*sin(q5*0.3); q9 = 0.04*cos(q5*0.23);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)*aspect.xy - float2(q8, q9);
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float2 tu = float2(a*0.477465 + q6*0.05, 0.25/r + q7);
    float n = tex2D(sampler_noise_hq, tu*float2(1.0, 0.5)).x;
    float n2 = tex2D(sampler_noise_hq, tu*float2(2.0, 1.0) + 0.3).y;
    float anillo = pow(1.0 - abs(sin((0.25/r + q7)*9.42478)), 8.0);
    float vetas = pow(saturate(1.0 - abs(n2*2.0 - 1.0)), 5.0);
    float prof = saturate(r*2.2);
    float3 azul = float3(0.10, 0.30, 0.85);
    float3 lav = float3(0.65, 0.50, 0.95);
    float3 tur = float3(0.20, 0.85, 0.80);
    float3 col = lerp(azul, lav, n)*(0.25 + 0.5*n) + tur*vetas*0.8 + lav*anillo*(0.25 + 0.8*q1);
    ret = col*prof*(0.8 + 0.4*q1);
}"""
    return p


def p_moire():
    """Dos velos de lineas finas que giran lento uno contra otro: bandas de moire azul, lavanda y
    rosa que respiran (la frecuencia sigue al nivel suave; el bajo solo da brillo)."""
    p = Preset(f"projectK - {GENERO} - Velos Cruzados")
    p.base.update(decay=0.85, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.90, 0.94, 0.88) + """
    q7 = q5*0.08; q8 = q7 + 0.10 + 0.08*sin(q5*0.13);
    q9 = 80 + 10*min(q4, 1.5);
    zoom = 1.006;
    """
    p.warp = """shader_body
{
    float2 d = (uv_orig - 0.5)*aspect.xy;
    float2 d1 = float2(cos(q7), sin(q7));
    float2 d2 = float2(cos(q8), sin(q8));
    float r = length(d);
    float l1 = 0.5 + 0.5*sin(dot(d, d1)*q9 + r*r*30.0);
    float l2 = 0.5 + 0.5*sin(dot(d, d2)*q9*1.05 - r*r*25.0 + q5*0.2);
    float m = l1*l2;
    float bt = 0.5 + 0.5*cos(dot(d, d1)*q9 - dot(d, d2)*q9*1.05 + r*r*55.0 - q5*0.2);
    float3 lav = float3(0.62, 0.48, 0.98);
    float3 azul = float3(0.10, 0.35, 0.95);
    float3 ros = float3(0.98, 0.62, 0.82);
    float3 col = lav*pow(m, 2.0)*0.30 + azul*pow(bt, 2.0)*0.55 + ros*pow(bt, 6.0)*(0.5 + 0.4*m) + lav*pow(bt, 3.0)*0.25;
    col *= (1.15 - r*0.55)*0.6;
    ret = col + tex2D(sampler_main, uv).xyz*0.25;
}"""
    p.comp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*(1.15 + 0.45*q1);
}"""
    return p


def p_esporas():
    """Esporas de luz en orbitas de lissajous con estelas largas que se curvan en remolino."""
    p = Preset(f"projectK - {GENERO} - Esporas de Luz")
    p.base.update(decay=0.98, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.89, 0.94, 0.86) + """
    zoom = 1.004 + 0.015*q1;
    rot = 0.004;
    """
    p.pixel = "rot = rot + 0.04*(1-rad)*(0.7 + 0.3*sin(q5*0.4)); dx = 0.002*sin(y*8 + q5); dy = 0.002*cos(x*6 - q5);"
    cols = [(0.30, 0.95, 0.85), (0.98, 0.58, 0.80), (0.55, 0.60, 1.0)]
    for i, (r, g, b) in enumerate(cols):
        p.figuras.append(Figura(lados=24, instancias=10, aditiva=True, r=r, g=g, b=b, a=0.9,
            r2=r, g2=g, b2=b, a2=0.0,
            por_cuadro=f"""
            k = instance + {i}*10;
            fx = 0.7 + 0.13*(k - 4*int(k/4)) + 0.05*{i};
            fy = 0.5 + 0.11*(k - 3*int(k/3));
            x = 0.5 + (0.18 + 0.02*k - 0.3*int(k/15))*sin(q5*fx + k*1.3);
            y = 0.5 + (0.30 - 0.008*k)*cos(q5*fy + k*2.1);
            rad = 0.016 + 0.005*(k - 5*int(k/5)) + 0.025*q1;
            a = 0.7 + 0.3*q1 + 0.2*q3;
            """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.982 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*(0.9 + 0.4*q1) + GetBlur1(uv)*0.6 + GetBlur2(uv)*float3(0.35, 0.3, 0.7)*0.7;
}"""
    return p


def p_prisma():
    """Lissajous descentrada cuya estela se abre en abanicos por canal (zoom y giro distintos por
    canal en el warp), remapeados a rosa, turquesa y lavanda."""
    p = Preset(f"projectK - {GENERO} - Hilos Cromaticos")
    p.base.update(decay=0.97, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.90, 0.94, 0.88) + """
    q7 = 0.015 + 0.012*q1;
    q8 = 0.010 + 0.006*sin(q5*0.21);
    """
    p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.6, r=0.9, g=0.9, b=1.0, a=1.0,
        por_cuadro="""
        t1 = q5*0.6; t2 = 0.45 + 0.45*min(q1*1.5 + 0.2, 1);
        t3 = 0.5 + 0.15*sin(q5*0.17); t4 = 0.5 + 0.12*cos(q5*0.13);
        """,
        por_punto="""
        s = sample*6.2832;
        x = t3 + 0.20*sin(s*3 + t1) + 0.06*sin(s*7 - t1*1.4) + value1*0.02;
        y = t4 + 0.26*sin(s*2 + t1*0.7) + value1*0.03;
        a = t2;
        """))
    p.warp = """shader_body
{
    float2 d = (uv - 0.5)*aspect.xy;
    float k = q7;
    float w = q8;
    float cw = cos(w); float sw = sin(w);
    float2 dr = float2(d.x*cw - d.y*sw, d.x*sw + d.y*cw)*(1.0 - k*1.5);
    float2 dg = d*(1.0 - k*0.6);
    float2 db = float2(d.x*cw + d.y*sw, -d.x*sw + d.y*cw)*(1.0 - k*0.2);
    float r = tex2D(sampler_main, 0.5 + dr/aspect.xy).x;
    float g = tex2D(sampler_main, 0.5 + dg/aspect.xy).y;
    float b = tex2D(sampler_main, 0.5 + db/aspect.xy).z;
    ret = float3(r, g, b)*0.962 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 t = c.x*float3(0.95, 0.50, 0.80) + c.y*float3(0.15, 0.80, 0.75) + c.z*float3(0.45, 0.40, 1.0);
    ret = t*0.75*(0.8 + 0.45*q1) + GetBlur1(uv)*float3(0.25, 0.3, 0.6)*0.6;
}"""
    return p


def p_vortice():
    """Vortice lento que absorbe hacia el centro anillos de espectro; la comp los tine de verde
    aurora (lo brillante) a azul (lo tenue) y un nucleo rosado late con el bajo."""
    p = Preset(f"projectK - {GENERO} - Vortice Lento")
    p.base.update(decay=0.975, wave_mode=0, wave_alpha=0.0)
    p.frame = envolventes(0.90, 0.94, 0.88) + "zoom = 0.985 - 0.015*q1;"
    p.pixel = """
    rot = 0.10*(1.1 - rad)*(1 + 0.6*q2);
    zoom = zoom - 0.03*(1 - rad);
    """
    p.olas.append(Ola(samples=256, espectro=True, grueso=True, aditiva=True, smoothing=0.5, r=0.3, g=1.0, b=0.6, a=0.9,
        por_cuadro="t1 = q5*0.5; t2 = 0.4 + 0.6*min(q1*1.5 + 0.2, 1);",
        por_punto="""
        s = sample*6.2832;
        rr = 0.44 + value1*0.05 + 0.02*sin(s*4 + t1);
        x = 0.5 + rr*cos(s + t1)*0.95; y = 0.5 + rr*sin(s + t1);
        a = t2;
        """))
    p.olas.append(Ola(samples=256, grueso=False, aditiva=True, smoothing=0.5, r=0.3, g=0.5, b=1.0, a=0.8,
        por_cuadro="t1 = -q5*0.7;",
        por_punto="""
        s = sample*6.2832;
        rr = 0.35 + value1*0.04 + 0.03*sin(s*3 - t1);
        x = 0.5 + rr*cos(s + t1)*0.9; y = 0.5 + rr*sin(s + t1);
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.3, 0.5, 0.2));
    float3 col = lerp(float3(0.08, 0.22, 0.75), float3(0.28, 1.0, 0.52), saturate(l*1.6))*saturate(l*1.8);
    float2 d = (uv - 0.5)*aspect.xy;
    float cen = exp(-dot(d, d)*40.0);
    float lb = dot(GetBlur2(uv), float3(0.3, 0.5, 0.2));
    ret = col*(0.85 + 0.35*q1) + lb*float3(0.08, 0.35, 0.30)*0.6 + float3(0.95, 0.60, 0.85)*cen*(0.1 + 0.3*q1);
}"""
    return p


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    presets = [p_polar(), p_plasma(), p_boreal(), p_tunel(), p_moire(), p_esporas(), p_prisma(), p_vortice()]
    for p in presets:
        print(p.guardar(CARPETA))


if __name__ == "__main__":
    main()
