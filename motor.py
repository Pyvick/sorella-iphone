#!/usr/bin/env python3
"""Abre la web en WebKit, el motor de Safari, con el tamaño de cada iPhone. Saca capturas, mide y arma una hoja por pantalla.
No manda ningún formulario y en pages.dev no suma visitas. No reemplaza a un iPhone, porque no tiene la barra ni el teclado de Safari."""
import cv2, json, os, re
from PIL import Image
from playwright.sync_api import sync_playwright

WEB = os.environ.get('WEB', 'https://trainwithsorella.pages.dev').rstrip('/')
MOTOR, OUT = os.environ.get('MOTOR', 'webkit'), os.environ.get('SALIDA', 'salida')
os.makedirs(OUT, exist_ok=True)
EQ = {'402': (402, 681), '440': (440, 763), '390': (390, 664), '375': (375, 629)}  # ancho y alto que deja libre Safari
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1'
info, hojas = {'web': WEB, 'motor': MOTOR}, {}
# los cambios que todavía no están online, para mirarlos antes de subirlos. Con PARCHES=no mira la web tal cual
PARCHES = json.load(open('parches.json')) if os.environ.get('PARCHES') != 'no' and os.path.exists('parches.json') else {}
def cambiar(r):
    d = PARCHES[r.request.url[len(WEB):].split('?')[0]]; x = r.fetch()
    t, k = re.subn('|'.join(map(re.escape, sorted(d, key=len, reverse=True))), lambda m: d[m[0]], x.text())
    info.setdefault('parches', {})[r.request.url[len(WEB):].split('?')[0]] = f'{k} de {len(d)}'; r.fulfill(response=x, body=t)
def parchar(x): PARCHES and x.route(lambda u: u.startswith(WEB) and u[len(WEB):].split('?')[0] in PARCHES, cambiar)
if os.environ.get('SOLO'): EQ = {k: EQ[k] for k in os.environ['SOLO'].split()}

# lo mismo que mide y completa mirar.py en el iPhone simulado
MIDE = """const f=document.querySelector('#form'),r=f&&f.getBoundingClientRect(),W=document.documentElement.clientWidth;
return {ruta:location.pathname+location.search,ancho:innerWidth,alto:innerHeight,visible:Math.round(visualViewport.height),zoom:visualViewport.scale,
sobra:document.documentElement.scrollWidth-W,letra:document.fonts.check('600 20px Poppins'),formulario:r&&[Math.round(r.top),Math.round(r.height)],
seSalen:[...document.querySelectorAll('main *,footer *,header *')].filter(e=>{const b=e.getBoundingClientRect();return b.width&&b.right>W+1&&!e.closest('svg,.light,.bench')}).slice(0,5).map(e=>e.tagName+'.'+e.className),
compartir:!!navigator.share,transicion:'onpagereveal' in window,club:sessionStorage.getItem('club')}"""
c = lambda t, v: {'title': t, 'answer': {'value': v}}
FIN = {'6DxW1Y': [c('Where do you study?', 'FIU'), c('Are you 18 or older?', 'Yes'), c('Are you authorized to work in the US?', 'Yes'), c('First and last name', 'Ana Prueba'),
                  c('How should we reach you?', 'Instagram'), c('Your Instagram username', '@ana.prueba'), c('Who would you tell first?', 'My roommate and my dance team'),
                  c('Would you make videos too?', 'Yes'), c('Got one we can see?\n\nOptional. A link or your username is fine.', '@ana.videos')],
       '7XZa90': [c('Would you be interested?', 'Yes'), c('Where do you study?', 'FIU'), c('Are you a woman 18 or older?', 'Yes'), c('If it cost about $59 a month, would you join?', 'Yes'),
                  c('Want us to message you if a gym says yes?', 'Yes, on Instagram'), c('First and last name', 'Sol Prueba')]}

def mirar(b, n, w, h):
    d = info[n] = {'fallas': [], 'consola': []}
    x = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=UA, locale='en-US', timezone_id='America/New_York'); parchar(x)
    p = x.new_page(); p.set_default_timeout(int(os.environ.get('ESPERA', '12000')))
    p.on('console', lambda m: m.type == 'error' and d['consola'].append(m.text[:200])); p.on('pageerror', lambda e: d['consola'].append('error ' + str(e)[:200]))
    f = lambda: p.frame_locator('#form iframe')
    ir = lambda r: (p.goto(WEB + r, wait_until='load'), p.wait_for_timeout(2500))
    mide = lambda k: d.__setitem__(k, p.evaluate('()=>{' + MIDE + '}'))
    def foto(k, larga=False):
        a = f'{OUT}/{k}-{n}.png'; p.screenshot(path=a, full_page=larga); hojas.setdefault(k, []).append(a)
    def paso(k, *cosas):
        try:
            for c in cosas: c() if callable(c) else p.wait_for_timeout(c)
        except Exception as e: d['fallas'].append(f'{k}: {type(e).__name__} {e}'[:300])
    def toca(q):  # como un dedo, en el medio de lo que se ve
        q.scroll_into_view_if_needed(); z = q.bounding_box(); p.touchscreen.tap(z['x'] + z['width'] / 2, z['y'] + z['height'] / 2); p.wait_for_timeout(300)
    DUDA = [dict(x, answer={'value': 'Maybe'}) if '$59' in x['title'] else x for x in FIN['7XZa90']]  # la que duda del precio termina en otra pantalla
    def fin(i, r=None): p.evaluate("([i,f])=>window.dispatchEvent(new MessageEvent('message',{origin:'https://tally.so',source:document.querySelector('#form iframe').contentWindow,data:JSON.stringify({event:'Tally.FormSubmitted',payload:{id:'prueba',respondentId:'prueba',formId:i,fields:f}})}))", [i, r or FIN[i]])

    for k, r in (('01-portada', '/'), ('02-embajadoras', '/ambassadors'), ('03-encuesta', '/survey'), ('04-privacidad', '/privacy'), ('05-no-existe', '/nada')):
        paso(k, lambda: ir(r), lambda: mide(k), lambda: foto(k), lambda: n == '402' and foto(k + '-entera', True))
    paso('06-paso', lambda: ir('/'), lambda: p.locator('a.btn[href*="ambassadors"]').first.tap(), 2500, lambda: mide('06-paso'))
    paso('07-apply', lambda: p.locator('.hero a[href="#apply"]').tap(), 3500, lambda: mide('07-apply'), lambda: foto('07-apply'))
    paso('08-postulacion', lambda: toca(f().get_by_text('FIU', exact=True)), lambda: toca(f().get_by_text('Yes', exact=True).nth(0)), lambda: toca(f().get_by_text('Yes', exact=True).nth(1)), 300, lambda: foto('08-postulacion-1'),
         lambda: toca(f().get_by_role('button', name='Next')), 2500, lambda: mide('08-postulacion-2'), lambda: foto('08-postulacion-2'),
         lambda: f().locator('input[type=text]:visible').first.fill('Ana Prueba'), lambda: toca(f().get_by_text('Instagram', exact=True)), 800, lambda: f().locator('input:visible:not([type=radio]):not([type=checkbox])').last.fill('ana.prueba'),
         lambda: toca(f().get_by_role('button', name='Next')), 2500, lambda: f().locator('textarea:visible').first.fill('My roommate and my dance team'), lambda: toca(f().get_by_text('Yes', exact=True).first), 1200, lambda: mide('08-postulacion-3'), lambda: foto('08-postulacion-3'))
    paso('09-final-embajadora', lambda: ir('/ambassadors'), lambda: fin('6DxW1Y'), 2500, lambda: mide('09-final-embajadora'), lambda: foto('09-final-embajadora'))
    paso('10-pregunta', lambda: ir('/ambassadors'), lambda: p.locator('details summary').nth(3).tap(), 1200, lambda: foto('10-pregunta'))
    paso('11-encuesta-2', lambda: ir('/s/ana-prue'), lambda: toca(f().get_by_text('Yes', exact=True).nth(0)), lambda: toca(f().get_by_text('FIU', exact=True)), lambda: toca(f().get_by_text('Yes', exact=True).nth(1)),
         lambda: toca(f().get_by_role('button', name='Next')), 2500, lambda: mide('11-encuesta-2'), lambda: foto('11-encuesta-2'))
    paso('12-final-encuesta', lambda: ir('/s/ana-prue'), lambda: fin('7XZa90'), 2500, lambda: mide('12-final-encuesta'), lambda: foto('12-final-encuesta', True), lambda: d.__setitem__('link que manda', p.locator('.link .url b').inner_text()))
    paso('12-final-duda', lambda: ir('/s/ana-prue'), lambda: fin('7XZa90', DUDA), 2500, lambda: mide('12-final-duda'), lambda: foto('12-final-duda', True))
    paso('13-club', lambda: ir('/sorella/fiu-rugby'), lambda: mide('13-club'))
    x.close()
    if n == '402':
        x = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=UA, color_scheme='dark'); parchar(x); p = x.new_page()
        for k, r in (('14-oscuro-portada', '/'), ('14-oscuro-encuesta', '/survey')): paso(k, lambda: ir(r), lambda: foto(k))
        x.close()
        # el paso de una página a otra, cuadro por cuadro
        x = b.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True, user_agent=UA, record_video_dir=OUT, record_video_size={'width': w, 'height': h}); parchar(x); p = x.new_page()
        paso('15-transicion', lambda: ir('/'), lambda: p.locator('a.btn[href*="ambassadors"]').first.tap(), 2500); v = p.video.path(); x.close()
        V, F = cv2.VideoCapture(v), []  # video a 25 cuadros por segundo
        while (q := V.read())[0]: F.append(q[1])
        I = [i for i in range(1, len(F)) if cv2.absdiff(F[i], F[i - 1]).mean() > .5]; g = max(range(1, len(I)), key=lambda j: I[j] - I[j - 1])  # lo que se mueve después de la pausa
        T = [F[I[g] - 1]] + [F[i] for i in I[g:]][:13]; d['cuadros que cambian'] = [i - I[g] for i in I[g:]]; os.remove(v)
        cv2.imwrite(f'{OUT}/15-transicion.jpg', cv2.vconcat([cv2.hconcat((T + [T[-1]] * 14)[i:i + 7]) for i in (0, 7)]))
        # Safari en la computadora, que es donde lo va a abrir un gimnasio
        x = b.new_context(viewport={'width': 1440, 'height': 820}); parchar(x); p = x.new_page(); n = 'mac'
        for k, r in (('16-mac-portada', '/'), ('16-mac-embajadoras', '/ambassadors'), ('16-mac-encuesta', '/survey')): paso(k, lambda: ir(r), lambda: mide(k), lambda: foto(k, True))
        x.close()

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch(**({'executable_path': os.environ['CHROME'], 'args': ['--no-sandbox']} if os.environ.get('CHROME') else {})); info['version'] = b.version
    for n, (w, h) in EQ.items(): mirar(b, n, w, h); print(n, info[n]['fallas'], flush=True)
    b.close()
for k, fs in hojas.items():  # una hoja por pantalla con todos los tamaños, y la página entera cortada en columnas
    I = [Image.open(a).convert('RGB') for a in fs]
    if k.endswith('-entera'): I = [I[0].crop((0, y, I[0].width, min(y + 3450, I[0].height))) for y in range(0, I[0].height, 3450)]
    if k.startswith('16-mac'): I = [I[0].crop((0, y, I[0].width, min(y + 1640, I[0].height))) for y in range(0, I[0].height, 1640)]
    I = [i.crop((0, 0, i.width, min(i.height, 3900))) for i in I]
    S = Image.new('RGB', (sum(i.width for i in I) + 24 * (len(I) - 1), max(i.height for i in I)), '#444'); q = 0
    for i in I: S.paste(i, (q, 0)); q += i.width + 24
    S.save(f'{OUT}/{k}.jpg', quality=86); [os.remove(a) for a in fs]
json.dump(info, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(info, ensure_ascii=False, indent=1))
