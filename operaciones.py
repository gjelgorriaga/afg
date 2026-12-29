"""Revisión de reposición, entregas, filtros y resumen de compradores."""
from estados import tienda,tamaños
import secrets


def reponer(a):
    a.set_viewport_size(dict(width=320,height=720))
    a.locator(".restock").press("Enter")
    assert a.locator('#stock-bajo').evaluate("e=>e.getBoundingClientRect().top>=0&&document.activeElement===e")
    assert a.locator('.panels button').evaluate_all(
        "a=>a.length===3 && a.every(b=>b.getBoundingClientRect().bottom<=innerHeight)")
    assert a.locator('.panels .card').last.bounding_box()['width']>280
    a.evaluate("state.products.forEach(p=>p.stock=5);render()")
    assert a.locator("a.restock").count()==0
    a.reload()
    a.wait_for_selector('#period')


def despachos(p,a):
    p.evaluate("""async (password)=>{
        await api("register",{email:"envio@example.org",password});
        for (const action of ['pay','pay','cancel','cancel','cancel','cancel','cancel']){
            await api("cart",{product_id:1,quantity:1});
            await api("checkout",{});
            const order=state.orders.find(o=>o.status==="reserved");
            await api("orders/"+order.id+"/"+action,{});
        }
    }""",secrets.token_urlsafe())
    a.on("dialog",lambda d:d.accept())
    a.set_viewport_size(dict(width=360,height=780))
    a.click('[data-key="tab:2"]')
    a.get_by_text("Por enviar (2)",exact=True).click()
    a.evaluate('scrollTo(0,0)')
    for n in [2,1]:
        assert a.locator('.badge').all_inner_texts()==['Pago simulado']*n
        button=a.locator('[data-key^="shipped:"]').first
        rect=button.bounding_box()
        assert rect["y"]+rect["height"]<=780
        button.click()
        a.get_by_text(f"Por enviar ({n-1})",exact=True).wait_for()
        assert a.locator('[aria-pressed=true]').inner_text()==f"Por enviar ({n-1})"
    assert a.get_by_text("No hay pedidos por enviar.",exact=True).is_visible()
    a.get_by_text("Todos (7)",exact=True).click()
    assert a.locator('.badge').count()==7


def fin(p):
    p.evaluate("""()=>{
      state.products=Array.from({length:27},(_,i)=>({...state.products[0],id:i+1,name:'Objeto '+i}));
      document.querySelector('#sort').value='high';
      filter('Objetos','')
    }""")
    for width in tamaños(p):
        end=p.locator("#collectionEnd")
        assert end.inner_text().startswith("Objetos · 27 productos")
        last=p.locator('article').last.bounding_box()
        assert end.bounding_box()['y']>=last['y']+last['height']-1
        assert end.locator("button").bounding_box()["height"]>=44
        end.locator("button").click()
        active=p.locator(".pill[aria-pressed=true]")
        assert active.evaluate("e=>e===document.activeElement && e.getBoundingClientRect().top>=0 && e.getBoundingClientRect().bottom<=innerHeight")
        assert p.input_value("#sort")=="high"
    p.reload()
    p.wait_for_selector("article")


def clientes(p,a):
    for email,action in [('un.correo.bastante.largo.de.prueba@example.org','pay'),('cancela@example.org','cancel')]:
        p.evaluate("""async ([email,password,action])=>{
          await api("logout",{});
          await api("register",{email,password});
          await api("cart",{product_id:1,quantity:1});
          await api("checkout",{});
          await api("orders/"+state.orders[0].id+"/"+action,{});
        }""",[email,secrets.token_urlsafe(),action])
    a.click('[data-key="tab:3"]')
    a.wait_for_selector(".buyer")
    assert a.locator(".buyer").count()==3
    for width in tamaños(a):
        for email,label,total in [('envio@','2 compras','$ 2.980'),('un.correo','1 compra','$ 1.490'),('cancela@','Sin compras pagas','$ 0')]:
            row=a.locator(".buyer").filter(has_text=email)
            assert row.locator('strong').inner_text()==total
            assert row.locator('span').last.inner_text()==label
            if width<=480:
                top=row.locator(".grow").bounding_box()
                bottom=row.locator("strong").bounding_box()
                qty=row.locator('span').last.bounding_box()
                assert top['y']+top['height']<=bottom['y']
                assert qty['x']+qty['width']<=bottom['x']


if __name__=="__main__":
    with tienda() as (p,a):
        reponer(a)
        print(27)
        despachos(p,a)
        print(28)
        fin(p)
        print(29)
        clientes(p,a)
        print(30)
