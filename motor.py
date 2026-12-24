#!/usr/bin/env python3
"""Abre la web en WebKit, el motor de Safari, con el tamaño de cada iPhone. Saca capturas, mide y arma una hoja por pantalla.
No manda ningún formulario y en pages.dev no suma visitas. No reemplaza a un iPhone, porque no tiene la barra ni el teclado de Safari."""
import json, os
from PIL import Image
from playwright.sync_api import sync_playwright

WEB = os.environ.get('WEB', 'https://trainwithsorella.pages.dev').rstrip('/')
MOTOR, OUT = os.environ.get('MOTOR', 'webkit'), os.environ.get('SALIDA', 'salida')
os.makedirs(OUT, exist_ok=True)
EQ = {'402': (402, 681), '440': (440, 763), '390': (390, 664), '375': (375, 629)}  # ancho y alto que deja libre Safari
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1'
info, hojas = {'web': WEB, 'motor': MOTOR}, {}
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
       '7XZa90': [c('Would you be interested?', 'Yes'), c('Where do you study?', 'FIU'), c('Are you 18 or older?', 'Yes'), c('Want us to message you if a gym says yes?', 'Yes, on Instagram'),
                  c('First and last name', 'Sol Prueba')]}

def mirar(b, n, w, h):
    d = info[n] = {'fallas': [], 'consola': []}
    x = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA, locale='en-US', timezone_id='America/New_York')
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
    def fin(i): p.evaluate("([i,f])=>window.dispatchEvent(new MessageEvent('message',{origin:'https://tally.so',source:document.querySelector('#form iframe').contentWindow,data:JSON.stringify({event:'Tally.FormSubmitted',payload:{id:'prueba',respondentId:'prueba',formId:i,fields:f}})}))", [i, FIN[i]])

    for k, r in (('01-portada', '/'), ('02-embajadoras', '/ambassadors'), ('03-encuesta', '/survey'), ('04-privacidad', '/privacy'), ('05-no-existe', '/nada')):
        paso(k, lambda: ir(r), lambda: mide(k), lambda: foto(k), lambda: n == '402' and foto(k + '-entera', True))
    paso('06-paso', lambda: ir('/'), lambda: p.locator('a.btn[href*="ambassadors"]').first.tap(), 2500, lambda: mide('06-paso'))
    paso('07-apply', lambda: p.locator('.hero a[href="#apply"]').tap(), 3500, lambda: mide('07-apply'), lambda: foto('07-apply'))
    paso('08-postulacion', lambda: f().get_by_text('FIU', exact=True).tap(), lambda: f().get_by_text('Yes', exact=True).nth(0).tap(), lambda: f().get_by_text('Yes', exact=True).nth(1).tap(), 300, lambda: foto('08-postulacion-1'),
         lambda: f().get_by_role('button', name='Next').tap(), 2500, lambda: mide('08-postulacion-2'), lambda: foto('08-postulacion-2'),
         lambda: f().locator('input[type=text]:visible').first.fill('Ana Prueba'), lambda: f().get_by_text('Instagram', exact=True).tap(), 800, lambda: f().locator('input:visible:not([type=radio]):not([type=checkbox])').last.fill('ana.prueba'),
         lambda: f().get_by_role('button', name='Next').tap(), 2500, lambda: f().locator('textarea:visible').first.fill('My roommate and my dance team'), lambda: f().get_by_text('Yes', exact=True).first.tap(), 1200, lambda: mide('08-postulacion-3'), lambda: foto('08-postulacion-3'))
    paso('09-final-embajadora', lambda: ir('/ambassadors'), lambda: fin('6DxW1Y'), 2500, lambda: mide('09-final-embajadora'), lambda: foto('09-final-embajadora'))
    paso('10-pregunta', lambda: ir('/ambassadors'), lambda: p.locator('details summary').nth(3).tap(), 1200, lambda: foto('10-pregunta'))
    paso('11-encuesta-2', lambda: ir('/survey?ref=ana.prueba'), lambda: f().get_by_text('Yes', exact=True).nth(0).tap(), lambda: f().get_by_text('FIU', exact=True).tap(), lambda: f().get_by_text('Yes', exact=True).nth(1).tap(),
         lambda: f().get_by_role('button', name='Next').tap(), 2500, lambda: mide('11-encuesta-2'), lambda: foto('11-encuesta-2'))
    paso('12-final-encuesta', lambda: ir('/survey?ref=ana.prueba'), lambda: fin('7XZa90'), 2500, lambda: mide('12-final-encuesta'), lambda: foto('12-final-encuesta', True))
    paso('13-club', lambda: ir('/sorella/fiu-rugby'), lambda: mide('13-club'))
    x.close()
    if n == '402':
        x = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA, color_scheme='dark'); p = x.new_page()
        for k, r in (('14-oscuro-portada', '/'), ('14-oscuro-encuesta', '/survey')): paso(k, lambda: ir(r), lambda: foto(k))
        x.close()

with sync_playwright() as pw:
    b = getattr(pw, MOTOR).launch(**({'executable_path': os.environ['CHROME'], 'args': ['--no-sandbox']} if os.environ.get('CHROME') else {})); info['version'] = b.version
    for n, (w, h) in EQ.items(): mirar(b, n, w, h); print(n, info[n]['fallas'], flush=True)
    b.close()
for k, fs in hojas.items():  # una hoja por pantalla con todos los tamaños, y la página entera cortada en columnas
    I = [Image.open(a).convert('RGB') for a in fs]
    if k.endswith('-entera'): I = [I[0].crop((0, y, I[0].width, min(y + 2300, I[0].height))) for y in range(0, I[0].height, 2300)]
    I = [i.crop((0, 0, i.width, min(i.height, 2600))) for i in I]
    S = Image.new('RGB', (sum(i.width for i in I) + 24 * (len(I) - 1), max(i.height for i in I)), '#444'); q = 0
    for i in I: S.paste(i, (q, 0)); q += i.width + 24
    S.save(f'{OUT}/{k}.jpg', quality=86); [os.remove(a) for a in fs]
json.dump(info, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(info, ensure_ascii=False, indent=1))
