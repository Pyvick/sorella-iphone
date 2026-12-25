#!/usr/bin/env python3
"""Abre la web en Safari de un iPhone simulado, saca capturas, la toca como un dedo y mide.
No manda ningún formulario y en pages.dev no suma visitas. La pantalla final se muestra avisándole a la página como si se hubiera mandado.
En la prueba del 24/12 los toques no llegaban a la página, porque el robot de Safari no los termina solo. Ahora cada toque se suelta aparte,
se comprueba que haya llegado y queda anotado de qué forma anduvo. "dedo" es un toque de verdad. "script" solo muestra que la página responde."""
import base64, json, os, signal, subprocess as sp, sys, time, urllib.error, urllib.request as red

WEB = os.environ.get('WEB', 'https://trainwithsorella.pages.dev').rstrip('/')
EQUIPO, OUT = os.environ.get('EQUIPO', 'iPhone 17'), os.environ.get('SALIDA', 'salida')
MAC, P = sys.platform == 'darwin', 4455
E = 'element-6066-11e4-a52e-4f735466cecf'
os.makedirs(OUT, exist_ok=True)
info = {'web': WEB, 'equipo': EQUIPO, 'fallas': [], 'toques': {}, 'tardo en verse': {}}; U = S = ''; drv = None

def sh(*a, t=240):
    r = sp.run(a, capture_output=True, text=True, timeout=t)
    if r.returncode: raise RuntimeError(' '.join(a[:4]) + ': ' + (r.stderr or r.stdout)[-300:])
    return r.stdout
sim = lambda *a, **k: sh('xcrun', 'simctl', *a, **k)

def wd(m, ruta, cuerpo=None, t=60):
    q = red.Request(f'http://127.0.0.1:{P}{ruta}', method=m, headers={'Content-Type': 'application/json'},
                    data=None if cuerpo is None else json.dumps(cuerpo).encode())
    try: return json.load(red.urlopen(q, timeout=t))['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:300])
s = lambda m, r, c=None, t=60: wd(m, f'/session/{S}{r}', c, t)
js = lambda c, *a: s('POST', '/execute/sync', {'script': c, 'args': list(a)})
el = lambda css: list(s('POST', '/element', {'using': 'css selector', 'value': css}).values())[0]
marco = lambda css=None: s('POST', '/frame', {'id': {E: el(css)} if css else None})
FORM = '#form iframe'

def ir(r, t=5):
    try: marco()
    except Exception: pass
    s('POST', '/url', {'url': WEB + r}, 90); time.sleep(t)

# ---------- tocar ----------
OYE = """window.__q=arguments[0];try{sessionStorage.removeItem('__bien')}catch(e){}window.__bien='';if(!window.__oye){window.__oye=1;window.__n=0;const g=(k,v)=>{window[k]=v;try{sessionStorage.setItem(k,v)}catch(e){}};let n=0;try{n=+sessionStorage.getItem('__n')||0}catch(e){}window.__n=n;
addEventListener('click',e=>{g('__n',++n);const q=window.__q,p=e.composedPath();if(q&&(p.includes(q)||q.control&&p.includes(q.control)))g('__bien','1');g('__fue',[Math.round(e.clientX),Math.round(e.clientY),e.isTrusted?'de verdad':'de script'].join(' '))},true);
addEventListener('touchstart',e=>{const t=e.touches[0];g('__bajo',Math.round(t.clientX)+' '+Math.round(t.clientY))},{capture:true,passive:true})}
return window.__n"""
LEE = "const g=k=>{try{return sessionStorage.getItem(k)||window[k]}catch(e){return window[k]}};return [+(g('__n')||0),g('__fue')||'',g('__bajo')||'',g('__bien')||'']"
CAJA = "const r=arguments[0].getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,innerHeight]"
corre, nro, suelta, MODOS = [0, 0], 0, True, ['dedo', 'elemento', 'script']

def dedo(x, y):
    """Baja, espera y sube. En iOS 26.5 el toque recién termina cuando se sueltan las acciones"""
    global nro, suelta; nro += 1
    s('POST', '/actions', {'actions': [{'type': 'pointer', 'id': f'dedo{nro}', 'parameters': {'pointerType': 'touch'}, 'actions': [
        {'type': 'pointerMove', 'duration': 0, 'origin': 'viewport', 'x': round(x + corre[0]), 'y': round(y + corre[1])},
        {'type': 'pointerDown', 'button': 0}, {'type': 'pause', 'duration': 40}, {'type': 'pointerUp', 'button': 0}]}]}, 30)
    if suelta:
        try: s('DELETE', '/actions', None, 8)
        except Exception as e:  # si se cuelga, sigue sin soltar. Si además el robot dejó de contestar, no se toca más de esta forma
            suelta = False; info['fallas'].append(f'soltar el dedo: {type(e).__name__} {e}'[:200])
            try: s('POST', '/execute/sync', {'script': 'return 1', 'args': []}, 15)
            except Exception: MODOS.remove('dedo'); raise RuntimeError('timed out, el robot se colgó al soltar el dedo')

def toca(e, nombre, dentro=False):
    """Toca el elemento e. Si está adentro del formulario, calcula el lugar en la página entera. Prueba de tres formas hasta que el toque llegue"""
    x, y, _ = js(CAJA, {E: e}); antes = js(OYE, {E: e})
    if dentro: marco()
    f = js("const r=document.querySelector(arguments[0]).getBoundingClientRect();return [r.left,r.top]", FORM) if dentro else [0, 0]
    d = js("const y=arguments[0],h=innerHeight;if(y<110||y>h-130)scrollBy({top:y-h*.45,behavior:'instant'});return y<110||y>h-130", y + f[1])
    if d: time.sleep(1)
    if dentro: f = js("const r=document.querySelector(arguments[0]).getBoundingClientRect();return [r.left,r.top]", FORM)
    else: x, y, _ = js(CAJA, {E: e})
    def llego(t=3):
        otro = None
        for _ in range(int(t / .3)):
            time.sleep(.3)
            try:
                n, fue, bajo, bien = js(LEE)
                if n > antes and bien: return fue
                if n > antes: otro = fue
            except Exception: pass  # justo cambia de página
        if otro: info['fallas'].append(f'{nombre}, {modo}: tocó otra cosa, en {otro}')
    for modo in list(MODOS):
        fue = None
        try:
            if modo == 'dedo': dedo(x + f[0], y + f[1])
            if dentro: marco(FORM)
            if modo == 'elemento': s('POST', f'/element/{e}/click', {}, 30)
            if modo == 'script': js('arguments[0].click()', {E: e})
            fue = llego()
        except Exception as x_:
            info['fallas'].append(f'{nombre}, {modo}: {type(x_).__name__} {x_}'[:240])
            if 'timed out' in str(x_):  # colgado. La próxima no se prueba más de esta forma
                if modo in MODOS and modo != 'script': MODOS.remove(modo)
                raise
        if fue: info['toques'][nombre] = f'{modo}, cayó en {fue}, pedido en {round(x)} {round(y)}'; return modo
        if dentro and modo != 'script': marco()
    raise RuntimeError('el toque no llegó de ninguna forma')

pulsa = lambda css, n: toca(el(css), n)
def texto(t, n=1):  # toca lo que dice ese texto adentro del formulario
    v = js("return [...document.querySelectorAll('label,button')].filter(e=>e.textContent.trim().replace(/\\s+/g,' ')===arguments[0]&&e.getBoundingClientRect().height>0)", t)
    if len(v) < n: raise RuntimeError(f'no se ve "{t}" número {n}')
    toca(list(v[n - 1].values())[0], f'{t} {n}', True)
VISTOS = "return [...document.querySelectorAll('input:not([type=radio]):not([type=checkbox]):not([type=hidden]),textarea')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height>0)"
def escribe(valor, n=1):  # escribe en el campo a la vista número n. El robot aprieta las teclas pero en iOS las letras no entran, así que las pone el navegador
    e = list(js(VISTOS)[n - 1].values())[0]; toca(e, f'campo {valor}', True)
    if not js("const e=arguments[0];e.focus();document.execCommand('insertText',false,arguments[1]);return e.value", {E: e}, valor): s('POST', f'/element/{e}/value', {'text': valor})

def calibrar():
    """Un toque en un texto cualquiera, para saber si cae donde tiene que caer"""
    global corre
    ir('/privacy', 4); e = el('main h2, main p'); js(OYE, {E: e}); x, y, _ = js(CAJA, {E: e}); dedo(x, y); time.sleep(1.5)
    n, fue, bajo, _ = js(LEE); info['calibracion'] = {'pedido': [round(x), round(y)], 'bajó': bajo, 'click': fue}
    if bajo and (abs(int(bajo.split()[0]) - x) > 6 or abs(int(bajo.split()[1]) - y) > 6): corre = [x - int(bajo.split()[0]), y - int(bajo.split()[1])]; info['calibracion']['se corrige'] = corre

# ---------- mirar ----------
def foto(n):
    f = f'{OUT}/{n}.jpg'
    if MAC: sim('io', U, 'screenshot', '--type=jpeg', f)
    else: open(f, 'wb').write(base64.b64decode(s('GET', '/screenshot')))
    return os.path.getsize(f)

def abre(n, r):
    """Abre la dirección como si tocara un link de afuera y espera a que se vea. Una pantalla en blanco pesa unos 80 KB y una con contenido más de 300"""
    for i in range(3):
        try: sim('openurl', U, WEB + r, t=120); break
        except Exception as e:
            if i == 2: raise
            time.sleep(10)
    t = time.time(); time.sleep(8)
    while foto(n) < 150_000 and time.time() - t < 70: time.sleep(5)
    info['tardo en verse'][n] = round(time.time() - t)

def paso(n, *cosas):
    antes = len(info['fallas'])
    try:
        for c in cosas: c() if callable(c) else time.sleep(c)
    except Exception as e:
        info['fallas'].append(f'{n}: {type(e).__name__} {e}'[:400])
        if S and any(x in str(e) for x in ('invalid session', 'timed out', 'refused', 'no such window')):  # el robot se colgó. Se vuelve a abrir
            try: manejar()
            except Exception as x: info['fallas'].append(f'reabrir: {x}'[:200])
    try: S and marco()
    except Exception: pass
    print(n, info['fallas'][antes:] or 'ok', flush=True)

def prender():
    global U
    rt = [r for r in json.loads(sim('list', 'runtimes', '-j'))['runtimes'] if r['isAvailable'] and '.iOS-' in r['identifier']]
    rt = max(rt, key=lambda r: [int(x) for x in r['version'].split('.')])
    ty = {d['name']: d['identifier'] for d in json.loads(sim('list', 'devicetypes', '-j'))['devicetypes']}
    info['ios'] = rt['version']; info['modelos'] = [n for n in ty if n.startswith('iPhone 1')]
    U = sim('create', 'web', ty[EQUIPO], rt['identifier']).strip()
    sh('defaults', 'write', 'com.apple.iphonesimulator', 'ConnectHardwareKeyboard', '-bool', 'false')
    sim('boot', U); sim('bootstatus', U, '-b', t=900)
    sh('open', '-a', 'Simulator', '--args', '-CurrentDeviceUDID', U); time.sleep(10)
    sim('status_bar', U, 'override', '--time', '9:41', '--batteryLevel', '100')

def manejar():
    global S, drv
    if drv: drv.terminate(); time.sleep(5)
    if MAC: orden, caps = ['safaridriver', '-p', str(P)], {'browserName': 'Safari', 'platformName': 'iOS', 'safari:useSimulator': True, 'safari:deviceUDID': U}
    else: orden, caps = ['chromedriver', f'--port={P}', '--disable-build-check'], json.loads(os.environ['CAPS'])
    for i in range(4):
        drv = sp.Popen(orden, stdout=sp.DEVNULL, stderr=sp.DEVNULL); time.sleep(4)
        try: S = wd('POST', '/session', {'capabilities': {'alwaysMatch': caps}}, 180)['sessionId']; return
        except Exception as e: err = e; drv.terminate(); time.sleep(10)
    raise err

MIDE = """const f=document.querySelector('#form'),r=f&&f.getBoundingClientRect(),W=document.documentElement.clientWidth;
return {ruta:location.pathname+location.search,ancho:innerWidth,alto:innerHeight,visible:Math.round(visualViewport.height),zoom:visualViewport.scale,
sobra:document.documentElement.scrollWidth-W,letra:document.fonts.check('600 20px Poppins'),formulario:r&&[Math.round(r.top),Math.round(r.height)],
seSalen:[...document.querySelectorAll('main *,footer *,header *')].filter(e=>{const b=e.getBoundingClientRect();return b.width&&b.right>W+1&&!e.closest('svg,.light,.bench')}).slice(0,5).map(e=>e.tagName+'.'+e.className),
compartir:!!navigator.share,transicion:'onpagereveal' in window,club:sessionStorage.getItem('club')}"""
mide = lambda n: lambda: info.__setitem__(n, js(MIDE))
def espero(n, c):  # anota si pasó lo que tenía que pasar
    def f():
        v = info.setdefault('tiene que ser true', {})[n] = js('return !!(' + c + ')')
        if not v: info['fallas'].append(n + ': no pasó')
    return f
c = lambda t, v: {'title': t, 'answer': {'value': v}}
FIN = {'6DxW1Y': [c('Where do you study?', 'FIU'), c('Are you 18 or older?', 'Yes'), c('Are you authorized to work in the US?', 'Yes'), c('First and last name', 'Ana Prueba'),
                  c('How should we reach you?', 'Instagram'), c('Your Instagram username', '@ana.prueba'), c('Who would you tell first?', 'My roommate and my dance team'),
                  c('Would you make videos too?', 'Yes'), c('Got one we can see?\n\nOptional. A link or your username is fine.', '@ana.videos')],
       '7XZa90': [c('Would you be interested?', 'Yes'), c('Where do you study?', 'FIU'), c('Are you a woman 18 or older?', 'Yes'), c('If it cost about $59 a month, would you join?', 'Yes'),
                  c('Want us to message you if a gym says yes?', 'Yes, on Instagram'), c('First and last name', 'Sol Prueba')]}
# la que duda del precio termina en otra pantalla
DUDA = [dict(x, answer={'value': 'Maybe'}) if '$59' in x['title'] else x for x in FIN['7XZa90']]
fin = lambda i, f=None: lambda: js("window.dispatchEvent(new MessageEvent('message',{origin:'https://tally.so',data:JSON.stringify({event:'Tally.FormSubmitted',payload:{id:'prueba',respondentId:'prueba',formId:arguments[0],fields:arguments[1]}})}))", i, f or FIN[i])
# el campo donde escribe, para ver si la página se agranda sola. Safari lo hace cuando la letra mide menos de 16 px
CAMPO = "const i=[...document.querySelectorAll('input,textarea')].filter(x=>/text|tel|email/.test(x.type));return i.map(x=>x.type+' '+getComputedStyle(x).fontSize)"
DOS = "[...document.querySelectorAll('*')].some(e=>!e.children.length&&/When could you usually go/.test(e.textContent)&&e.getBoundingClientRect().height>0)"
dentro, afuera = lambda: marco(FORM), lambda: marco()

try:
    if MAC:
        prender()
        for r in ('/', '/privacy'):  # la primera vez Safari tarda en abrir y muestra un cartel propio
            try: sim('openurl', U, WEB + r, t=120)
            except Exception: pass
            time.sleep(25)
        for n, r in (('1-portada', '/'), ('2-embajadoras', '/ambassadors'), ('3-pago', '/ambassadors#pay'), ('4-formulario', '/ambassadors#apply'), ('5-quien', '/ambassadors#who'),
                     ('6-encuesta', '/survey'), ('7-privacidad', '/privacy'), ('8-link-de-club', '/sorella/fiu-rugby')):
            paso(n, lambda: abre(n, r))
        # con el telefono en modo oscuro la pagina tiene que seguir rosa y Safari no tiene que ofrecer oscurecerla
        paso('9 oscuro', lambda: sim('ui', U, 'appearance', 'dark'), 2, lambda: abre('9-oscuro-portada', '/'), lambda: abre('9-oscuro-encuesta', '/survey'))
        paso('9 claro', lambda: sim('ui', U, 'appearance', 'light'), 2)
    manejar()
    paso('a calibrar', calibrar)
    video = [None]
    def grabar(): video[0] = MAC and sp.Popen(['xcrun', 'simctl', 'io', U, 'recordVideo', '--codec=h264', '--force', f'{OUT}/b-transicion.mp4'])
    def cortar(): video[0] and (video[0].send_signal(signal.SIGINT), video[0].wait(60))
    paso('b transicion', lambda: ir('/'), mide('portada'), grabar, 3, lambda: pulsa('.hero a[href="/ambassadors"]', 'Become an ambassador'), 4, espero('pasa a embajadoras', "location.pathname==='/ambassadors'"))
    paso('b cortar', cortar)
    paso('c apply', lambda: ir('/ambassadors'), lambda: pulsa('.hero a[href="#apply"]', 'Apply'), 4, mide('despues de tocar Apply'), lambda: foto('c-despues-de-apply'),
         espero('se ve el formulario', "document.querySelector('#form').getBoundingClientRect().top<innerHeight*.75"))
    paso('d final embajadora', lambda: ir('/ambassadors', 7), fin('6DxW1Y'), 3, mide('final embajadora'), lambda: foto('d-final-embajadora'), espero('final de embajadora', "document.querySelector('.link .url')"))
    paso('f encuesta', lambda: ir('/s/ana-prue', 7), mide('encuesta'), dentro, lambda: info.__setitem__('campos', js(CAMPO)), afuera, fin('7XZa90'), 3, mide('final encuesta'), lambda: foto('f-final-encuesta'),
         espero('el link lleva a la amiga', "document.querySelector('.link .url b').textContent==='trainwithsorella.com/s/ana-prue/2'"), espero('la barra queda en la vuelta que sigue', "location.pathname==='/s/ana-prue/2'"))
    paso('f duda', lambda: ir('/s/ana-prue', 7), fin('7XZa90', DUDA), 3, mide('final de la que duda'), lambda: foto('f-final-duda'), espero('ofrece ser embajadora', "document.querySelector('.done a.btn[href=\"/ambassadors\"]')"))
    paso('g club', lambda: ir('/sorella/fiu-rugby'), mide('club'), espero('queda el club', "sessionStorage.getItem('club')==='fiu-rugby'"))
    paso('h pregunta', lambda: ir('/ambassadors'), lambda: pulsa('details:nth-of-type(4) summary', 'pregunta 4'), 2, lambda: foto('h-pregunta-abierta'), espero('se abre la pregunta', "document.querySelector('details:nth-of-type(4)').open"))
    paso('i encuesta, pantalla 2', lambda: ir('/survey', 7), dentro, lambda: texto('Yes'), lambda: texto('FIU'), lambda: texto('Yes', 2), lambda: foto('i-primera-contestada'), lambda: texto('Next'), 3,
         espero('pasa a la pantalla 2', DOS), afuera, mide('tras tocar Next'), lambda: foto('i-segunda-pagina'))
    paso('i teclado', dentro, lambda: escribe('33174'), 2, lambda: foto('i-teclado'), espero('entra el zip', "[...document.querySelectorAll('input')].some(e=>e.value==='33174')"), afuera, mide('con el teclado'))
    paso('j privacidad y volver', lambda: pulsa('.asking a', 'privacy'), 4, espero('abre privacidad', "location.pathname==='/privacy'"), lambda: foto('j-privacidad'), lambda: pulsa('.vuelve a', 'volver'), 7,
         dentro, lambda: info.__setitem__('al volver sigue en la pagina 2', js('return !!(' + DOS + ')')), afuera, mide('al volver'), lambda: foto('j-al-volver'))
    paso('k postulacion', lambda: ir('/ambassadors', 7), dentro, lambda: texto('FIU'), lambda: texto('Yes'), lambda: texto('Yes', 2), lambda: texto('Next'), 3,
         lambda: escribe('Ana Prueba'), lambda: texto('Instagram'), 1, lambda: escribe('ana.prueba', 2), 1, lambda: foto('k-segunda-pagina'), lambda: texto('Next'), 3, lambda: foto('k-tercera-pagina'),
         lambda: escribe('My roommate and my dance team'), lambda: texto('Yes'), 1, afuera, mide('videos'), lambda: js("scrollBy({top:260,behavior:'instant'})"), 1, lambda: foto('k-videos'))
    # va al final porque el menú del teléfono queda abierto arriba de la página
    paso('z compartir', lambda: ir('/ambassadors', 7), fin('6DxW1Y'), 3, lambda: pulsa('.link .btn.big', 'Share my link'), 4, lambda: foto('z-compartir'), lambda: info.__setitem__('boton de compartir', js("return document.querySelector('.link .btn.big').textContent")))
except Exception as e: info['fallas'].append(f'{type(e).__name__} {e}'[:400])
finally:
    try: S and wd('DELETE', '/session/' + S, None, 20)
    except Exception: pass
    drv and drv.terminate()
    json.dump(info, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False, indent=1))
