"""Controles de portada, catálogo y fichas en una tienda local aislada."""
import logging
from estados import tienda
from playwright.sync_api import expect


def check(n, condition):
    assert condition, f"Falló el control {n}"
    print(f"{n:02d} OK", flush=True)


def viewport(p, width, height=780):
    p.set_viewport_size(dict(width=width,height=height))
    p.evaluate("document.fonts.ready")


def portada(p):
    for w in [320, 360, 390, 801, 1001, 1360]:
        viewport(p,w)
        assert p.locator('header .tools button').evaluate_all("""buttons=>buttons.every(b=>
            b.offsetWidth>=44 && b.offsetHeight>=44 && b.getBoundingClientRect().right<=innerWidth)""")
        assert p.locator('.tools').bounding_box()['x']>p.locator('header .brand').bounding_box()['x']+p.locator('header .brand').bounding_box()['width']
    check(1, True)
    check(2, p.locator('header [data-open][aria-haspopup=dialog]').count()==6 and
          p.locator('header .tools button[title]').count()==4)
    for n, expected in [(1,"1 unidad"),(101,"101 unidades")]:
        p.evaluate("n=>{state.cart=[{product_id:1,quantity:n}];render()}",n)
        expect(p.locator('header [data-open=cart]')).to_have_accessible_description(expected)
    check(3, p.locator('#count').inner_text()=='99+')
    p.evaluate('state.cart=[];render()')
    p.locator('.skip').press("Enter")
    check(4,p.evaluate("document.activeElement.id==='coleccion'"))
    p.goto(p.url.split('#')[0])
    for w in [801, 850, 980,1001,1050,1051]:
        viewport(p,w)
        assert p.evaluate("""()=>{const [logo,nav,tools]=['header .brand','header nav','header .tools']
            .map(s=>document.querySelector(s).getBoundingClientRect())
            return nav.left-logo.right>=12 && tools.left-nav.right>=12}""")
    check(5,True)
    for w,h in [(640,320),(740,360),(844,390)]:
        viewport(p,w,h)
        p.evaluate('scrollTo({top:0,behavior:"instant"})')
        assert p.locator('.hero .cta').evaluate("e=>e.getBoundingClientRect().bottom<=innerHeight")
        assert p.locator('h1').evaluate("e=>Math.round(e.clientHeight/parseFloat(getComputedStyle(e).lineHeight))===2")
    check(6, True)
    for w,n in [(390,2),(768,3),(1360,4),(1920,5)]:
        viewport(p,w)
        assert p.locator("#grid").evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==n
    check(7,True)
    viewport(p,1360)
    p.locator('.item').first.hover()
    check(8,p.locator('.photo img').first.evaluate("e=>getComputedStyle(e).transform==='none'"))


def catalogo(p):
    viewport(p,320)
    p.evaluate("filter('','')")
    p.locator("#categories").get_by_text("Objetos",exact=True).press("Enter")
    check(9,p.locator('#categories [aria-pressed=true]').evaluate("b=>b===document.activeElement && b.textContent==='Objetos'"))
    p.evaluate("filter('', 'lampara')")
    p.locator("#categories").get_by_text("Iluminación",exact=True).click()
    check(10,p.locator('article').count()==3 and 'lampara' in p.locator('#query').inner_text())
    p.locator("#categories").get_by_text("Muebles",exact=True).click()
    assert p.locator('.empty').is_visible()
    p.locator('#query button').click()
    check(11,p.locator('#categories [aria-pressed=true]').inner_text()=='Muebles' and
          p.locator('.cat').evaluate_all("els=>els.length>0&&els.every(e=>e.textContent==='Muebles')"))
    p.evaluate("""()=>{
     state.products = ['Modelo 10','Modelo 2','Modelo 1'].map((name,i)=>({...state.products[i],name,stock:i===1?0:2}));
     filter('','')
    }""")
    p.select_option('#sort','az')
    check(12,p.locator('.name').all_inner_texts()==['Modelo 1','Modelo 2','Modelo 10'])
    p.select_option('#sort','stock')
    check(13,p.locator('.name').all_inner_texts()==['Modelo 10','Modelo 1','Modelo 2'])
    p.evaluate("filter('','Modelo 2')")
    check(14,p.locator('#results-count[role=status]').inner_text()=='1 producto · Modelo 2 · Con stock primero' and not p.locator('#grid').get_attribute('aria-live'))
    p.evaluate("""()=>{filter('Iluminación','');state.products=state.products.filter(p=>p.category!=='Iluminación');render()}""")
    check(15,p.locator('#categories [aria-pressed=true]').inner_text()=='Todo' and p.locator('article').count()==2)
    p.evaluate("state.products[0].category='X'.repeat(50);render()")
    check(16,p.locator('.cat').first.evaluate("e=>e.scrollWidth<=e.clientWidth && document.body.scrollWidth<=innerWidth"))
    p.reload()
    p.wait_for_selector("article")


def fichas(p):
    viewport(p,320)
    p.evaluate("state.products[0].price=10000000;state.cart=[{product_id:1,quantity:2}];render()")
    first = p.locator('article').first
    check(17, first.locator('.priceLine').evaluate("""e=>{
      const span=e.querySelector('span'),b=e.querySelector('button')
      return b.offsetWidth>=44 && span.getBoundingClientRect().right<=b.getBoundingClientRect().left &&
        e.scrollWidth<=e.clientWidth && parseInt(getComputedStyle(span).fontWeight)>=600
    }"""))
    check(18,first.locator('.heart').evaluate("""e=>e.offsetHeight>=44&&e.offsetWidth>=44 &&
      e.getBoundingClientRect().bottom<e.parentNode.querySelector('.photo-stock').getBoundingClientRect().top"""))
    check(19,'2 en el carrito' in first.locator('.add').get_attribute('aria-label'))
    check(20, '$ 10.000.000 UYU' in first.locator('.item').get_attribute('aria-label'))
    p.evaluate("state.products[0].description='Lino natural.\\nLavar a mano.';render()")
    first.locator('.item').click()
    p.locator('.detail').evaluate("img=>img.decode()")
    favorite=p.locator('.detail-favorite')
    for key,pressed in [('Enter','true'),('Space','false')]:
        favorite.press(key)
        expect(favorite).to_be_focused()
        expect(favorite).to_have_attribute('aria-pressed',pressed)
        expect(first.locator('.heart')).to_have_attribute('aria-pressed',pressed)
    check(21, True)
    zoom=p.locator('.zoom-photo')
    size=p.locator('.detail').bounding_box()['width']
    zoom.press('Enter')
    assert p.locator('.detail').bounding_box()['width']>1.6*size
    zoom.press('Space')
    check(22,abs(p.locator('.detail').bounding_box()['width']-size)<1 and p.locator('dialog').evaluate("el=>el.scrollWidth<=el.clientWidth"))
    check(23,p.locator('.detail-description').inner_text()=='Lino natural.\nLavar a mano.')
    p.locator('.detail-delivery summary').press("Enter")
    check(24,p.locator('.detail-delivery p').is_visible() and 'simulado' in p.locator('.detail-delivery p').inner_text())
    p.click('#close')
    p.wait_for_url('**/')
    p.evaluate("state.products[0].stock=0;state.products[4].stock=0;render()")
    first.locator('.item').click()
    choices=p.locator('.detail-alternatives a')
    assert choices.count()==2
    assert choices.evaluate_all("""links=>links.every(link=>{
       const id=Number(new URL(link.href).searchParams.get('producto'))
       const p=state.products.find(x=>x.id===id)
       return p.stock>0 && p.category===state.products[0].category && p.active
    })""")
    check(25, p.locator('.detail-alternatives').evaluate("e=>e.scrollWidth<=e.clientWidth"))


if __name__=="__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with tienda() as (p,admin):
        portada(p)
        catalogo(p)
        fichas(p)
