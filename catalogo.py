"""Fotos, recuperación del carrito y navegación entre paneles."""
from estados import tienda
from pathlib import Path
import base64


def sin_foto(p):
    p.evaluate("""()=>{
       state.products.unshift({...state.products[0],id:21,name:'Bandeja Lima',image:null})
       render()
    }""")
    for w in [320,1360]:
        p.set_viewport_size(dict(width=w,height=720))
        for idx,ext in enumerate(["pendiente.svg","1.webp"]):
            img=p.locator(".photo img").nth(idx)
            img.evaluate("img=>img.decode()")
            assert img.get_attribute("src").endswith(ext)
            assert abs(img.bounding_box()["width"]-img.bounding_box()["height"])<1
        p.locator(".item").first.click()
        assert p.locator(".detail").get_attribute("alt")=="Bandeja Lima · sin foto"
        p.click("#close")
        p.wait_for_url("**/")
    p.reload()
    p.wait_for_selector("article")


def fotos(a):
    a.click('[data-key="tab:1"]')
    for w in [320,1360]:
        a.set_viewport_size(dict(width=w,height=720))
        a.click('[data-key="edit:1"]')
        data=base64.b64encode(Path('static/photos/2.webp').read_bytes()).decode()
        a.locator("#upload").evaluate("""(e,data)=>{
            const d = new DataTransfer();
            d.items.add(new File([Uint8Array.from(atob(data),c=>c.charCodeAt(0))],"lampara.webp",{type:"image/webp"}))
            e.dispatchEvent(new DragEvent("drop",{bubbles:true,dataTransfer:d}))
        }""",data)
        preview=a.locator("#preview")
        preview.evaluate("i=>i.decode()")
        src=preview.get_attribute("src")
        assert src.startswith("blob:") and a.locator("#filename").inner_text()=="lampara.webp"
        a.set_input_files("#image","static/photos/3.webp")
        preview.evaluate("i=>i.decode()")
        assert preview.get_attribute("src")!=src and a.locator("#filename").inner_text()=="3.webp"
        assert a.locator("#upload img:visible").count()==1
        assert a.locator("dialog").evaluate("e=>e.scrollWidth<=e.clientWidth")
        a.once("dialog",lambda prompt: prompt.dismiss())
        a.keyboard.press("Escape")
        assert a.locator("dialog").is_visible()
        a.once("dialog",lambda prompt: prompt.accept())
        a.keyboard.press("Escape")
        a.wait_for_selector("dialog",state="hidden")
        assert a.locator('[data-id="1"] img').get_attribute("src").endswith('/1.webp')


def stock(p,a):
    for w in [320,1360]:
        p.set_viewport_size(dict(width=w,height=720))
        def reset(q):
            a.evaluate("async n=>{await api('admin/products',{id:1,stock:n})}",q)
        reset(4)
        p.evaluate("async()=>{await api('cart',{product_id:1,quantity:4},cart)}")
        reset(1)
        p.evaluate("async()=>{await api('state',null,cart)}")
        assert p.locator('.stock-change').is_visible()
        assert p.locator('#panel .cta').is_disabled()
        p.click(".adjust")
        p.wait_for_selector(".qty span:not(.stock-change)")
        assert p.locator(".qty span").inner_text()=="1"
        assert p.locator('#panel .cta').is_enabled()
        assert p.locator('.priceLine strong').last.inner_text()=="$ 1.490"
        reset(0)
        p.evaluate("async()=>{await api('state',null,cart)}")
        assert not p.locator('.adjust').count()
        assert p.locator("dialog").evaluate("e=>e.scrollWidth<=e.clientWidth")
        p.click('.qty .text')
        p.wait_for_selector(".suggestions")
        p.click("#close")
        reset(5)


def retorno(p):
    p.set_viewport_size(dict(width=320,height=720))
    p.evaluate("favorites=new Set(state.products.map(x=>x.id)); saved()")
    for mode in ["control","back"]:
        link=p.locator('[data-view="10"]')
        link.scroll_into_view_if_needed()
        position=p.locator("dialog").evaluate("d=>d.scrollTop")
        link.click()
        assert p.locator('.return-panel').inner_text()=="← Favoritos"
        if mode=="back": p.go_back()
        else: p.click(".return-panel")
        link.wait_for()
        assert link.evaluate("e=>e===document.activeElement")
        assert abs(p.locator("dialog").evaluate("d=>d.scrollTop")-position)<3
    p.click("#close")
    p.locator(".add").first.click()
    p.click("[data-view]")
    p.click(".return-panel")
    p.wait_for_selector(".qty")
    assert p.locator(".qty span").inner_text()=="1"

if __name__=="__main__":
    with tienda() as (p,a):
        sin_foto(p)
        print(17)
        fotos(a)
        print(18)
        stock(p,a)
        print(19)
        retorno(p)
        print(20)
