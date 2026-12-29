"""Comprobaciones de interacción sobre la tienda temporal."""
from estados import tienda, tamaños
import secrets

def teclado(p):
    heart = p.locator('[data-favorite="2"]')
    heart.focus()
    for key, expected in [('Space','true'),('Enter','false')]:
        p.keyboard.press(key)
        assert heart.get_attribute("aria-pressed")==expected
        assert heart.evaluate("e=>document.activeElement===e&&e.matches(':focus-visible')&&getComputedStyle(e).outlineWidth==='3px'")
    p.keyboard.press("Tab")
    assert p.locator("article").nth(1).locator(".add").evaluate("e=>e===document.activeElement")

def archivo(a):
    a.on('dialog',lambda d:d.accept())
    a.click('[data-key="tab:1"]')
    row=a.locator('[data-id="1"]')
    for active in [False,True]:
        row.locator('[data-key="toggle:1"]').click()
        row.locator('.archived').wait_for(state="hidden" if active else "visible")
        for w in tamaños(a):
            assert row.locator("img").evaluate("e=>getComputedStyle(e).filter")==("none" if active else "grayscale(1)")
            assert row.evaluate("e=>getComputedStyle(e).filter==='none'&&e.scrollWidth<=e.clientWidth")
            assert row.locator("button").evaluate_all("a=>a.every(e=>getComputedStyle(e).filter==='none')")

def reserva(p):
    p.set_viewport_size({"width":320,"height":720})
    p.locator(".add").first.click()
    p.get_by_text("Ingresar para reservar",exact=True).click()
    p.get_by_text("Crear cuenta",exact=True).click()
    p.fill('[name=email]','prueba-cliente@example.org')
    p.fill('[name=password]',secrets.token_urlsafe())
    p.click('.account-form .cta')
    p.get_by_text("Reservar por 15 minutos",exact=True).click()
    timer=p.locator(".reservation")
    timer.wait_for()
    assert timer.bounding_box()["width"]==280 and timer.bounding_box()["height"]>=44
    p.evaluate("window.originalTime=Date.now; window.endTime=state.orders[0].expires_at")
    edges=[]
    for seconds in (900,599,0):
        p.evaluate("seconds=>{Date.now=()=>(window.endTime-seconds)*1000;orders()}",seconds)
        if seconds:
            box=timer.locator("strong").bounding_box()
            edges.append(box["x"]+box["width"])
        else:
            assert timer.inner_text()=="Reserva vencida"
            assert p.locator(".order .cta").is_disabled()
            assert not p.locator(".order .text").is_visible()
    assert abs(edges[0]-edges[1])<1
    p.evaluate("Date.now=window.originalTime;orders()")
    p.get_by_text("Simular pago",exact=True).click()
    p.wait_for_selector('.order:has-text("Pago simulado")')
    assert not timer.count() and not p.locator(".order .cta").count()
    p.click("#close")
    p.locator(".add").nth(1).click()
    p.get_by_text("Reservar por 15 minutos",exact=True).click()
    timer.wait_for()
    p.click("#close")
    p.locator(".add").nth(2).click()
    p.get_by_text("Ver mi reserva",exact=True).click()
    timer.wait_for()
    p.get_by_text("Cancelar reserva",exact=True).click()
    p.wait_for_selector(".order:has-text('Cancelado')")
    p.click("#close")
    p.click("[data-open=cart]")
    p.get_by_text("Reservar por 15 minutos",exact=True).wait_for()
    assert p.locator(".qty span").inner_text()=="1"
    for w in tamaños(p):
        assert p.get_by_text("Total de productos",exact=True).is_visible()
        assert p.get_by_text("Esta prueba no incluye envíos.",exact=True).is_visible()
        assert p.locator("dialog").evaluate("e=>e.scrollWidth<=e.clientWidth")
    print("Reserva previa y total OK")

def navegacion(a):
    for i in [2,3,4,0,1]:
        key = a.locator(f'[data-key="tab:{i}"]')
        key.focus()
        key.press("Enter")
        a.wait_for_selector(f'nav .solid[data-key="tab:{i}"]:focus-visible')
    print("Teclado en administración OK")

if __name__=="__main__":
    with tienda() as (p,a):
        for n,func,view in [(11,teclado,p),(12,archivo,a),(13,reserva,p)]:
            func(view)
            print(n,func.__name__,"OK")
        navegacion(a)
