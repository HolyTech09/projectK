"""Genera los presets projectK de Tribal Guarachero (tribal mexicano, 3-ball, guaracha tribal).

Uso: python gen_tribal_guarachero.py   -> regenera todo en presets_projectK/Tribal Guarachero

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto, ni simbolos reconocibles. El genero (prehispanico-electronico) se nota solo en:
- la paleta: verde neon, morado y naranja sobre negro;
- el movimiento: giros en circulo de alta energia, repeticion hipnotica, todo en ciclos de TRES;
- la respuesta al ritmo: percusiones tribales rapidas (caidas muy cortas) y un ciclo de tres
  golpes (q12 = 0,1,2) que cambia el color dominante y da un empujon de giro mas fuerte en el
  primer golpe de cada tercia; cada 12 golpes se invierte el sentido del giro (q14).

Sincronia comun (ver ritmo() y tercia()):
- graves (q1)  -> pulso de escala/zoom y brillo;  q7 = envolvente del ultimo golpe contado;
- medios (q2)  -> giro y torsion;
- agudos (q3)  -> destellos y detalle fino;
- q6 cuenta de golpes, q11 fase de giro acumulada (crece con cada golpe: "giro de alta energia"),
  q13 velocidad de giro (impulso por golpe), q12 posicion en la tercia, q14 sentido (+1/-1).

Las ocho tecnicas:
  1. Caleido Prehispanico - feedback liquido (remolino per_pixel) doblado en 6 o 9 pliegues polares.
  2. Tunel de Trance      - tunel procedural (1/r, angulo) de tres brazos que se enroscan, en comp.
  3. Espirografo Ritual   - dos hipotrocoides de razon no entera que cambian de lazos cada tercia.
  4. Moire de Tres Golpes - interferencia de tres fuentes de anillos que orbitan en circulo.
  5. Plasma Ancestral     - plasma polar de simetria triple pintado en el warp y arrastrado por
                            el feedback en espiral (isolineas que fluyen).
  6. Remolino de Chispas  - chispas en filotaxis tragadas por un vortice que gira con cada golpe.
  7. Fractal Triple       - recursion IFS en el warp: tres copias giradas de la pantalla.
  8. Ondas en Circulo     - un anillo por golpe que el feedback expande y tuerce en espiral,
                            con espejo de cuatro cuadrantes en el comp.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

GENERO = "Tribal Guarachero"
CARPETA = os.path.join(RAIZ, "presets_projectK", GENERO)
DOSPI = 6.2832

# Paleta: 0 verde neon, 1 morado, 2 naranja.
PALETA = [(0.35, 1.0, 0.1), (0.6, 0.1, 1.0), (1.0, 0.45, 0.02)]


def ritmo(kb=0.76, km=0.82, kt=0.70, refr=0.11, umbral=1.2):
    """Bloque per_frame comun (tribal: caidas muy cortas, tempo alto).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, tg.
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
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def tercia(base=0.006, empuje=0.05):
    """Ciclo de tres golpes y giro de alta energia.
    q12 = posicion en la tercia (0,1,2), q14 = sentido (cambia cada 12 golpes, suavizado),
    q13 = velocidad de giro (impulso por golpe, mas fuerte en el primero de la tercia),
    q11 = fase de giro acumulada (acotada)."""
    return f"""
    q12 = cuenta % 3;
    objs = if(below(cuenta % 24, 12), 1, -1);
    sent = sent + (objs - sent)*min(0.12*dt, 1);
    q14 = sent;
    velg = velg*pow(0.88, dt) + golpe*(0.5 + 0.7*equal(q12, 0));
    velg = min(velg, 2.5);
    q13 = velg;
    fg = fg + ({base} + {empuje}*velg + 0.02*q2)*dt*sent;
    fg = fg - int(fg/{DOSPI*10})*{DOSPI*10};
    q11 = fg;
    """


def color(var, idx):
    """{var}r/g/b = color de la paleta segun el indice 0..2 (expresion)."""
    c = f"({idx})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{PALETA[i][k]}" for i in range(3) if PALETA[i][k]]
        comps.append(" + ".join(partes) if partes else "0")
    return f"{var}r = {comps[0]}; {var}g = {comps[1]}; {var}b = {comps[2]};"


# funcion de paleta en shader: t en 0..1 recorre verde -> morado -> naranja -> verde
def pal_hlsl(t):
    return (f"lerp(lerp(float3(0.35, 1.0, 0.1), float3(0.6, 0.1, 1.0), saturate(frac({t})*3.0)), "
            f"float3(1.0, 0.45, 0.02), saturate(frac({t})*3.0 - 1.0))*(1.0 - saturate(frac({t})*3.0 - 2.0)) "
            f"+ float3(0.35, 1.0, 0.1)*saturate(frac({t})*3.0 - 2.0)")


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def caleido_prehispanico():
    """Remolino liquido de feedback (rot por pixel con senos de rad/ang) que tuerce dos trazos
    finos de color; el comp lo dobla en 6 o 9 pliegues polares que giran con q11."""
    p = nuevo("Caleido Prehispanico")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + tercia() + """
    q4 = 6 + 3*(int(cuenta/12) % 2);
    q5 = 0.08*sin(time*0.23); q10 = 0.06*cos(time*0.19);
    zoom = 1.025 + 0.06*q1;
    """
    p.pixel = """
    rot = (0.06*sin(rad*8 - time*1.6) + 0.05*q2*cos(ang*3 + time))*q14 + 0.03*q13*q14;
    zoom = zoom + 0.04*sin(rad*12 - time*2.5)*(0.3 + q1);
    dx = 0.005*sin(y*10 + time*1.2);
    dy = 0.005*cos(x*9 - time);
    """
    for i in range(2):
        p.olas.append(Ola(samples=300, espectro=(i == 0), grueso=False, aditiva=True,
                          smoothing=0.3, por_punto=f"""
    t = sample*6.2832;
    rr = {0.18 + i*0.08} + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q11*{1 + i});
    x = 0.5 + rr*cos(t*{1 + i} + q11)*q19*1.3;
    y = 0.5 + rr*sin(t*{2 - i} - q11*0.7)*q19;
    sel = (q12 + {i} + int(sample*3)) % 3;
    {color("", "sel")}
    a = {0.8 if i == 0 else 0.35} + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*0.955 - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q5, q10);
    float r = length(d);
    float a = atan2(d.y, d.x) + q11*0.3;
    float seg = 6.28318/q4;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx + float2(q5, q10)*0.5;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*(0.3 + 0.5*q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def tunel_de_trance():
    """Tunel infinito procedural: anillos en 1/r y tres brazos que se enroscan con la fase de
    giro; el bajo empuja el viaje y la tercia corre el color de los anillos."""
    p = nuevo("Tunel de Trance")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + tercia(0.01, 0.06) + """
    viaje = viaje + (0.4 + 2.5*q1 + 0.4*q13)/max(fps, 15);
    viaje = viaje - int(viaje/30)*30;
    q4 = viaje;
    q5 = 0.1*sin(time*0.29); q10 = 0.07*cos(time*0.23);
    q15 = q12/3;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q5, q10);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a*3.0 + q11 + z*1.2;
    float anillos = pow(abs(sin(z*6.28318)), 14.0);
    float brazos = pow(abs(sin(aa*0.5)), 30.0);
    float cruce = pow(abs(sin(z*3.14159 - aa)), 24.0);
    float lum = (anillos*0.6 + brazos*0.8 + cruce*0.9)*saturate(r*3.0 - 0.06);
    float t = z*0.333 + q15;
    float3 pal = """ + pal_hlsl("t") + """;
    float3 c = pal*lum*(0.7 + 0.9*q1) + float3(1.0, 0.6, 0.2)*cruce*0.3*q3*saturate(r*2.0);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def espirografo_ritual():
    """Dos hipotrocoides de razon no entera que cruzan su centro; el numero de lazos cambia cada
    tercia (3 -> 6 -> 9) y la fase de giro de alta energia los hace rodar; estela que se abre."""
    p = nuevo("Espirografo Ritual")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + tercia() + """
    obj = 3 + 3*(int(cuenta/3) % 3);
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q4 = nk;
    zoom = 1.0 + 0.05*q1;
    rot = 0.01*q14 + 0.03*q13*q14;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q4 + {dk};
    dd = 1.1 + 0.3*sin(q11*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q11*{s});
    py = sin(t) - dd*sin(t*kk - q11*{s});
    sc = (0.42 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    {col}
    a = 0.28 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", col=color("", "q12"))))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.33", col=color("", "(q12 + 1) % 3"))))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.86, 0.92) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15 + GetBlur3(uv)*0.05;
""" + final(1.0) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def moire_tres_golpes():
    """Interferencia de tres fuentes de ondas circulares que orbitan en circulo (fase q11); el
    bombo comprime la longitud de onda y los agudos encienden las crestas en naranja."""
    p = nuevo("Moire de Tres Golpes")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + tercia(0.008, 0.04) + """
    ph = ph + (1.5 + 7*q1)/max(fps, 15);
    ph = ph - int(ph/62.83)*62.83;
    q4 = ph;
    q5 = 30 + 10*q1;
    q10 = 0.2 + 0.06*sin(time*0.17);
    q15 = time*0.03 - int(time*0.03);
    """
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float2 s1 = q10*float2(cos(q11), sin(q11));
    float2 s2 = q10*float2(cos(q11 + 2.094), sin(q11 + 2.094));
    float2 s3 = q10*float2(cos(q11 + 4.189), sin(q11 + 4.189));
    float v = sin(length(p - s1)*q5 - q4) + sin(length(p - s2)*q5 - q4) + sin(length(p - s3)*q5 - q4);
    float m = pow(saturate(abs(v)/3.0), 2.0);
    float fino = pow(abs(sin(v*1.5708)), 20.0);
    float t = v*0.08 + q15 + length(p)*0.4;
    float3 pal = """ + pal_hlsl("t") + """;
    float3 c = pal*(m*0.5 + fino*0.7)*(0.6 + 0.9*q1) + float3(1.0, 0.45, 0.02)*fino*0.5*q3;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def plasma_ancestral():
    """Plasma polar de simetria triple pintado en el warp (isolineas finas) que el feedback
    arrastra en espiral: el giro per_pixel sigue q13 y el bajo empuja hacia afuera."""
    p = nuevo("Plasma Ancestral")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + tercia(0.005, 0.03) + """
    f = f + (0.3 + 1.5*q1 + 0.4*q2)/max(fps, 15);
    f = f - int(f/62.83)*62.83;
    q4 = f;
    q15 = q12/3 + time*0.02;
    q15 = q15 - int(q15);
    """
    p.pixel = """
    rot = (0.02 + 0.03*q13)*q14*(1.1 - rad);
    zoom = 1.01 + 0.04*q1 + 0.01*sin(ang*3 + q11);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*0.9 - 0.006;
    float2 p = (uv - 0.5)/aspect.yx;
    float r = length(p);
    float a = atan2(p.y, p.x);
    float v = sin(r*9.0 - q4*1.5) + sin(a*3.0 + q11 + r*5.0) + sin(p.x*5.0 + q4*0.6) * sin(p.y*5.0 - q4*0.4);
    float lin = pow(abs(sin(v*2.4)), 22.0);
    float t = v*0.12 + q15;
    float3 pal = """ + pal_hlsl("t") + """;
    float3 col = pal*lin*(0.35 + 0.6*q1) + float3(1.0, 0.5, 0.1)*pow(abs(sin(v*4.8)), 40.0)*0.4*q3;
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*(0.25 + 0.4*q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def remolino_de_chispas():
    """Chispas sembradas en filotaxis (angulo aureo) por todo el ancho; un vortice central las
    traga girando con cada golpe (rot por pixel fuerte cerca del centro) y deja brazos de luz."""
    p = nuevo("Remolino de Chispas")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + tercia(0.008, 0.05) + """
    q4 = 0.75 + 0.5*q1;
    q15 = 0.5 + 0.18*sin(time*0.21 + q11*0.2);
    q16 = 0.5 + 0.12*cos(time*0.17);
    """
    p.pixel = """
    cx = q15; cy = q16;
    ddx = (x - q15)*1.6; ddy = y - q16;
    dd = sqrt(ddx*ddx + ddy*ddy);
    rot = q14*(0.04 + 0.06*q13 + 0.03*q2)*(1.2 - dd*1.5) + 0.03*sin(dd*14 - time*2)*q14;
    zoom = 0.985 - 0.03*q1 + 0.02*dd;
    dx = 0.004*sin(y*12 + time*2)*(0.4 + q3);
    dy = 0.004*cos(x*10 - time*1.7)*(0.4 + q3);
    """
    for i in range(2):
        p.olas.append(Ola(samples=280, puntos=True, grueso=True, aditiva=True, smoothing=0.0,
                          por_punto=f"""
    n = sample*280;
    an = n*2.39996 + q11*{0.5 + i*0.4} + {i*1.7};
    u = n*0.61803 - int(n*0.61803);
    rr = 0.5*sqrt(u)*q4 + 0.01*value1;
    x = 0.5 + rr*cos(an)*q19*1.8*q18;
    y = 0.5 + rr*sin(an)*q19;
    sel = (q12 + {i} + int(u*3)) % 3;
    {color("", "sel")}
    a = 0.25 + 0.4*q1*(1 - u*0.5) + 0.3*q3*u;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.0025;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*(0.5 + 0.5*q1) + GetBlur2(uv)*0.25;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def fractal_triple():
    """Recursion IFS en el warp: cada cuadro la pantalla se vuelve tres copias suyas giradas y
    a escala; el atractor gira con la fase de alta energia y se abre con cada golpe."""
    p = nuevo("Fractal Triple")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + tercia(0.004, 0.02) + """
    orb = orb + (0.003 + 0.01*q3)*dt;
    orb = orb - int(orb/6.2832)*6.2832;
    q4 = q11*0.5;
    q5 = 1.8 - 0.22*q1;
    dd = 0.27 + 0.04*sin(time*0.17);
    q10 = dd*cos(orb);          q15 = dd*sin(orb);
    q16 = dd*cos(orb + 2.094);  q17 = dd*sin(orb + 2.094);
    q20 = dd*cos(orb + 4.189);  q21 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto=f"""
    t = sample*6.2832;
    rr = 0.16 + 0.07*q1 + value1*0.06 + 0.04*sin(t*2 + q11);
    x = 0.5 + rr*cos(t)*q19*1.4;
    y = 0.5 + rr*sin(t)*q19*1.4;
    {color("", "q12")}
    a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q15))*q5;
    float2 d2 = (p - float2(q16, q17))*q5;
    float2 d3 = (p - float2(q20, q21))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.5, 1.0, 0.4);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.8, 0.4, 1.0));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.7, 0.3));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.8 + GetBlur1(uv)*1.6 + GetBlur2(uv)*float3(0.4, 0.2, 0.6);
""" + final(2.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def ondas_en_circulo():
    """Un anillo fino nace en el centro con cada golpe (color de la tercia); el feedback lo
    expande y lo tuerce en espiral (giro que crece hacia afuera), y el comp refleja la imagen en
    cuatro cuadrantes: ondas concentricas que se cruzan en un tejido hipnotico."""
    p = nuevo("Ondas en Circulo")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + tercia(0.006, 0.04) + """
    q4 = 0.4 + 0.6*q7;
    q15 = 0.5 + 0.2*cos(q11*0.7)*q8;
    q16 = 0.5 + 0.16*sin(q11*0.7)*q9;
    zoom = 1.0;
    """
    p.pixel = """
    cx = q15; cy = q16;
    zoom = 1.035 + 0.05*q1 - 0.02*rad;
    rot = q14*(0.01 + 0.04*q13 + 0.02*q2)*rad*2;
    """
    for i in range(2):
        p.olas.append(Ola(samples=240, aditiva=True, grueso=True, smoothing=0.3, por_punto=f"""
    t = sample*6.2832;
    rr = {0.05 + i*0.05} + 0.03*q1 + value1*0.02*(1 + q3*2);
    x = q15 + rr*cos(t + q11)*q19*{1.0 + i*0.6};
    y = q16 + rr*sin(t + q11)*q19;
    {color("", f"(q12 + {i}) % 3")}
    a = q4*{1.0 - i*0.4};
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.95, 0.97) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float2 m2 = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, m).xyz*0.7);
    c = max(c, tex2D(sampler_main, m2).xyz*0.7);
    c += GetBlur1(uv)*(0.3 + 0.4*q1);
""" + final(1.5) + "\n}"
    return p


PRESETS = [caleido_prehispanico, tunel_de_trance, espirografo_ritual, moire_tres_golpes,
           plasma_ancestral, remolino_de_chispas, fractal_triple, ondas_en_circulo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
