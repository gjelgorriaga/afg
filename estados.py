"""Pruebas visuales con productos y sesiones ficticias. No usa la base comercial."""
from contextlib import contextmanager
import os
import secrets
import tempfile
import threading
from unittest.mock import patch

import pyotp
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from server import create_app

WIDTHS = (320, 360, 390, 768, 1360)


@contextmanager
def tienda():
    cuenta = dict(AFG_ADMIN_EMAIL="prueba@example.org",
                  AFG_ADMIN_PASSWORD=secrets.token_urlsafe(),
                  AFG_ADMIN_TOTP=pyotp.random_base32())
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, cuenta), sync_playwright() as pw:
        http = make_server("127.0.0.1", 0, create_app(tmp+"/test.sqlite"), threaded=True)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("AFG_BROWSER") or None)
        base = "http://127.0.0.1:"+str(http.server_port)
        errors = []
        try:
            customer = browser.new_page(has_touch=True, reduced_motion="reduce")
            admin = browser.new_page(has_touch=True, reduced_motion="reduce")
            for page in [customer, admin]:
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.set_default_timeout(5000)
            customer.goto(base)
            customer.wait_for_selector("article")
            admin.goto(base+"/admin")
            admin.fill("[name=email]", cuenta["AFG_ADMIN_EMAIL"])
            admin.fill("[name=password]", cuenta["AFG_ADMIN_PASSWORD"])
            admin.fill("[name=otp]", pyotp.TOTP(cuenta["AFG_ADMIN_TOTP"]).now())
            admin.click("#auth button")
            admin.wait_for_selector("#period")
            for page in [customer, admin]:
                page.evaluate("document.fonts.ready")
            yield customer, admin
            assert not errors, errors
        finally:
            browser.close()
            http.shutdown()
            http.server_close()


def tamaños(page):
    for width in WIDTHS:
        page.set_viewport_size(dict(width=width, height=720))
        yield width
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width


def agotados(page):
    page.evaluate("state.products[0].stock=0; render()")
    first, second = (page.locator("article").nth(i) for i in range(2))
    assert first.locator(".sold").count()==1 and not second.locator(".sold").count()
    assert not first.locator(".add").count()
    for width in tamaños(page):
        label = first.locator(".sold").bounding_box()
        assert label["x"]+label["width"] <= first.locator(".heart").bounding_box()["x"]
        ys = [item.locator(".priceLine span").bounding_box()["y"] for item in (first,second)]
        assert abs(ys[0]-ys[1])<=1, (width,ys)
    page.reload()
    page.wait_for_selector("article")


def nombres(admin):
    admin.click('[data-key="tab:1"]')
    admin.wait_for_selector("[data-id]")
    admin.evaluate("state.products[0].name='M'.repeat(100); render()")
    row = admin.locator("[data-id]").first
    for width in tamaños(admin):
        if width <= 630:
            photo = row.locator("img").bounding_box()
            text = row.locator(".grow").bounding_box()
            assert abs(photo["y"]-text["y"])<=4, width
            assert row.locator("b").inner_text()=="M"*100
            assert row.locator(".grow").evaluate("e=>e.scrollWidth<=e.clientWidth")
    admin.reload()
    admin.wait_for_selector("#period")


def sugerencias(page):
    page.evaluate("state.products[0].stock=0; favorites.add(5); cart()")
    rows = page.locator(".suggestions .row")
    assert rows.count()==2
    assert rows.first.locator("img").get_attribute("src").endswith("/5.webp")
    assert rows.last.locator("img").get_attribute("src").endswith("/2.webp")
    for width in tamaños(page):
        box = rows.last.bounding_box()
        assert box["y"]+box["height"]<=600
        assert rows.first.locator("button.add").bounding_box()["width"]>=44
    rows.first.locator("button.add").click()
    page.wait_for_selector(".qty")
    assert not rows.count()
    assert page.locator(".qty span").inner_text()=="1"
    page.locator(".qty .text").click()
    page.wait_for_selector(".suggestions")
    page.evaluate("state.products.forEach(p=>p.stock=0);cart()")
    assert not rows.count()
    page.locator("#panel .cta").click()
    assert not page.locator("dialog").is_visible()
    page.reload()
    page.wait_for_selector("article")


def busqueda(page):
    page.evaluate("filter('', 'plato azul')")
    for width in tamaños(page):
        text = page.locator(".empty p").bounding_box()
        link = page.locator(".empty .cta").bounding_box()
        for b in [text, link]:
            assert abs(b["x"]+b["width"]/2-width/2)<=2
        assert 12<=link["y"]-text["height"]-text["y"]<=20
        assert link["height"]>=44
    page.click(".empty .cta")
    assert page.locator("article").count()==20
    page.evaluate("state.products=[]; render()")
    assert not page.locator(".empty button").count()
    page.reload()
    page.wait_for_selector("article")


def pedidos(admin):
    admin.evaluate("""()=>{
      state.orders=['reserved','paid','shipped','delivered','cancelled','expired']
        .map((status,i)=>({status,id:i+1,email:'cliente@example.org',total:790,
        created_at:1700000000,items:[{name:'Vela',quantity:1,price:790}]}))
      tab=2; render()
    }""")
    badges=admin.locator(".badge")
    assert badges.all_text_contents()==["Reservado","Pago simulado","Enviado","Entregado","Cancelado","Vencido"]
    for width in tamaños(admin):
        assert badges.evaluate_all("a=>new Set(a.map(b=>[getComputedStyle(b).backgroundColor,getComputedStyle(b).borderStyle,getComputedStyle(b).color].join('-'))).size")==6
        assert badges.evaluate_all("a=>a.every(b=>b.getBoundingClientRect().right<=innerWidth)")
    admin.reload()
    admin.wait_for_selector("#period")


def favoritos(page):
    page.evaluate("state.products[0].stock=0; favorites=new Set([1,2]); saved()")
    rows=page.locator("#panel .row")
    assert rows.first.locator(".availability").inner_text()=="Agotado"
    assert not rows.last.locator(".availability").count()
    for width in tamaños(page):
        assert page.locator("dialog").evaluate("e=>e.scrollWidth<=e.clientWidth")
        assert page.locator(".remove-saved").evaluate_all(
            "a=>a.length==2&&a.every(b=>b.offsetWidth>=44&&b.offsetHeight>=44)")
    rows.first.locator(".remove-saved").click()
    assert rows.count()==1 and not page.locator(".availability").count()
    page.click("#close")


if __name__=="__main__":
    with tienda() as (buyer,admin):
        for index,(test,page) in enumerate([(agotados,buyer),(nombres,admin),
                (sugerencias,buyer),(busqueda,buyer),(pedidos,admin),(favoritos,buyer)],5):
            test(page)
            print(index, test.__name__, "OK")
