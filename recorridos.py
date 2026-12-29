"""Pruebas de búsqueda, administración y seguimiento con datos ficticios."""
from estados import tienda, tamaños


def buscar(p):
    for width in tamaños(p):
        p.click('[data-open="search"]')
        field = p.locator('[name=q]')
        action = p.locator('#panel button.cta')
        y = action.bounding_box()['y']
        for query, expected in [('lampara','3 productos'),('inexistente','Sin coincidencias'),
                                ('',''),('LÁMPARA','3 productos')]:
            field.fill(query)
            assert p.locator('.search-summary').inner_text()==expected
            assert field.evaluate('e=>document.activeElement===e')
            assert action.bounding_box()['y']==y
        field.press('Enter')
        assert p.locator('article').count()==3
        p.click('#query button')


def inventario(a):
    a.click('[data-key="tab:1"]')
    a.wait_for_selector('#findProduct')
    a.on("dialog",lambda d:d.accept())
    a.click('[data-key="toggle:20"]')
    a.wait_for_selector('[data-id="20"] .archived')
    rows=a.locator('#inventory [data-id]:visible')
    sequence=rows.evaluate_all("a=>a.map(x=>x.dataset.id)")
    for width in tamaños(a):
        field=a.locator('#findProduct')
        field.fill('sofa')
        assert field.evaluate('e=>document.activeElement===e')
        assert rows.count()==1 and "Sofá Costa" in rows.inner_text()
        assert rows.locator('[data-key="toggle:20"]').inner_text()=='Publicar'
        assert rows.get_attribute('draggable')=='false'
        assert not rows.locator('[data-key="up:20"]').is_visible()
        a.select_option('#visibility','on')
        assert a.locator('#productCount').inner_text()=='Sin coincidencias'
        assert rows.count()==0
        a.select_option('#visibility','off')
        assert rows.count()==1
        a.click('[data-key="clearFilter"]')
        assert rows.evaluate_all("a=>a.map(x=>x.dataset.id)")==sequence
        assert rows.first.get_attribute("draggable")=="true"
    a.click('[data-key="toggle:20"]')
    a.locator('[data-id="20"] .archived').wait_for(state='hidden')


def seguimiento(p):
    p.evaluate("""()=>{
      state.user={role:'customer'};
      state.orders=['reserved','paid','shipped','delivered','cancelled','expired'].map((status,i)=>({
        id:99+i,status,items:[{quantity:1,price:1190,name:'Florero Calma'}],
        total:1190,created_at:1700000000,expires_at:Date.now()/1000+900}));
      orders();
    }""")
    badges=p.locator('.order .badge')
    assert badges.all_text_contents()==['Reservado','Pago simulado','Enviado','Entregado','Cancelado','Reserva vencida']
    for width in tamaños(p):
        assert badges.evaluate_all("a=>new Set(a.map(x=>[getComputedStyle(x).backgroundColor,getComputedStyle(x).borderStyle,getComputedStyle(x).color].join('-'))).size===6")
        assert p.locator('dialog').evaluate("e=>e.scrollWidth<=e.clientWidth")
    p.evaluate("state.orders[0].expires_at=0")
    p.wait_for_selector('.order:first-child .badge[data-status=expired]')
    assert p.locator('.order-heading strong').first.inner_text()=="Pedido #99"
    p.reload()
    p.wait_for_selector("article")


def editar_busqueda(p):
    for w in tamaños(p):
        p.evaluate("filter('', 'lampara doradaa')")
        edit=p.locator(".edit-search")
        box=edit.bounding_box()
        assert box["height"]>=44 and box["y"]+box["height"]<=720
        assert p.locator(".empty .cta").is_visible()
        edit.click()
        q=p.locator('[name=q]')
        assert q.input_value()=="lampara doradaa"
        assert q.evaluate("el=>el===document.activeElement")
        q.fill("lampara")
        q.press("Enter")
        assert p.locator("article").count()==3
        p.click("#query button")


def publicar(a):
    a.set_viewport_size({"width":320,"height":720})
    for term in ("","sofa"):
        a.click('[data-key="toggle:20"]')
        a.wait_for_selector('[data-id="20"] .archived')
        a.fill('#findProduct',term)
        a.select_option('#visibility','off')
        a.click('[data-key="toggle:20"]')
        reveal=a.locator("#visibilityChange button")
        reveal.wait_for()
        message=a.locator("#visibilityChange [role=status]").inner_text()
        assert "Publicaste Sofá Costa" in message
        assert ("coincidencias" if term else "archivados") in message
        assert reveal.evaluate("e=>document.activeElement===e&&e.getBoundingClientRect().right<=innerWidth")
        reveal.click()
        assert a.input_value("#findProduct")==term
        assert a.input_value("#visibility")=="on"
        assert a.locator('[data-key="toggle:20"]').inner_text()=="Archivar"
        assert not reveal.count()
        a.click('[data-key="clearFilter"]')


def acceso_pedidos(p):
    import secrets
    p.set_viewport_size({"width":320,"height":720})
    link=p.locator('#myOrders')
    assert not link.is_visible()
    p.locator('.add').first.click()
    p.get_by_text("Ingresar para reservar",exact=True).click()
    p.get_by_text("Crear cuenta",exact=True).click()
    p.fill('[name=email]','loc@example.org')
    p.fill('[name=password]',secrets.token_urlsafe())
    p.click('.account-form .cta')
    p.get_by_text("Reservar por 15 minutos",exact=True).click()
    p.wait_for_selector('.reservation')
    p.click("#close")
    p.reload()
    link.wait_for()
    for w in [320,390]:
        p.set_viewport_size({"width":w,"height":720})
        box=link.bounding_box()
        assert box["height"]>=44 and box["width"]<=w and box["y"]<180
        assert "Reserva activa" in link.inner_text()
        assert p.locator("#count").inner_text()=="0"
    p.evaluate("state.orders[0].expires_at=Date.now()/1000+0.1;updateOrderLink()")
    p.wait_for_selector('#myOrders:not(.has-reservation)')
    link.click()
    p.wait_for_selector('.reservation')
    p.get_by_text("Cancelar reserva",exact=True).click()
    p.wait_for_selector('.order:has-text("Cancelado")')
    p.click("#close")
    assert link.inner_text()=="Mis pedidos →"
    p.evaluate("state.user.role='admin';updateOrderLink()")
    assert not link.is_visible()


if __name__=='__main__':
    with tienda() as (p,a):
        for i,fn,page in [(21,buscar,p),(22,inventario,a),(23,seguimiento,p),(24,editar_busqueda,p),(25,publicar,a),(26,acceso_pedidos,p)]:
            fn(page)
            print(i,fn.__name__,"OK")
