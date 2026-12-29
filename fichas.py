"""Recorridos de navegación en la tienda AFG local."""
from estados import tienda

def portada(p):
    for w,h in [(320,720),(360,780),(390,844),(430,900)]:
        p.set_viewport_size(dict(width=w,height=h))
        p.evaluate("window.scrollTo(0,0)")
        p.evaluate("document.fonts.ready")
        photo=p.locator(".photo").first.bounding_box()
        title=p.locator("h1").bounding_box()
        cta=p.locator(".cta.light").bounding_box()
        print("Portada",w,h-photo["y"],"px de catálogo")
        assert title["y"]+title["height"]<=cta["y"]
        assert cta["x"]+cta["width"]<=w
        assert p.locator("h1").evaluate("e=>Math.round(e.offsetHeight/parseFloat(getComputedStyle(e).lineHeight))===2")
        assert h-photo["y"]>=80

def enlaces(p):
    p.set_viewport_size(dict(width=1360,height=860))
    home=p.url
    title=p.title()
    p.get_by_role("button",name="Muebles",exact=True).click()
    item=p.locator(".item").first
    name=item.locator(".name").inner_text()
    item.click()
    p.wait_for_selector(".detail")
    url=p.url
    assert url!=home and name in p.title()
    assert p.locator("meta[name=robots]").get_attribute("content")=="noindex,nofollow"
    fresh=p.context.browser.new_page()
    fresh.set_default_timeout(5000)
    fresh.goto(url)
    fresh.wait_for_selector(".detail")
    assert fresh.locator("#panelTitle").inner_text()==name
    fresh.keyboard.press("Escape")
    fresh.wait_for_url(home)
    fresh.wait_for_selector("dialog",state="hidden")
    assert fresh.title()==title
    fresh.close()
    count=p.evaluate("history.length")
    p.click("#panel .text")
    assert p.evaluate("history.length")==count
    p.reload()
    p.wait_for_selector(".detail")
    p.go_back()
    p.wait_for_selector("dialog",state="hidden")
    assert p.title()==title and p.url==home
    assert p.locator(".pill[aria-pressed=true]").first.inner_text()=="Muebles"
    p.go_forward()
    p.wait_for_selector(".detail")
    assert p.locator("#panelTitle").inner_text()==name
    p.click("#close")
    p.wait_for_url(home)
    p.goto(home+"?producto=99999")
    p.wait_for_url(home+"#coleccion")
    assert not p.locator("dialog").is_visible()
    p.goto(home)
    p.wait_for_selector(".item")


def apaisado(p):
    name=("Lámpara artesanal de cerámica con base esmaltada y pantalla de lino para dormitorio y escritorio")
    p.evaluate("n=>{state.products[0].name=n;render()}",name)
    p.locator(".item").first.click()
    p.locator(".detail").evaluate("e=>e.decode()")
    for w,h in [(640,320),(740,360),(844,390)]:
        p.set_viewport_size(dict(width=w,height=h))
        head=p.locator(".panelHead").bounding_box()
        assert head["height"]<=h*.32,head
        assert p.locator("#panelTitle").inner_text()==name
        p.locator("dialog").evaluate("e=>e.scrollTop=e.scrollHeight")
        button=p.locator("#panel .cta").bounding_box()
        assert button["y"]>=head["height"] and button["y"]+button["height"]<=h
    p.set_viewport_size(dict(width=320,height=568))
    p.evaluate("detail({...state.products[0],name:'M'.repeat(100)})")
    p.locator(".detail").evaluate("e=>e.decode()")
    p.locator("dialog").evaluate("e=>e.scrollTop=e.scrollHeight")
    assert p.locator("#panel .cta").bounding_box()["y"]>0
    assert p.locator(".panelHead").bounding_box()["y"]<0
    p.click("#close")


if __name__=="__main__":
    with tienda() as (p,a):
        portada(p)
        enlaces(p)
        apaisado(p)
        print("14, 15, 16 OK")
