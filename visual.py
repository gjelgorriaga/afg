import tempfile, os, secrets, threading, pyotp
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import server
os.environ.update(AFG_ADMIN_EMAIL='demo@example.org', AFG_ADMIN_PASSWORD=secrets.token_urlsafe(), AFG_ADMIN_TOTP=pyotp.random_base32())
with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
 app=server.create_app(d+'/tmp.db')
 http=make_server('127.0.0.1',0,app,threaded=True)
 threading.Thread(target=http.serve_forever,daemon=True).start()
 br=pw.chromium.launch(executable_path=os.getenv('AFG_BROWSER') or None)
 page=br.new_page(viewport={'width':1360,'height':860})
 page.set_default_timeout(7500)
 page.on('pageerror',lambda e:print('ERROR',e,flush=True))
 page.on('dialog', lambda dialog:dialog.accept())
 base='http://127.0.0.1:'+str(http.server_port)
 page.goto(base+'/')
 page.wait_for_timeout(750)
 buyer=br.new_page(has_touch=True,viewport={'width':360,'height':780})
 buyer.set_default_timeout(6000)
 buyer.goto(base+'/')
 buyer.wait_for_selector('.add')
 assert buyer.evaluate("document.documentElement.scrollWidth<=innerWidth")
 page.evaluate("document.fonts.ready")
 print('c1',page.locator('.photo').first.bounding_box(),page.locator('h1').bounding_box())
 assert page.locator('.photo').first.bounding_box()['y']<725
 assert abs(page.locator('.cta.light').bounding_box()['x']-page.locator('.photo').first.bounding_box()['x'])<2
 page.goto(base+'/admin')
 for k in ('email','password','otp'):
  page.fill('[name='+k+']',os.environ['AFG_ADMIN_'+k.upper()] if k!='otp' else pyotp.TOTP(os.environ['AFG_ADMIN_TOTP']).now())
 page.click('#auth button')
 page.wait_for_selector('#period')
 for w in [320,360,390,1360]:
  page.set_viewport_size({'width':w,'height':860})
  assert page.locator('nav button').evaluate_all('(a)=>a.length===5&&a.every(b=>b.getBoundingClientRect().right<=innerWidth&&b.scrollWidth<=b.clientWidth)')
  print('c2',w,'visible')
  if w==1360:
   assert page.locator('.metrics .grid').evaluate_all('(a)=>a.length==2&&a.every(g=>g.children.length==4&&g.children[0].offsetTop==g.children[3].offsetTop)')
   print('c3 4+4')
 assert page.locator(".restock").count()==1
 box=page.locator(".restock").bounding_box()
 page.evaluate("window.original=state; state=structuredClone(state); state.products.forEach(p=>p.stock=9); render()")
 assert page.locator(".restock").count()==0
 assert box==page.locator(".metrics .card").last.bounding_box()
 page.evaluate("state=window.original; render()")
 for w in [320,360,390,1360]:
  buyer.set_viewport_size({'width':w,'height':800})
  buyer.evaluate('document.fonts.ready')
  assert buyer.locator('.pill').evaluate_all('a=>a.length==5&&a.every(b=>b.getBoundingClientRect().right<=innerWidth&&b.scrollWidth<=b.clientWidth)')
  assert buyer.locator('.photo').evaluate_all('a=>a.every(p=>p.offsetWidth===p.offsetHeight&&getComputedStyle(p.firstChild).objectFit==="contain")')
  assert buyer.locator('.add').first.bounding_box()['width']==44
  assert buyer.locator('.priceLine').evaluate_all('a=>a[0].offsetTop===a[1].offsetTop')
  buyer.locator('.item').first.click()
  assert buyer.locator('.detail').evaluate('(b)=>b.offsetWidth<=b.offsetHeight+3 && getComputedStyle(b).backgroundColor==="rgba(0, 0, 0, 0)"')
  assert buyer.locator('#panel .cta').bounding_box()['y']<750
  buyer.click('#close')
  print('Filtros, tarjetas, precios y detalle OK',w)
 buyer.locator('.add').first.click()
 assert buyer.locator('.qty button:not(.text)').first.bounding_box()['width']==44
 page.set_viewport_size({'width':360,'height':780})
 page.click('[data-key="tab:1"]')
 page.click('[data-key="edit:10"]')
 page.click('#product .solid')
 page.wait_for_selector('.saved')
 assert page.locator('.saved').evaluate('e=>e.getBoundingClientRect().bottom<=e.nextSibling.getBoundingClientRect().top&&e.getBoundingClientRect().top>0')
 print('Confirmación visible y sin solaparse')
 buyer.goto(base+'/admin')
 buyer.context.add_cookies(page.context.cookies())
 buyer.reload()
 buyer.click('[data-key="tab:1"]')
 buyer.wait_for_selector("#newPhoto")
 assert buyer.locator('#newPhoto .touch').is_visible()
 assert not buyer.locator('#archive .mouse').is_visible()
 print('Indicaciones táctiles OK')
 br.close()
