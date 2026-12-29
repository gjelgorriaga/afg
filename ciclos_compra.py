"""Compra y cuenta. Ejecutar con Chromium de prueba y base temporal."""
import logging
import secrets
from estados import tienda
from playwright.sync_api import expect
logging.getLogger("werkzeug").setLevel(logging.WARNING)

def check(num, condition):
    assert condition, num
    print(num,"OK",flush=True)

def run(p,a):
    p.set_viewport_size(dict(width=320,height=690))
    q=p.locator
    p.evaluate("favorites=new Set([1,2,555]);saved()")
    check(76,"2 favoritos" in q("#panel").inner_text())
    check(77,q(".saved-stock").first.inner_text()=="9 disponibles")
    q(".remove-saved").first.click()
    check(78,q(".undo button").evaluate("e=>document.activeElement===e"))
    q(".undo button").press("Enter")
    check(79,q(".remove-saved").count()==2 and q("[data-view='1']").evaluate("e=>document.activeElement===e"))
    with p.expect_popup() as popup:
        p.evaluate("window.open(location.href);undefined")
    other=popup.value
    other.wait_for_selector("article")
    other.evaluate("localStorage.setItem('afg-favorites','[2]')")
    expect(q(".remove-saved")).to_have_count(1)
    check(80,q("[data-favorite='2']").get_attribute("aria-pressed")=="true" and q("[data-view='2']").count()==1)
    other.close()
    p.evaluate("search()")
    search=q("[name=q]")
    search.fill("   ")
    check(81,q("#panel .cta").is_disabled())
    q(".room-choice").first.click()
    check(82,q(".search-result").count()>1 and q(".search-result img").first.evaluate("async i=>{await i.decode();return i.naturalWidth>0}") and q("dialog").evaluate("e=>e.scrollWidth<=e.clientWidth"))
    search.fill("producto inexistente")
    q(".reset-search").click()
    check(83,not search.input_value() and q(".room-choice").count()==3)
    search.fill("jarron")
    assert q(".search-result").count()==2
    p.evaluate("login(false,cart)")
    email=q("#panel [name=email]")
    password=q("#panel [name=password]")
    email.fill("ana@example.org")
    password.fill(secrets.token_urlsafe())
    q(".reveal").click()
    check(84,password.get_attribute("type")=="text" and q(".reveal").get_attribute("aria-pressed")=="true")
    p.get_by_text("Crear cuenta",exact=True).click()
    check(85,email.input_value()=="ana@example.org" and not password.input_value())
    p.get_by_text("Ya tengo cuenta",exact=True).click()
    password.fill(secrets.token_urlsafe())
    q(".account-form .cta").click()
    p.wait_for_selector("#error:not(:empty)")
    check(86,password.input_value()=="" and password.evaluate("e=>document.activeElement===e") and email.input_value()=="ana@example.org")
    q(".return-cart").click()
    check(87,q("#panelTitle").inner_text()=="Tu carrito")
    p.evaluate("state.user={email:'a'.repeat(190)+'@example.org',role:'customer'};account()")
    check(88,q(".account-address").evaluate("e=>e.clientWidth>=200&&e.scrollWidth<=e.clientWidth"))
    p.evaluate("orders()")
    q(".empty-orders").click()
    check(89,not q("dialog").is_visible() and q("article").count()==20)
    p.evaluate("""async pw=>{
        await api("register",{email:"ana@example.org",password:pw});
        await api("cart",{product_id:1,quantity:3});
        await api("cart",{product_id:2,quantity:1},cart);
    }""",secrets.token_urlsafe())
    check(90,q(".line-total").inner_text()=="$ 4.470" and "$ 7.360" in q(".checkout-total").inner_text())
    check(91,q(".qty").first.get_attribute("aria-label")=="Cantidad de Jarrón Arena")
    q(".qty .text").first.click()
    q(".undo button").click()
    expect(q(".qty")).to_have_count(2)
    check(92,q("[data-quantity='1'] span").inner_text()=="3")
    p.evaluate("state.products[0].stock=3;cart()")
    check(93,q(".qty-bound").is_visible() and q(".increase").first.is_disabled())
    p.evaluate("state.products[0].stock=2;cart()")
    check(94,"$ 2.890" in q(".checkout-total").inner_text() and q("#panel .cta").is_disabled())
    check(95,q(".cart-count").inner_text()=="4 unidades")
    p.evaluate("async()=>await api('state',null,cart)")
    a.evaluate("async()=>await api('admin/products',{id:1,price:1600})")
    q("#panel .cta").click()
    p.wait_for_selector(".cart-update")
    assert p.evaluate("!state.orders.length") and "$ 7.690" in q(".checkout-total").inner_text()
    assert p.evaluate("""async()=>{let rejected=false;await api('checkout',{expected_lines:[[1,3,1490],[2,1,2890]]},null,()=>rejected=true);await api('state',null,cart);return rejected && !state.orders.length && state.products[0].stock===9}""")
    q("#panel .cta").click()
    p.wait_for_selector(".reservation")
    check(96,p.evaluate("state.orders.length===1 && state.orders[0].total===7690"))
    p.evaluate("state.orders[0].expires_at=Date.now()/1000+70;orders()")
    check(97,q(".reservation.urgent").is_visible() and q(".reservation strong").inner_text().startswith("01:"))
    p.evaluate("state.orders[0].expires_at=0;orders()")
    q(".refresh-order").click()
    expect(q(".refresh-order")).to_be_hidden()
    check(98,q(".order .cta").is_enabled())
    check(99,q(".order-line").count()==2 and q(".order-line").first.locator("span").last.inner_text()=="$ 4.800")
    check(100,q(".demo-reminder").is_visible() and q("dialog").evaluate("d=>d.scrollWidth<=d.clientWidth"))
    q(".order .cta").click()
    expect(q(".demo-reminder")).to_have_count(0)

if __name__=="__main__":
    with tienda() as (p,a):
        run(p,a)
