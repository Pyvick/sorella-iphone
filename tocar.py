#!/usr/bin/env python3
"""Usa la web en el Safari de un iPhone simulado como la usaría una persona. Mira la pantalla, lee lo que dice, toca ahí y vuelve a mirar.
No usa el robot de Safari, porque en iOS 26.5 deja el dedo apoyado y el teléfono lo toma como un toque largo. Los toques son de AXe (github.com/cameroncooke/AXe).
No manda ningún formulario. La web se mira en pages.dev, que no suma visitas, y las pantallas finales salen de una copia que se sirve en esta misma máquina."""
import difflib, glob, http.server, json, os, re, shutil, socketserver, subprocess as sp, sys, threading, time

WEB = os.environ.get('WEB', 'https://trainwithsorella.pages.dev').rstrip('/')
EQUIPO, OUT = os.environ.get('EQUIPO', 'iPhone 17 Pro'), os.environ.get('SALIDA', 'salida')
LEER, PUERTO, E = os.environ.get('LEER', '/tmp/leer'), int(os.environ.get('PUERTO', 8765)), 3  # los tres equipos dibujan a 3 por punto
os.makedirs(OUT, exist_ok=True); T0 = time.time(); DIARIO = open(f'{OUT}/diario.txt', 'w')
info = {'web': WEB, 'equipo': EQUIPO, 'pasos': {}, 'fallas': [], 'repetidos': [], 'negro': {}, 'cargas': {}, 'teclado': {}, 'compartir': {}, 'toques': 0}
U = ''; AN, AL = 402, 874; ULT = []; GANA = [1.5]; DURA = ['0.9', '0.5']  # cuánto se mueve la página por cada punto que recorre el dedo

def dice(*a):
    t = f'{time.time() - T0:6.0f}  ' + ' '.join(str(x) for x in a); print(t, flush=True); DIARIO.write(t + '\n'); DIARIO.flush()
def sh(*a, t=240):
    r = sp.run(a, capture_output=True, text=True, timeout=t)
    if r.returncode: raise RuntimeError(' '.join(os.path.basename(x) for x in a[:4]) + ': ' + (r.stderr or r.stdout)[-700:])
    return r.stdout
sim = lambda *a, **k: sh('xcrun', 'simctl', *a, **k)
AXE = shutil.which('axe') or next((f for f in glob.glob('/tmp/axe/**/axe', recursive=True) if os.access(f, os.X_OK) and os.path.isfile(f)), 'axe')
def axe(*a, t=90):
    """Le pide algo a AXe. Cuando un gesto se corta, AXe se bloquea hasta que alguien mire la pantalla y borre un aviso, y eso es lo que se hace acá"""
    try: return sh(AXE, *a, '--udid', U, t=t)
    except Exception as e:
        for f in re.findall(r'/\S+quarantine\.json', str(e)) or glob.glob(os.path.join(os.environ.get('TMPDIR', '/tmp'), 'axe-hid-*', '*quarantine.json')):
            if os.path.exists(f):
                os.remove(f); info['desbloqueos'] = info.get('desbloqueos', 0) + 1; dice('AXe estaba bloqueado, se borró el aviso')
                try: sh(AXE, 'touch', '-x', str(round(AN - 9)), '-y', str(round(AL * .5)), '--up', '--udid', U, t=60)  # por si quedó un dedo apoyado
                except Exception as x: dice('levantar el dedo', str(x)[:120])
        raise

# ---------- mirar ----------
def clave(t):
    """El texto sin signos. La l, la i y el 1 valen lo mismo, y la o y el 0 también, porque al leer una captura se confunden. A veces también lee letras rusas"""
    t = re.sub(r'[^a-z0-9$ ]', ' ', t.lower().translate(str.maketrans('аеосрхукмнтвг', 'aeocpxykmhtbr', '’\''))); return re.sub(r'\s+', ' ', t).strip().translate(str.maketrans('l10', 'iio'))

def esta(frase, k):
    """Si la frase está en ese texto, aunque al leer la captura se haya confundido alguna letra"""
    f = clave(frase); n = len(f)
    return f in k or (n > 9 and any(difflib.SequenceMatcher(None, f, k[i:i + n], False).ratio() > .87 for i in range(max(1, len(k) - n + 1))))

def ve(nombre=None):
    """Saca una captura y la lee. Cada texto trae su centro en puntos y cuánto mora tiene alrededor"""
    global AN, AL, ULT
    f = f'{OUT}/{nombre}.jpg' if nombre else '/tmp/ve.jpg'
    sim('io', U, 'screenshot', '--type=jpeg', f, t=120)
    for k in range(3):
        try: r = sp.run([LEER, f], capture_output=True, text=True, timeout=240); break
        except sp.TimeoutExpired:
            if k == 2: raise
            dice('leer la captura tardó de más, va de nuevo')
    try: d = json.loads(r.stdout)
    except ValueError: raise RuntimeError('leer: ' + (r.stderr or r.stdout)[-300:])
    if d.get('error'): info['lector'] = d['error'][:300]
    AN, AL = d['w'] / E, d['h'] / E
    if nombre: info['negro'][nombre] = round(d['negro'], 3)
    ve.negro = d['negro']
    L = [{'t': o['t'], 'k': clave(o['t']), 'x': o['x'] / E, 'y': o['y'] / E, 'w': o['w'] / E, 'h': o['h'] / E, 'm': o['m']} for o in d['textos']]
    ULT = sorted(L, key=lambda o: (round(o['y'] / 8), o['x'])); return ULT
lee = lambda L: ' | '.join(o['t'] for o in L)

def espera(texto, t=60, nombre=None):
    """Mira cada tanto hasta que aparece ese texto, aunque esté partido en dos renglones"""
    i = time.time()
    while True:
        L = ve(nombre)
        if any(esta(texto, o['k']) for o in L) or clave(texto) in ' '.join(o['k'] for o in L): return L
        if time.time() - i > t: raise RuntimeError(f'no apareció "{texto}". Se leía: {lee(L)[:400]}')
        time.sleep(1.5)

def abre(ruta, texto, nombre=None, t=120):
    """Abre la dirección como si tocara un link de afuera y espera a que se vea"""
    u = ruta if ruta.startswith('http') else WEB + ruta; i = time.time()
    for k in range(3):
        try: sim('openurl', U, u, t=150); break
        except Exception:
            if k == 2: raise
            time.sleep(8)
    time.sleep(2); L = espera(texto, t, nombre); info['cargas'][ruta.split('?')[0].replace(f'http://localhost:{PUERTO}', 'copia ')] = round(time.time() - i); return L

# ---------- tocar ----------
ARRIBA, ABAJO = 120, 130  # lo que tapan la hora y la barra de la web arriba, y la barra de Safari abajo
def toca(x, y, que):
    """Un toque de verdad. Nunca sobre el botón que manda el formulario, porque esta prueba no manda nada"""
    if any(re.search('submit|send my|get my|finish', o['k']) and abs(o['y'] - y) < 34 and abs(o['x'] - x) < o['w'] / 2 + 44 for o in ULT): raise RuntimeError(f'ahí está el botón que manda y no se toca ({que})')
    dice('toca', que, 'en', round(x), round(y)); info['toques'] += 1
    try: axe('tap', '-x', str(round(x)), '-y', str(round(y))); time.sleep(.6); return True
    except Exception as e: info['toques cortados'] = info.get('toques cortados', 0) + 1; dice('el toque se cortó', str(e)[:170])

def desliza(n):
    """Desliza por el borde derecho, donde no hay nada para tocar. En una Mac lenta AXe a veces corta el gesto a la mitad, y la página igual se mueve un poco"""
    x = str(round(AN - 9)); c = AL * .5
    try: axe('swipe', '--start-x', x, '--start-y', str(round(c + n / 2)), '--end-x', x, '--end-y', str(round(c - n / 2)), '--duration', DURA[0]); return True
    except Exception as e: DURA.reverse(); info['gestos cortados'] = info.get('gestos cortados', 0) + 1; dice('el gesto se cortó', str(e)[:170])

def corre(d):
    """Baja la página unos d puntos y mide cuánto se movió de verdad, para acertar en la próxima"""
    antes = {o['k']: o['y'] for o in ULT if len(o['k']) > 6}
    for i in range(6):
        n = max(-AL * .45, min(AL * .45, d / GANA[0])); n = n if abs(n) > 24 else (24 if d >= 0 else -24); entero = desliza(n); time.sleep(1.5)
        fue = sorted(antes[o['k']] - o['y'] for o in ve() if o['k'] in antes); fue = fue[len(fue) // 2] if fue else None
        if entero or fue is None or abs(fue) > 4: break
        fue = None  # se cortó sin mover nada, así que va de nuevo
    if entero and fue is not None and abs(n) > 60 and fue / n > .2: GANA[0] = max(.5, min(3, fue / n))
    dice('desliza', round(n), 'y se movió', fue if fue is None else round(fue)); return fue

def busca(cual, que, aire=0):
    """Desliza hasta que lo que devuelve cual(textos) queda a la vista y se puede tocar. Primero hacia abajo, y si se termina la página, hacia arriba"""
    baja = True
    for i in range(20):
        L = ULT if i else ve(); o = cual(L)
        if o and ARRIBA < o['y'] < AL - ABAJO - aire: return o
        fue = corre(o['y'] - (ARRIBA + 40 if aire else AL * .42) if o else AL * (.33 if baja else -.4))
        if not o and ((baja and i > 6) or (fue is not None and abs(fue) < 4)): baja = not baja
    raise RuntimeError(f'no se llegó a "{que}". Se leía: {lee(L)[:400]}')

es = lambda o, t: o['k'] == clave(t) or o['k'].startswith(clave(t) + ' ')
def linea(preg): return lambda L: next((o for o in L if esta(preg, o['k'])), None)
def boton(texto, ultimo=False):
    def f(L): a = [o for o in L if es(o, texto)]; return (a[-1] if ultimo else a[0]) if a else None
    return busca(f, texto)
def respuesta(preg, resp):
    """La primera respuesta con ese texto que está abajo de su pregunta"""
    def f(L):
        q = linea(preg)(L); return q and next((o for o in L if o['k'] == clave(resp) and o['y'] > q['y'] + 8), None)
    return busca(f, f'{preg} > {resp}')

MARCA = 1200  # píxeles color mora alrededor del texto. Sin elegir hay casi ninguno y el borde de una elegida pasa los 2000
def elige(preg, resp):
    """Toca una respuesta y comprueba que quede marcada, con el borde mora. No la vuelve a tocar si ya lo está, porque se desmarcaría"""
    for i in range(3):
        o = respuesta(preg, resp)
        if o['m'] > MARCA:
            if i: info['repetidos'].append(f'{preg} > {resp}, {i + 1} vueltas')
            return
        toca(o['x'], o['y'], f'{resp} ({preg})')
        for k in range(3):
            time.sleep(.8)
            if any(x['k'] == clave(resp) and abs(x['y'] - o['y']) < 30 and x['m'] > MARCA for x in ve()):
                if i: info['repetidos'].append(f'{preg} > {resp}, {i + 1} toques')
                return
    raise RuntimeError(f'"{resp}" en "{preg}" no quedó marcada después de tres toques')

def pasa(texto, sigue, nombre, mas=()):
    """Toca un botón y comprueba que aparezca lo que sigue. Si la pantalla nueva queda más arriba de lo que se ve, lo anota y la busca"""
    for i in range(3):
        o = boton(texto, texto == 'Apply'); llego = toca(o['x'], o['y'], texto); t = time.time()
        while time.time() - t < (70 if llego else 15):
            L = ve(nombre); hay = any(esta(sigue, x['k']) for x in L) or clave(sigue) in ' '.join(x['k'] for x in L)
            if hay or any(esta(m, x['k']) for m in mas for x in L):
                if i: info['repetidos'].append(f'{texto}, {i + 1} toques')
                info.setdefault('arranca arriba', {})[nombre] = hay; return L
            time.sleep(1.5)
    raise RuntimeError(f'se tocó {texto} tres veces y no apareció "{sigue}". Se leía: {lee(ULT)[:400]}')

def teclado(L):
    """El teclado está abierto si abajo se leen filas de letras o de números sueltos"""
    a = [o['k'].replace(' ', '') for o in L if o['y'] > AL * .55]
    return any(x in t for t in a for x in ('qwe', 'wert', 'asdf', 'sdfg', 'zxcv', 'xcvb', 'def', 'pqrs', 'wxyz')) or sum(len(t) <= 2 for t in a) >= 8
def campo(preg):
    """El campo está abajo del último renglón de la pregunta y su aclaración"""
    def f(L):
        q = linea(preg)(L)
        if not q: return None
        izq = q['x'] - q['w'] / 2; y = q['y']
        for o in sorted(L, key=lambda o: o['y']):
            if y + 8 < o['y'] < y + 40 and abs(o['x'] - o['w'] / 2 - izq) < 14: y = o['y']
        return {**q, 'x': izq + 60, 'y': y + 41}
    return f
def escribe(preg, valor, nombre, aire=60):
    """Toca el campo, mira el teclado, se fija si la página se agrandó, escribe y cierra el teclado tocando afuera"""
    d = info['teclado'][nombre] = {}; escrito = False
    for i in range(3):
        busca(linea(preg), preg, aire=aire); L = ULT; q = linea(preg)(L); c = campo(preg)(L); toca(c['x'], c['y'], f'el campo de {preg}'); time.sleep(2)
        L = ve(f'{nombre} teclado'); a = linea(preg)(L); d['abierto'] = teclado(L)
        d['agranda'] = round(a['w'] / q['w'], 2) if a else 'la pregunta quedó afuera'; d['el campo queda en'] = round(campo(preg)(L)['y']) if a else None
        if not d['abierto'] and i < 1: continue
        try:
            if escrito: axe('key-combo', '--modifiers', '227', '--key', '4'); axe('key', '42')  # borra lo que haya quedado a medias
            escrito = True; axe('type', valor)
        except Exception as e: dice('se cortó al escribir', str(e)[:170])
        time.sleep(1.5); L = ve(f'{nombre} escrito')
        if any(clave(valor) == o['k'] for o in L): break
        if i == 2: info['fallas'].append(f'{nombre}: escribió "{valor}" y no se lee. Se leía: {lee(L)[:300]}')
    if i: info['repetidos'].append(f'el campo de {preg}, {i + 1} toques')
    toca(AN - 7, AL * .3, 'afuera, para cerrar el teclado'); time.sleep(1.2)
    if teclado(ve()):
        d['cierra'] = 'tocando el borde no'; a = linea(preg)(ULT)
        if a: toca(a['x'], a['y'], 'la pregunta, para cerrar el teclado'); time.sleep(1.2); d['cierra'] += ', tocando la pregunta ' + ('no' if teclado(ve()) else 'sí')
    else: d['cierra'] = 'tocando el borde'

# ---------- la copia con las pantallas finales ----------
c = lambda t, v: {'title': t, 'answer': {'value': v}}
FIN = {'6DxW1Y': [c('Where do you study?', 'FIU'), c('Are you 18 or older?', 'Yes'), c('Are you authorized to work in the US?', 'Yes'), c('First and last name', 'Ana Prueba'),
                  c('How should we reach you?', 'Instagram'), c('Your Instagram username', '@ana.prueba'), c('Who would you tell first?', 'My roommate and my dance team'), c('Would you make videos too?', 'Maybe later')],
       '7XZa90': [c('Would you be interested?', 'Yes'), c('Where do you study?', 'FIU'), c('Are you a woman 18 or older?', 'Yes'), c('If it cost about $59 a month, would you join?', 'Yes'),
                  c('Want us to message you if a gym says yes?', 'Yes, on Instagram'), c('First and last name', 'Sol Prueba')]}
class Copia(http.server.BaseHTTPRequestHandler):
    """Trae cada archivo de la web y, si la dirección lo pide, le avisa a la página que el formulario se mandó, sin mandarlo"""
    def log_message(self, *a): pass
    def do_GET(self):
        m = re.search(r'final=(\w+)', self.path); f = f'/tmp/copia{threading.get_ident()}'
        tipo = sp.run(['curl', '-sL', '--max-time', '40', '-o', f, '-w', '%{content_type}', WEB + re.sub(r'[?&]final=\w+', '', self.path)], capture_output=True, text=True).stdout or 'text/plain'
        b = open(f, 'rb').read() if os.path.exists(f) else b''
        if m and 'html' in tipo:
            d = json.dumps(json.dumps({'event': 'Tally.FormSubmitted', 'payload': {'id': 'prueba', 'respondentId': 'prueba', 'formId': m[1], 'fields': FIN[m[1]]}}))
            b = b.replace(b'</body>', f"<script>addEventListener('load',()=>setTimeout(()=>dispatchEvent(new MessageEvent('message',{{origin:'https://tally.so',data:{d}}})),2500))</script></body>".encode())
        self.send_response(200); self.send_header('Content-Type', tipo); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
class Servidor(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True

# ---------- los recorridos ----------
def paso(n, f):
    dice('==', n)
    try: sim('terminate', U, 'com.apple.mobilesafari', t=60); time.sleep(3)  # cierra Safari para que la Mac no se quede sin memoria
    except Exception as e: dice('Safari no estaba abierto', str(e)[:80])
    try: f(); info['pasos'][n] = True
    except Exception as e:
        info['pasos'][n] = False; info['fallas'].append(f'{n}: {type(e).__name__} {e}'[:700]); dice('FALLA', info['fallas'][-1])
        try: ve(f'falla {n}')
        except Exception as x: dice('sin captura', x)

def toque_simple():
    abre('/', 'between classes', '1 portada'); pasa('Become an ambassador', 'founder of Sorella', '2 embajadoras')

def encuesta():
    abre('/s/ana-prue', 'Would you be interested', '3 encuesta')
    elige('Would you be interested', 'Yes'); elige('Where do you study', 'FIU'); elige('Are you a woman', 'Yes'); ve('4 encuesta contestada')
    pasa('Next', 'When could you usually go', '5 encuesta segunda', ('None of these', 'What zip code')); elige('When could you', 'Midday (11 to 2)'); elige('When could you', 'Afternoons (2 to 5)')
    escribe('What zip code', '33174', '6 zip', 180); elige('If it cost about', 'Maybe'); ve('7 encuesta segunda contestada')
    pasa('Next', 'Want us to message', '8 encuesta tercera', ('just count my answers', 'Yes, by email')); elige('Want us to message', 'No, just count my answers'); ve('9 encuesta lista para mandar')

def postulacion():
    abre('/ambassadors', 'founder of Sorella'); pasa('Apply', 'Where do you study', '10 postulacion')
    elige('Where do you study', 'FIU'); elige('Are you 18', 'Yes'); elige('Are you authorized', 'Yes'); pasa('Next', 'First and last name', '11 postulacion segunda', ('How should we reach', 'only use it for this'))
    escribe('First and last name', 'Ana Prueba', '12 nombre'); elige('How should we', 'Instagram'); escribe('Your Instagram username', 'ana.prueba', '13 usuario')
    pasa('Next', 'Who would you tell first', '14 postulacion tercera', ('Would you make videos', 'Maybe later')); escribe('Who would you tell first', 'My roommate', '15 a quien', 180); elige('Would you make', 'Yes'); espera('Got one we can see', 20); ve('16 postulacion lista para mandar')

MENU = [clave(x) for x in ('Copy', 'Messages', 'AirDrop', 'Reminders', 'Mail', 'Save to Files', 'Notes', 'Add to', 'Options', 'News', 'More', 'Edit Actions', 'View More')]
def abre_menu(boton_, n):
    o = boton(boton_); toca(o['x'], o['y'], boton_); i = time.time()
    while True:
        time.sleep(2); L = ve(f'{n} menu de compartir')
        if sum(any(m == o['k'] or o['k'].startswith(m + ' ') for o in L) for m in MENU) >= 2: return L
        if time.time() - i > 40: raise RuntimeError(f'no se abrió el menú de compartir. Se leía: {lee(L)[:400]}')
def comparte(ruta, texto, boton_, link, n):
    abre(f'http://localhost:{PUERTO}{ruta}', texto, f'{n} final'); L = abre_menu(boton_, n); d = info['compartir'][n] = {'menú': lee(L)[:500]}
    a = [o for o in L if o['k'] == 'copy']
    if not a: raise RuntimeError(f'el menú se abrió sin Copy. Se leía: {lee(L)[-300:]}')
    toca(a[0]['x'], a[0]['y'] - 40, 'Copy en el menú'); time.sleep(3); d['copiado'] = sim('pbpaste', U, t=60)[:600]; d['trae el link'] = link in d['copiado']; d['después'] = lee(ve(f'{n} después de copiar'))[:300]

def cargas():
    """Abre la encuesta varias veces y mira si en algún momento queda una parte en negro"""
    for v in range(1, 3):
        sim('openurl', U, f'{WEB}/survey?v={v}', t=150); r = []; i = time.time()
        while time.time() - i < 60:
            time.sleep(1); L = ve(); r.append(f'{time.time() - i:.0f}s {ve.negro:.2f}')
            if ve.negro > .03: shutil.copy('/tmp/ve.jpg', f'{OUT}/negro {v} a los {time.time() - i:.0f}.jpg')
            if linea('Would you be interested')(L) and linea('near campus')(L) and len(r) > 2: break
        info['negro'][f'carga {v}'] = r

def cierra_carteles():
    """La primera vez Safari puede mostrar una bienvenida o un permiso, que un iPhone usado ya no muestra"""
    for i in range(5):
        a = [o for o in ve(f'0 cartel {i}' if i else '0 primera vez') if o['k'] in [clave(x) for x in ('Continue', 'Not Now', 'Close', 'Got it', 'OK', 'Done', 'Skip', 'Maybe Later')]]
        dice('se lee', lee(ULT)[:300])
        if not a and not any(esta(x, o['k']) for x in ('What’s New', 'Welcome to') for o in ULT): return
        toca(*((a[-1]['x'], a[-1]['y'], a[-1]['t'] + ', un cartel de Safari') if a else (AN / 2, AL * .87, 'abajo, donde va el botón de la bienvenida'))); time.sleep(3)

def prender():
    global U
    rt = [r for r in json.loads(sim('list', 'runtimes', '-j'))['runtimes'] if r['isAvailable'] and '.iOS-' in r['identifier']]
    rt = max(rt, key=lambda r: [int(x) for x in r['version'].split('.')]); ty = {d['name']: d['identifier'] for d in json.loads(sim('list', 'devicetypes', '-j'))['devicetypes']}
    info['ios'] = rt['version']; U = sim('create', 'web', ty[EQUIPO], rt['identifier']).strip()
    sh('defaults', 'write', 'com.apple.iphonesimulator', 'ConnectHardwareKeyboard', '-bool', 'false')
    sim('boot', U); sim('bootstatus', U, '-b', t=900); sh('open', '-a', 'Simulator', '--args', '-CurrentDeviceUDID', U); time.sleep(10)
    sim('status_bar', U, 'override', '--time', '9:41', '--batteryLevel', '100')
    for d in ('com.apple.keyboard.preferences', 'com.apple.Preferences'):  # sin el aviso de escribir deslizando el dedo
        try: sim('spawn', U, 'defaults', 'write', d, 'DidShowContinuousPathIntroduction', '-bool', 'true', t=60)
        except Exception as e: dice(e)
    try: axe('settings', 'set', '--hardware-keyboard', 'off')
    except Exception as e: dice('teclado de la compu', e)

try:
    prender(); dice('prendido', info['ios'], U)
    try: info['axe'] = sh(AXE, '--version', t=60).strip()
    except Exception as e: info['axe'] = str(e)[:300]
    dice('axe', info['axe'])
    for r in ('/', '/privacy'):  # la primera vez Safari tarda en abrir y muestra un cartel propio
        try: sim('openurl', U, WEB + r, t=150)
        except Exception as e: dice(e)
        time.sleep(20)
    cierra_carteles()
    s = Servidor(('127.0.0.1', PUERTO), Copia); threading.Thread(target=s.serve_forever, daemon=True).start()
    paso('la postulación entera, sin mandarla', postulacion)
    paso('la encuesta entera, sin mandarla', encuesta)
    paso('un toque lleva a embajadoras', toque_simple)
    paso('compartir al terminar la postulación', lambda: comparte('/ambassadors?final=6DxW1Y', 'Got it, Ana', 'Share my link', 'trainwithsorella.com/s/ana-prue', '17 candidata'))
    paso('compartir al terminar la encuesta', lambda: comparte('/s/ana-prue?final=7XZa90', 'go with you', 'Send it to her', 'trainwithsorella.com/s/ana-prue/2', '18 encuesta'))
    paso('dos cargas seguidas', cargas)
except Exception as e: info['fallas'].append(f'{type(e).__name__} {e}'[:700]); dice('SE CORTÓ', info['fallas'][-1])
finally:
    info['minutos'] = round((time.time() - T0) / 60, 1); json.dump(info, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(info, ensure_ascii=False, indent=1))
