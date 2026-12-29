"""Ocho verificaciones del panel en la demo local y descartable de estados.tienda."""
import logging
import secrets
from pathlib import Path

from playwright.sync_api import expect
from estados import tienda, tamaños

ROOT = Path(__file__).resolve().parent


def tab(a, i):
    a.click(f'[data-key="tab:{i}"]')
    a.wait_for_selector(f'nav [aria-current=page][data-key="tab:{i}"]')
    a.wait_for_function("!busy")


def data(a):
    return a.evaluate("async()=>await (await fetch('/api/state')).json()")


def purchase(p, email, quantity=1, pay=False):
    p.evaluate("""async ([email,password,quantity,pay])=>{
      if (state.user) await api("logout",{});
      await api("register",{email,password});
      await api("cart",{product_id:1,quantity});
      await api("checkout",{});
      const order=state.orders.find(o=>o.status==="reserved");
      if (pay) await api("orders/"+order.id+"/pay",{});
    }""", [email,secrets.token_urlsafe(),quantity,pay])


def check(p,a):
    a.set_viewport_size({'width':320,'height':720})
    tab(a,1)
    original=data(a)["products"]
    a.fill("#findProduct","#1")
    for width in tamaños(a):
        rows=a.locator("#inventory [data-id]:visible")
        assert rows.count()==1 and rows.locator(".serial").inner_text()=="#1"
        assert rows.get_attribute("draggable")=="false"
    a.click('[data-key="edit:1"]')
    assert a.input_value("[name=name]")==original[0]["name"]
    a.keyboard.press("Escape")
    assert data(a)["products"]==original
    print("9 · Identificador exacto y catálogo intacto")

    a.once("dialog",lambda d:d.accept())
    a.click('[data-key="toggle:1"]')
    a.wait_for_selector(".archived")
    tab(a,0)
    values=a.locator(".metrics").nth(1).locator(".card").nth(2)
    assert "publicado" in values.inner_text()
    actual=data(a)["products"]
    visible, archived=[sum(x["stock"]*x["cost"] for x in actual if x["active"]==mode)
                       for mode in (True,False)]
    for selector,amount in [(".number",visible),("#archivedValue",archived)]:
        assert a.evaluate("n=>money(n)",amount) in values.locator(selector).inner_text()
    assert visible+archived==sum(x["cost"]*x["stock"] for x in original)
    print("10 · Valuación publicada y archivada concilian con el total")

    tab(a,1)
    a.click('[data-key="toggle:1"]')
    a.wait_for_selector(".archived",state="hidden")
    purchase(p,"ana@example.org",quantity=2)
    a.click('[data-key=reload]')
    a.wait_for_selector('[data-id="1"]:has-text("2 en reserva")')
    a.click('[data-key="edit:1"]')
    status=a.locator("#stockSplit")
    expect(status).to_have_text("En reserva · 2 / Total con reservas · 9")
    a.fill("[name=stock]","6")
    expect(status).to_contain_text("Total con reservas · 8")
    row=data(a)["products"][0]
    assert (row["stock"],row["reserved"])==(7,2)
    print("11 · Edición conserva las dos unidades reservadas en la vista previa")

    p.evaluate("""async()=>await api("orders/"+state.orders[0].id+"/cancel",{})""")
    a.set_viewport_size({"width":320,"height":720})
    a.click("#product .solid")
    a.wait_for_selector("#recheck")
    assert a.is_disabled("#product .solid")
    assert a.locator("#recheck").evaluate("e=>e.getBoundingClientRect().bottom<=innerHeight")
    a.once("dialog",lambda d:d.accept())
    a.click("#recheck")
    expect(a.locator("#product [name=stock]")).to_have_value("9")
    assert data(a)["products"][0]["stock"]==9
    assert not a.is_disabled("#product .solid")
    a.keyboard.press("Escape")
    print("12 · Conflicto de stock sin sobreescritura y recarga explícita")

    purchase(p,"luana@example.org",pay=True)
    a.set_viewport_size({"width":320,"height":720})
    tab(a,3)
    a.get_by_text("ana@example.org",exact=True).click()
    expect(a.locator("#orderMatches")).to_have_text("Correo exacto · 1")
    assert a.locator(".order-card:visible .order-owner").all_text_contents()==["ana@example.org"]
    assert len(data(a)["orders"])==2
    print("13 · Historial individual excluye una dirección con el mismo sufijo")

    tab(a,0)
    a.evaluate("""()=>{
      const purchase=state.orders.find(o=>o.status==="paid");
      window.originalNow=Date.now;
      Date.now=()=>purchase.created_at*1000+86400000-1000;
    }""")
    a.select_option("#period","1")
    assert a.locator('[data-key=export]').inner_text().endswith("(1)")
    a.evaluate("()=>{const t=Date.now()+2000;Date.now=()=>t}")
    with a.expect_download() as downloaded:
        a.click("[data-key=export]")
    content=downloaded.value.path().read_text(encoding="utf-8-sig").splitlines()
    assert len(content)==2 and content[1].startswith("2;") and content[1].endswith(";1490")
    a.click("[data-key=reload]")
    expect(a.locator("[data-key=export]")).to_be_disabled()
    a.evaluate("Date.now=window.originalNow")
    print("14 · La exportación usa el mismo corte temporal hasta actualizar")

    tab(a,1)
    a.click('[data-key="edit:1"]')
    a.set_input_files("#image",ROOT/"static/photos/2.webp")
    a.wait_for_function("document.querySelector('#preview').naturalWidth>0 && pending?.name==='2.webp'")
    a.click("#undoPhoto")
    assert a.locator("#preview").get_attribute("src")=="/static/photos/1.webp"
    assert a.evaluate("!pending && !previewUrl")
    a.fill("[name=price]","1491")
    a.click("#product .solid")
    a.wait_for_selector(".saved")
    product=data(a)["products"][0]
    assert product["price"]==1491 and not product["image"]
    print("15 · Deshacer foto conserva precio editado y evita la subida")

    a.click('[data-key="edit:1"]')
    a.keyboard.press("Escape")
    a.click("[data-key=logout]")
    a.wait_for_selector("#auth")
    assert not a.locator("dialog input, .order-owner, #product, [data-id]").count()
    assert a.evaluate("!orderQuery && !auditQuery && !productQuery && !state.user && !pending && !previewUrl")
    public=data(a)
    assert not public["orders"] and "metrics" not in public and "cost" not in public["products"][0]
    print("16 · Salida limpia campos privados y respuesta de visitante verificada")


if __name__=="__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with tienda() as pages:
        check(*pages)
