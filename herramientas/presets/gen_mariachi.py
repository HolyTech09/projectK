"""Genera los presets projectK de Mariachi (son jalisciense, ranchera, huapango, son de mariachi).

Uso: python gen_mariachi.py   -> regenera todo en presets_projectK/Mariachi

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles). Nada figurativo: ni objetos, ni instrumentos,
ni paisajes, ni texto. El genero se nota solo en:
- la paleta: plata, negro, rojo carmesi y dorado (rampa negro -> carmesi -> oro -> plata);
- el caracter del movimiento: majestuoso y amplio, con ARRANQUES (q14) cuando el bajo pega fuerte;
- la respuesta al ritmo:
  graves (q1)  -> pulso de escala/zoom y brillo;
  medios (q2)  -> giro, forma y el RASGUEO de la vihuela: una vibracion fina y rapida de las
                  lineas y del campo (amplitud chica, frecuencia alta) que crece con los medios;
  agudos (q3)  -> destellos plateados finos (trompetas);
  SESQUIALTERA (q10): el contador de golpes arma ciclos de 12 tiempos: los primeros 6 en 6/8
  (3+3: el sentido de giro cambia cada 3 golpes) y los siguientes 6 en 3/4 (2+2+2: cambia cada
  2). q12 vale 6 en la mitad 6/8 y 3 en la mitad 3/4 (lobulos / pliegues que lo acompanan).

Las 8 tecnicas:
  1. Caleido Sesquialtera   - feedback liquido doblado en 6 pliegues (caleidoscopio en comp) cuyo
                              giro alterna con la sesquialtera.
  2. Espiral Carmesi        - tunel en espiral logaritmica procedural (comp) de brazos carmesi con
                              crestas doradas; avanza y cambia de sentido con el compas.
  3. Harmonografo de Plata  - curvas de harmonografo amortiguado (olas) plateadas que vibran con el
                              rasgueo; sus estelas se enfrian a carmesi.
  4. Interferencia de Plata - moire de dos fuentes de anillos finos que orbitan; plata/oro sobre
                              negro con franjas carmesi.
  5. Marmol Carmesi         - plasma con dominio deformado (vetas tipo marmol) mezclado con
                              feedback; las vetas tiemblan con los medios.
  6. Arranque Dorado        - rafagas radiales de chispas (figuras instanciadas) que salen en
                              cada arranque y se curvan en un remolino de feedback.
  7. Vortice Majestuoso     - vortice de feedback con giro diferencial (mas rapido al centro)
                              que traga brazos de puntos dorados/plata y los enrosca en espiral.
  8. Lazo de Tres y Seis    - espirografo (hipotrocoide) que pasa de 3 a 6 lobulos con el compas,
                              con eco de video espejado.

Aspecto (como en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un
circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Mariachi")
GENERO = "Mariachi"
DOSPI = 6.2832


def ritmo(kb=0.85, km=0.86, kt=0.76, refr=0.18, umbral=1.22):
    """Bloque per_frame comun (mariachi: caidas algo largas, majestuosas).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida
    normalizada por fps), q6 contador de golpes (0..239), q7 envolvente del ultimo golpe,
    q10 sentido de la sesquialtera (suavizado, -1..1), q12 lobulos (6 en 6/8, 3 en 3/4),
    q14 arranque (golpe fuerte, caida lenta), q8/q9 aspecto de figuras, q19 aspecto de olas,
    q18 factor de ancho. Variables: dt (60/fps), golpe, tg, sent.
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
    fuerte = golpe*above(bass, max(1.45, bass_att*1.4));
    va = if(fuerte, 1, va*pow(0.95, dt));
    compas = cuenta % 12;
    objetivo = if(below(compas, 5.5), 1 - 2*(int(compas/3) % 2), 1 - 2*(int((compas - 6)/2) % 2));
    sent = sent + (objetivo - sent)*min(0.12*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = sent;
    q12 = if(below(compas, 5.5), 6, 3);
    q14 = va;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def rampa(l="l"):
    """HLSL: col = rampa negro -> carmesi -> oro -> plata segun la intensidad {l}."""
    return f"""    float3 col = float3(0.72, 0.02, 0.07)*saturate({l}*2.6);
    col = lerp(col, float3(1.0, 0.70, 0.20), saturate({l}*2.6 - 1.0));
    col = lerp(col, float3(0.86, 0.90, 0.98), saturate({l}*2.6 - 1.9)*0.85);
"""


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def caleido_sesquialtera():
    """Caleidoscopio de 6 pliegues sobre un feedback liquido: dos lissajous (plata y carmesi)
    siembran luz, un remolino per_pixel la arrastra y el comp la dobla en abanico."""
    p = nuevo("Caleido Sesquialtera")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt*q10;
    {acota("fa", DOSPI*10)}
    fl = fl + (0.008 + 0.02*q1)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fa; q5 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.02 + 0.03*q2)*q10*(1 - rad);
    zoom = 1.012 + 0.05*q1 + 0.04*q14 - 0.02*rad;
    dx = 0.003*sin(y*40 + time*31)*q2;
    """
    curva = """
    t = sample*6.2832;
    tr = 0.006*(0.2 + q2)*sin(t*60 + time*29);
    rr = 0.18 + 0.08*q1 + 0.03*value1;
    x = 0.5 + (rr*sin(t*{a} + q5) + tr)*q19*1.4;
    y = 0.5 + (rr*cos(t*{b} - q5*0.8) + tr)*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.55 + 0.35*q1;
    """
    p.olas.append(Ola(samples=400, grueso=False, aditiva=True, smoothing=0.2,
                      por_punto=curva.format(a="2", b="3", r="0.85", g="0.88", bb="0.95")))
    p.olas.append(Ola(samples=400, grueso=False, aditiva=True, smoothing=0.2,
                      por_punto=curva.format(a="3", b="1", r="0.9", g="0.05", bb="0.12")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.9, 0.89) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float s = 1.0472;
    a = a - s*floor(a/s);
    a = abs(a - s*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*0.8 + GetBlur1(m)*0.3;
    float l = dot(c, float3(0.45, 0.35, 0.2));
""" + rampa() + """    c = col + c*float3(0.25, 0.25, 0.3)*(0.5 + q3);
""" + final(1.0, 0.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def espiral_carmesi():
    """Tunel en espiral logaritmica calculado en el comp: tres brazos carmesi con crestas doradas
    que se hunden hacia el centro; el sentido de avance sigue el compas y el bajo lo empuja."""
    p = nuevo("Espiral Carmesi")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.08*q1 + 0.1*q14)*dt;
    {acota("fa", DOSPI*20)}
    gi = gi + (0.004 + 0.02*q2)*dt*q10;
    {acota("gi", DOSPI*10)}
    q4 = fa; q5 = gi;
    zoom = 0.97; rot = 0;
    """
    # chispas plateadas de las trompetas: puntos que el zoom hacia dentro arrastra al centro
    p.olas.append(Ola(samples=160, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.85; g = 0.9; b = 1; a = min(q3*1.2, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float lr = log(r);
    float v = sin(a*3.0 + lr*5.0 + q5*3.0 - q4*1.5);
    float brazo = pow(saturate(v*0.5 + 0.5), 3.0);
    float cresta = pow(saturate(v), 24.0);
    float anillo = pow(abs(sin(lr*9.0 - q4*2.0)), 18.0);
    float prof = saturate(r*3.0);
    float3 c = float3(0.65, 0.02, 0.07)*brazo*(0.6 + 0.5*q1);
    c += float3(1.0, 0.7, 0.2)*cresta*(0.5 + 0.8*q2);
    c += float3(0.8, 0.85, 0.95)*anillo*brazo*(0.15 + 0.6*q3);
    c *= prof;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def harmonografo_de_plata():
    """Harmonografo: dos pendulos amortiguados por eje dibujan curvas plateadas y doradas que se
    enroscan; el rasgueo (medios) las hace vibrar finito y las estelas se enfrian a carmesi."""
    p = nuevo("Harmonografo de Plata")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.025*q2)*dt*q10;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.003 + 0.01*q1)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.008 + 0.035*q1 + 0.03*q14;
    rot = 0.004*q10;
    """
    curva = """
    t = sample*6.2832*{v};
    am = exp(-sample*{k});
    tr = 0.005*(0.15 + q2)*sin(sample*420 + time*33);
    px = (sin(t*{f1} + q4)*0.6 + sin(t*{f2} - q5*1.3)*0.4)*am;
    py = (sin(t*{f3} + q5)*0.6 + sin(t*{f4} + q4*0.7)*0.4)*am;
    s = 0.36 + 0.06*q1;
    x = 0.5 + (px*s*q18*1.25 + tr)*q19;
    y = 0.5 + (py*s + tr)*q19;
    r = {r}; g = {g}; b = {b}; a = (0.35 + 0.4*q1 + 0.3*q3)*(0.4 + 0.6*am);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(v="6", k="1.6", f1="2.01", f2="3.0", f3="3.02",
                                             f4="2.0", r="0.85", g="0.9", b="1")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(v="5", k="1.2", f1="1.0", f2="2.99", f3="2.0",
                                             f4="1.01", r="1", g="0.72", b="0.22")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.86, 0.84) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*float3(0.4, 0.12, 0.14) + GetBlur2(uv)*float3(0.15, 0.01, 0.02);
""" + final(1.2, 0.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def interferencia_de_plata():
    """Moire de dos fuentes de anillos finos que orbitan en sentidos opuestos; donde coinciden
    brilla plata/oro y donde se cancelan aparecen franjas carmesi sobre negro."""
    p = nuevo("Interferencia de Plata")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.03 + 0.12*q1 + 0.15*q14)*dt;
    {acota("fa", DOSPI*20)}
    orb = orb + (0.003 + 0.012*q2)*dt*q10;
    {acota("orb", DOSPI)}
    q4 = fa;
    q15 = 0.28*cos(orb); q16 = 0.16*sin(orb*2);
    q17 = 0.004*q2*sin(time*41);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*q1 + 0.03*value1;
    x = 0.5 + rr*cos(t)*q19*1.6;
    y = 0.5 + rr*sin(t)*q19*1.6;
    r = 1; g = 0.75; b = 0.3; a = 0.85;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 p1 = d - float2(q15, q16);
    float2 p2 = d + float2(q15, q16);
    float r1 = length(p1) + q17;
    float r2 = length(p2) - q17;
    float w1 = sin(r1*70.0 - q4*2.0);
    float w2 = sin(r2*70.0 - q4*2.0);
    float m = w1*w2;
    float suma = saturate(m);
    float resta = saturate(-m);
    float env = 0.5 + 0.5*sin(length(d)*6.0 - q4*0.5);
    float3 c = float3(0.85, 0.88, 0.95)*pow(suma, 3.0)*(0.5 + 0.4*q3);
    c += float3(1.0, 0.68, 0.2)*pow(suma, 1.5)*env*(0.6 + 0.4*q1);
    c += float3(0.6, 0.02, 0.06)*resta*(1.0 - env)*1.0;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.8) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def marmol_carmesi():
    """Plasma con el dominio deformado dos veces: vetas finas de oro y plata que serpentean sobre
    carmesi oscuro; el rasgueo hace temblar las vetas y el bajo las ilumina."""
    p = nuevo("Marmol Carmesi")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2 + 0.03*q14)*dt;
    {acota("fa", DOSPI*20)}
    gi = gi + 0.002*dt*q10;
    {acota("gi", DOSPI*10)}
    q4 = fa; q5 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.004 + 0.02*q1;
    rot = 0.006*q10;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float cs = cos(q5);
    float sn = sin(q5);
    float2 p = float2(d.x*cs - d.y*sn, d.x*sn + d.y*cs)*3.0;
    p += 0.6*float2(sin(p.y*1.7 + q4), cos(p.x*1.3 - q4*0.8));
    p += 0.35*float2(sin(p.y*3.1 - q4*1.2), cos(p.x*2.7 + q4));
    p.x += 0.025*(0.2 + q2)*sin(p.y*45.0 + time*30.0);
    float v = sin(p.x*2.0 + sin(p.y*1.5 + q4));
    float veta = pow(saturate(1.0 - abs(v)), 14.0);
    float veta2 = pow(saturate(1.0 - abs(sin(p.y*3.0 + v*2.0))), 30.0);
    float3 c = float3(0.32, 0.01, 0.04)*(0.6 + 0.4*sin(p.x + p.y));
    c += float3(1.0, 0.7, 0.22)*veta*(0.45 + 0.6*q1 + 0.4*q14);
    c += float3(0.8, 0.85, 0.95)*veta2*(0.15 + 0.7*q3);
    c += tex2D(sampler_main, uv).xyz*0.45;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def arranque_dorado():
    """Rafagas radiales: en cada golpe sale un anillo de chispas doradas y en los agudos otro de
    chispas plateadas; un remolino de feedback (sentido segun el compas) curva sus estelas."""
    p = nuevo("Arranque Dorado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.03*q2)*dt*q10;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q11 = 1 - q7;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.012 + 0.09*q1 + 0.05*q14;
    rot = (0.012 + 0.03*q2 + 0.06*q1)*q10*(1.0 - rad);
    """
    p.figuras.append(Figura(lados=6, instancias=48, rad=0.01, aditiva=True, a=1.0, a2=0.0,
                            r=1.0, g=0.75, b=0.25, r2=0.8, g2=0.05, b2=0.1, por_cuadro="""
    an = instance/num_inst*6.2832 + q4 + 0.4*sin(instance*5.7 + int(q6));
    rr = (0.05 + 0.55*q11)*(0.55 + 0.45*abs(sin(instance*12.99 + int(q6)*7.3))) + 0.04*sin(instance*3 + q4*4);
    x = 0.5 + rr*cos(an)*q8*q18;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.012 + 0.02*q7 + 0.012*q14;
    a = 0.45 + 0.55*q7;
    a2 = 0;
    """))
    p.figuras.append(Figura(lados=4, instancias=24, rad=0.006, aditiva=True, a=1.0,
                            r=0.85, g=0.9, b=1.0, r2=0.5, g2=0.5, b2=0.6, por_cuadro="""
    an = instance/num_inst*6.2832 - q4*1.5 + 0.13;
    rr = 0.12 + 0.35*(1 - q3) + 0.03*sin(instance*7 + time*20)*q2;
    x = 0.5 + rr*cos(an)*q8*q18;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.004 + 0.01*q3;
    a = min(q3*1.4, 1);
    a2 = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.9, 0.9) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.6 + GetBlur2(uv)*float3(0.4, 0.05, 0.06);
""" + final(1.5, 0.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def vortice_majestuoso():
    """Vortice amplio de feedback con giro diferencial: brazos de puntos dorados y plata en la
    orilla son tragados hacia el centro y enroscados en espiral; el bajo acelera la succion y
    la sesquialtera cambia el sentido en que giran las semillas."""
    p = nuevo("Vortice Majestuoso")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.99 - 0.03*q1 - 0.015*q14;
    rot = (0.04 + 0.03*q2 + 0.01*q10)*(0.2 + 0.12/(rad + 0.05));
    """
    anillo = """
    k = int(sample*{n});
    u = sample*{n} - k;
    an = k*6.2832/{n} + q4*{s}*0.5 + 0.004*(0.2 + q2)*sin(u*90 + time*30);
    rr = 0.30 + u*(0.22 + 0.06*q1) + 0.03*value1;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    k = below(u, 0.97)*(0.4 + 0.6*u);
    r = {r}*k; g = {g}*k; b = {b}*k; a = 0.35 + 0.5*q1;
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, puntos=True, smoothing=0.0,
                      por_punto=anillo.format(s="1", n="3", r="1", g="0.72", b="0.22")))
    p.olas.append(Ola(samples=360, aditiva=True, grueso=False, puntos=True, smoothing=0.0,
                      por_punto=anillo.format(s="-0.6", n="5", r="0.85", g="0.88", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.993, 0.96, 0.96) - 0.003;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.5, 0.05, 0.08);
    float l = dot(c, float3(0.4, 0.4, 0.2));
""" + rampa() + """    c = lerp(c, col, 0.5)*saturate(length(d)*8.0);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def lazo_de_tres_y_seis():
    """Espirografo (hipotrocoide) que cambia suave de 3 lobulos (3/4) a 6 (6/8) con el compas;
    un trazo plateado y uno carmesi en contrafase, con eco de video espejado y estela que gira."""
    p = nuevo("Lazo de Tres y Seis")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    nk = nk + (q12 - nk)*min(0.05*dt, 1);
    q11 = nk;
    fa = fa + (0.008 + 0.04*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    vr = max(vr*pow(0.6, dt), min(eb*2.5, 1.2));
    q13 = vr;
    zoom = 1.0 + 0.08*q13 + 0.03*q14;
    rot = 0.006*q10;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*{v};
    kk = q11 + {dk};
    dd = 0.9 + 0.25*sin(q4*0.4) + 0.2*q1;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.36 + 0.1*q1 + 0.06*q14)/(1 + dd);
    tr = 0.004*(0.05 + q2)*sin(sample*500 + time*31);
    x = 0.5 + (px*sc*q18*1.5 + tr)*q19;
    y = 0.5 + (py*sc + tr)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.4 + 0.5*min(q1, 1) + 0.15*q3;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="1", dk="-1", s="1", r="0.85", g="0.9", b="1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="2", dk="-0.5", s="-1", r="0.95", g="0.05", b="0.12")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.9, 0.87) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.35, 0.15) + GetBlur3(uv)*float3(0.3, 0.02, 0.04);
    c *= 0.6 + 0.8*min(q13, 1.0);
""" + final(1.4, 0.3) + "\n}"
    return p


PRESETS = [caleido_sesquialtera, espiral_carmesi, harmonografo_de_plata, interferencia_de_plata,
           marmol_carmesi, arranque_dorado, vortice_majestuoso, lazo_de_tres_y_seis]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
