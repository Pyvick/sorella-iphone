#!/usr/bin/env python3
"""Abre la web en Safari de un iPhone simulado, saca capturas, graba el paso de una página a otra y mide.
No manda ningún formulario y en pages.dev no suma visitas. La pantalla final se muestra avisándole a la página como si se hubiera mandado."""
import base64, json, os, signal, subprocess as sp, sys, time, urllib.error, urllib.request as red

WEB = os.environ.get('WEB', 'https://trainwithsorella.pages.dev').rstrip('/')
EQUIPO, OUT = os.environ.get('EQUIPO', 'iPhone 17'), os.environ.get('SALIDA', 'salida')
MAC, P = sys.platform == 'darwin', 4455
os.makedirs(OUT, exist_ok=True)
info = {'web': WEB, 'equipo': EQUIPO, 'fallas': []}; U = S = ''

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
ir = lambda r: s('POST', '/url', {'url': WEB + r})
el = lambda css: list(s('POST', '/element', {'using': 'css selector', 'value': css}).values())[0]
toca = lambda css: s('POST', f'/element/{el(css)}/click', {})
def texto(t, n=1):  # toca lo que dice ese texto adentro del formulario
    s('POST', f"/element/{list(s('POST', '/element', {'using': 'xpath', 'value': f'(//*[self::label or self::button][normalize-space()="{t}"])[{n}]'}).values())[0]}/click", {})
def escribe(valor, n=1):  # escribe en el campo a la vista número n del formulario
    ids = [list(e.values())[0] for e in s('POST', '/elements', {'using': 'css selector', 'value': 'input:not([type=radio]):not([type=checkbox]):not([type=hidden]),textarea'})]
    s('POST', f"/element/{[i for i in ids if s('GET', f'/element/{i}/displayed')][n - 1]}/value", {'text': valor})
marco = lambda css=None: s('POST', '/frame', {'id': {'element-6066-11e4-a52e-4f735466cecf': el(css)} if css else None})

def foto(n):
    f = f'{OUT}/{n}.jpg'
    if MAC: sim('io', U, 'screenshot', '--type=jpeg', f)
    else: open(f, 'wb').write(base64.b64decode(s('GET', '/screenshot')))

def paso(n, *cosas):
    try:
        for c in cosas: c() if callable(c) else time.sleep(c)
    except Exception as e: info['fallas'].append(f'{n}: {type(e).__name__} {e}'[:400])
    print(n, info['fallas'][-1:] if info['fallas'] and info['fallas'][-1].startswith(n) else 'ok', flush=True)

def prender():
    global U
    rt = [r for r in json.loads(sim('list', 'runtimes', '-j'))['runtimes'] if r['isAvailable'] and '.iOS-' in r['identifier']]
    rt = max(rt, key=lambda r: [int(x) for x in r['version'].split('.')])
    ty = {d['name']: d['identifier'] for d in json.loads(sim('list', 'devicetypes', '-j'))['devicetypes']}
    info['ios'] = rt['version']; info['modelos'] = [n for n in ty if n.startswith('iPhone 1')]
    U = sim('create', 'web', ty[EQUIPO], rt['identifier']).strip()
    sh('defaults', 'write', 'com.apple.iphonesimulator', 'ConnectHardwareKeyboard', '-bool', 'false')
    sim('boot', U); sim('bootstatus', U, '-b', t=600)
    sh('open', '-a', 'Simulator', '--args', '-CurrentDeviceUDID', U); time.sleep(10)
    sim('status_bar', U, 'override', '--time', '9:41', '--batteryLevel', '100')

def manejar():
    global S
    if MAC: orden, caps = ['safaridriver', '-p', str(P)], {'browserName': 'Safari', 'platformName': 'iOS', 'safari:useSimulator': True, 'safari:deviceUDID': U}
    else: orden, caps = ['chromedriver', f'--port={P}', '--disable-build-check'], json.loads(os.environ['CAPS'])
    for i in range(4):
        d = sp.Popen(orden, stdout=sp.DEVNULL, stderr=sp.DEVNULL); time.sleep(4)
        try: S = wd('POST', '/session', {'capabilities': {'alwaysMatch': caps}}, 150)['sessionId']; return d
        except Exception as e: err = e; d.terminate(); time.sleep(10)
    raise err

MIDE = """const f=document.querySelector('#form'),r=f&&f.getBoundingClientRect(),W=document.documentElement.clientWidth;
return {ruta:location.pathname+location.search,ancho:innerWidth,alto:innerHeight,visible:Math.round(visualViewport.height),zoom:visualViewport.scale,
sobra:document.documentElement.scrollWidth-W,letra:document.fonts.check('600 20px Poppins'),formulario:r&&[Math.round(r.top),Math.round(r.height)],
seSalen:[...document.querySelectorAll('main *,footer *,header *')].filter(e=>{const b=e.getBoundingClientRect();return b.width&&b.right>W+1&&!e.closest('svg,.light,.bench')}).slice(0,5).map(e=>e.tagName+'.'+e.className),
compartir:!!navigator.share,transicion:'onpagereveal' in window,club:sessionStorage.getItem('club')}"""
mide = lambda n: lambda: info.__setitem__(n, js(MIDE))
c = lambda t, v: {'title': t, 'answer': {'value': v}}
FIN = {'6DxW1Y': [c('Where do you study?', 'FIU'), c('Are you 18 or older?', 'Yes'), c('Are you authorized to work in the US?', 'Yes'), c('First and last name', 'Ana Prueba'),
                  c('What\u2019s the best way to reach you?', 'Instagram'), c('Your Instagram username', '@ana.prueba'), c('Who would you tell first?', 'My roommate and my dance team'),
                  c('Would you make videos too?', 'Yes'), c('Got one we can see?\n\nOptional. A link or your username is fine.', '@ana.videos')],
       '7XZa90': [c('Would you be interested?', 'Yes'), c('Where do you study?', 'FIU'), c('Are you 18 or older?', 'Yes'), c('Want us to message you if a gym says yes?', 'Yes, on Instagram'),
                  c('First and last name', 'Sol Prueba')]}
fin = lambda i: lambda: (marco('#form iframe'), js("parent.postMessage(JSON.stringify({event:'Tally.FormSubmitted',payload:{id:'prueba',respondentId:'prueba',formId:arguments[0],fields:arguments[1]}}),'*')", i, FIN[i]), marco())
# el campo donde escribe, para ver si el teclado tapa algo o si la página se agranda sola
CAMPO = "const i=[...document.querySelectorAll('input,textarea')].find(x=>/text|tel|email/.test(x.type)&&x.offsetHeight);return i?[i.type,getComputedStyle(i).fontSize]:null"

DOS = "return [...document.querySelectorAll('*')].some(e=>!e.children.length&&/When could you usually go/.test(e.textContent)&&e.getBoundingClientRect().height>0)"

drv = None
try:
    if MAC:
        prender()
        sim('openurl', U, WEB + '/'); time.sleep(25)  # la primera vez Safari tarda en abrir
        for n, r in (('1-portada', '/'), ('2-embajadoras', '/ambassadors'), ('3-pago', '/ambassadors#pay'), ('4-formulario', '/ambassadors#apply'), ('5-preguntas', '/ambassadors#questions'),
                     ('6-encuesta', '/survey'), ('7-privacidad', '/privacy'), ('8-link-de-club', '/sorella/fiu-rugby')):
            paso(n, lambda: sim('openurl', U, WEB + r), 7, lambda: foto(n))
        # con el telefono en modo oscuro la pagina tiene que seguir rosa y Safari no tiene que ofrecer oscurecerla
        paso('9 oscuro', lambda: sim('ui', U, 'appearance', 'dark'), 2, lambda: sim('openurl', U, WEB + '/'), 7, lambda: foto('9-oscuro-portada'), lambda: sim('openurl', U, WEB + '/survey'), 7, lambda: foto('9-oscuro-encuesta'), lambda: sim('ui', U, 'appearance', 'light'), 2)
    drv = manejar()
    video = [None]
    def grabar(): video[0] = MAC and sp.Popen(['xcrun', 'simctl', 'io', U, 'recordVideo', '--codec=h264', '--force', f'{OUT}/b-transicion.mp4'])
    def cortar(): video[0] and (video[0].send_signal(signal.SIGINT), video[0].wait(60))
    paso('b transicion', lambda: ir('/'), 3, mide('portada'), grabar, 3, lambda: toca('a.btn[href*="ambassadors"]'), 4, cortar, mide('embajadoras'))
    paso('c apply', lambda: toca('.hero a[href="#apply"]'), 5, mide('despues de tocar Apply'), lambda: foto('c-despues-de-apply'))
    paso('d final embajadora', fin('6DxW1Y'), 3, mide('final embajadora'), lambda: foto('d-final-embajadora'))
    paso('e compartir', lambda: toca('.link .btn.big'), 4, lambda: foto('e-compartir'))
    paso('f encuesta', lambda: ir('/survey?ref=ana.prueba'), 6, mide('encuesta'), lambda: marco('#form iframe'), lambda: info.__setitem__('campo', js(CAMPO)), marco, fin('7XZa90'), 3, mide('final encuesta'), lambda: foto('f-final-encuesta'))
    paso('i segunda pagina', lambda: ir('/survey'), 6, lambda: marco('#form iframe'), lambda: texto('Yes'), lambda: texto('FIU'), lambda: texto('Yes', 2), lambda: texto('Next'), 3, marco, mide('tras tocar Next'), lambda: foto('i-segunda-pagina'),
         lambda: marco('#form iframe'), lambda: toca('input:not([type=radio]):not([type=checkbox]):not([type=hidden])'), 2, lambda: foto('i-teclado'), marco, mide('con el teclado'))
    paso('j privacidad y volver', lambda: js("document.querySelector('.asking a').click()"), 4, lambda: foto('j-privacidad'), lambda: toca('.vuelve a'), 6, lambda: marco('#form iframe'), lambda: info.__setitem__('al volver sigue en la pagina 2', js(DOS)), marco, mide('al volver'), lambda: foto('j-al-volver'))
    paso('k postulacion', lambda: ir('/ambassadors'), 6, lambda: js("document.querySelector('#form').scrollIntoView({behavior:'instant'})"), 2, lambda: marco('#form iframe'), lambda: texto('FIU'), lambda: texto('Yes'), lambda: texto('Yes', 2), lambda: texto('Next'), 3,
         lambda: escribe('Ana Prueba'), lambda: texto('Instagram'), 1, lambda: escribe('ana.prueba', 2), 1, lambda: foto('k-segunda-pagina'), lambda: texto('Next'), 3, lambda: foto('k-tercera-pagina'),
         lambda: escribe('My roommate and my dance team'), lambda: texto('Yes'), 1, marco, mide('videos'), lambda: js("scrollBy({top:260,behavior:'instant'})"), 1, lambda: foto('k-videos'))
    paso('g club', lambda: ir('/sorella/fiu-rugby'), 4, mide('club'))
    paso('h pregunta', lambda: ir('/ambassadors'), 3, lambda: js("document.querySelector('details').scrollIntoView({block:'center',behavior:'instant'})"), 1, lambda: toca('details summary'), 2, lambda: foto('h-pregunta-abierta'))
except Exception as e: info['fallas'].append(f'{type(e).__name__} {e}'[:400])
finally:
    try: S and wd('DELETE', '/session/' + S)
    except Exception: pass
    drv and drv.terminate()
    json.dump(info, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False, indent=1))
