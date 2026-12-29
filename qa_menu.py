"""Regresión focalizada: menú, políticas, stock y estado visible."""
import secrets
from estados import tienda

def probar(p,a):
    for w in (320,390,768):
        p.set_viewport_size(dict(width=w,height=820))
        assert p.locator(".mobile-toggle").is_visible()
        assert not p.locator("header .tools").is_visible()
        p.click(".mobile-toggle")
        p.locator(".mobile-menu").wait_for()
        for label in ("Buscar","Mi cuenta","Favoritos","Carrito (0)","Mis pedidos","Categorías"):
            assert p.locator(".mobile-menu").get_by_role("button",name=label,exact=True).is_visible()
        p.click("#close")
    p.set_viewport_size(dict(width=1360,height=860))
    assert not p.locator(".mobile-toggle").is_visible()
    assert p.locator("header .tools").is_visible()
    assert p.locator("footer a[href='/admin']").count()==0
    assert p.locator("footer a[aria-label='Instagram']").get_attribute("href")=="https://www.instagram.com/gelgorriaga/"
    assert p.locator("footer a[aria-label*='WhatsApp']").get_attribute("href")=="https://wa.me/123123123"
    for policy in ("changes","payments","shipping","reservations"):
        p.click(f"footer [data-info={policy}]")
        assert p.locator(".policy").is_visible()
        p.click("#close")
    p.set_viewport_size(dict(width=390,height=844))
    first=p.locator("article").first
    before=int(first.locator(".photo-stock").inner_text().split()[0])
    first.locator(".add").click()
    p.locator(".cart-expiry").wait_for()
    assert int(first.locator(".photo-stock").inner_text().split()[0])==before-1
    p.get_by_role("button",name="Sumar una unidad").click()
    p.wait_for_function("(n)=>parseInt(document.querySelector('article .photo-stock').textContent)===n",arg=before-2)
    assert int(first.locator(".photo-stock").inner_text().split()[0])==before-2
    p.get_by_role("button",name="Restar una unidad").click()
    p.wait_for_function("(n)=>parseInt(document.querySelector('article .photo-stock').textContent)===n",arg=before-1)
    assert int(first.locator(".photo-stock").inner_text().split()[0])==before-1
    p.get_by_text("Ingresar para reservar",exact=True).click()
    p.get_by_text("Crear cuenta",exact=True).click()
    p.fill("[name=email]","menu@example.org")
    p.fill("[name=password]",secrets.token_urlsafe())
    p.click(".account-form .cta")
    p.get_by_text("Reservar por 15 minutos",exact=True).click()
    p.get_by_text("Simular pago",exact=True).click()
    p.locator(".order-progress [aria-current=step]").wait_for()
    assert p.locator(".order-progress [aria-current=step]").inner_text()=="Pago simulado"
    p.get_by_text("Actualizar estado",exact=True).click()
    p.locator(".receipt-links a").first.wait_for()
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")

if __name__=="__main__":
    with tienda() as pages:
        probar(*pages)
