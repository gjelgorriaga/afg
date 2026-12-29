"""Ocho recorridos de cliente. Base efímera y cuentas de prueba. No se realizan pagos reales."""
import logging
import secrets
from playwright.sync_api import expect
from estados import tienda


def done(i, p):
    assert p.evaluate("""() => document.documentElement.scrollWidth <= innerWidth
        && (!dialog.open || dialog.scrollWidth<=dialog.clientWidth)""")
    print(f"Cliente {i} OK", flush=True)


def delay_response(p, endpoint):
    # Retener únicamente la resolución del fetch local hasta verificar la interfaz.
    p.evaluate("""path => {
        const original = window.fetch;
        const wait = new Promise(resolve => {window.acceptResponse = resolve});
        window.fetch = async (...args) => {
            if (args[0] !== path) return original(...args);
            window.fetch = original;
            const response = await original(...args);
            await wait;
            return response;
        };
    }""", '/api/' + endpoint)


def release(p):
    p.evaluate("window.acceptResponse(); delete window.acceptResponse")


def sibling(p):
    with p.expect_popup() as opened:
        p.evaluate("window.open('/');void 0")
    other=opened.value
    other.set_default_timeout(6000)
    other.wait_for_selector('article')
    return other


def register(p, address):
    p.evaluate("""async ([email,password])=>{
        await api('register',{email,password},account)
    }""", [address,secrets.token_urlsafe()])
    expect(p.locator(".account-address")).to_have_text(address)


def run(p, a):
    p.set_viewport_size(dict(width=320, height=680))
    home=p.url
    p.goto(home+'?producto=987654')
    alert=p.locator('#missing-product')
    expect(alert).to_be_visible()
    assert alert.evaluate('e=>e.getBoundingClientRect().bottom<=innerHeight')
    assert p.url==home+'#coleccion' and not p.locator('dialog').is_visible()
    assert p.evaluate("state.cart.length===0 && state.orders.length===0")
    alert.locator('button').click()
    expect(p.locator('#coleccion')).to_be_focused()
    done(1,p)

    register(p,'sesion@example.org')
    other=sibling(p)
    other.click('[data-open=account]')
    other.get_by_text('Cerrar sesión',exact=True).click()
    expect(p.locator('.session-notice')).to_contain_text("otra pestaña")
    assert p.evaluate("!state.user && !state.csrf && !state.cart.length && !state.orders.length")
    assert 'sesion@example.org' not in p.locator('body').inner_text()
    other.close()
    done(2,p)

    p.reload()
    p.wait_for_selector("article")
    p.click('[data-open=account]')
    p.get_by_text('Crear cuenta',exact=True).click()
    p.fill('[name=email]','registro@example.org')
    p.fill('[name=password]',secrets.token_urlsafe())
    p.click(".reveal")
    delay_response(p,"register")
    p.click(".account-form .cta")
    expect(p.locator('.account-form .cta')).to_be_disabled()
    expect(p.locator('.account-form .cta')).to_have_text("Creando cuenta…")
    expect(p.locator('[name=password]')).to_have_attribute('type','password')
    assert not p.evaluate("state.user")
    release(p)
    expect(p.locator('.account-address')).to_have_text('registro@example.org')
    done(3,p)

    p.click('#close')
    p.locator('article .add').first.click()
    p.wait_for_selector('.increase')
    p.context.clear_cookies()
    p.click('.increase')
    expect(p.locator('.session-notice')).to_contain_text("venció")
    assert p.evaluate("!state.user && !state.csrf && !state.cart.length && !state.orders.length")
    p.locator('#panel .cta').click()
    p.wait_for_selector("article")
    assert p.evaluate('!state.user && state.cart.length===0 && state.orders.length===0')
    done(4,p)

    register(p,"carrito@example.org")
    p.evaluate("async()=>{await api('cart',{product_id:1,quantity:3},cart)}")
    p.click('.qty .text')
    p.wait_for_selector('.undo')
    other=sibling(p)
    other.evaluate("async()=>{await api('cart',{product_id:1,quantity:2})}")
    p.click('.undo button')
    expect(p.locator('.cart-update')).to_contain_text('versión actual')
    expect(p.locator('.qty span')).to_have_text('2')
    assert p.evaluate("quantity(1)===2 && !state.orders.length")
    done(5,p)

    # La segunda pestaña tiene un carrito idéntico, pero otra cuenta.
    register(other,"otrapersona@example.org")
    other.evaluate("async()=>{await api('cart',{product_id:1,quantity:2},cart)}")
    p.click('#panel .cta')
    expect(p.locator('.session-notice')).to_contain_text("cuenta activa cambió")
    assert p.evaluate("!state.user && !state.orders.length")
    assert other.evaluate("async()=>{await api('state');return !state.orders.length && quantity(1)===2}")
    done(6,p)

    p.set_viewport_size(dict(width=1360,height=800))
    p.reload()
    p.click('[data-open=cart]')
    p.wait_for_selector('.qty')
    delay_response(p,'checkout')
    requests=[]
    p.on("request", lambda req:requests.append(req.url) if req.url.endswith('/api/checkout') else None)
    p.locator('#panel .cta').click()
    pending=p.locator('.cta[aria-busy=true]')
    expect(pending).to_have_text('Reservando…')
    expect(pending).to_be_disabled()
    pending.evaluate("e=>e.click()")
    release(p)
    p.wait_for_selector('.reservation')
    assert len(requests)==1
    assert p.evaluate("state.orders.length===1 && !state.cart.length && state.orders[0].total===2980")
    done(7,p)

    other.evaluate("async()=>{await api('state',null,orders)}")
    other.get_by_text("Cancelar reserva",exact=True).click()
    expect(other.locator(".badge")).to_have_text("Cancelado")
    p.get_by_text("Simular pago",exact=True).click()
    expect(p.locator('.order-update')).to_contain_text('Actualizamos')
    expect(p.locator('.badge')).to_have_text('Cancelado')
    assert not p.locator('.order .cta').count()
    assert p.evaluate("state.orders.length===1 && state.orders[0].status==='cancelled' && state.products[0].stock===9")
    other.close()
    done(8,p)


if __name__=='__main__':
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    with tienda() as (buyer,admin):
        run(buyer,admin)
