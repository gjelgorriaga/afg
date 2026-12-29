"""Pruebas de integración del asistente con datos temporales y dos sesiones."""
from estados import tienda
from playwright.sync_api import expect
import logging

def run(p,a):
    p.set_viewport_size(dict(width=320,height=620))
    q=p.locator
    requests=[]
    p.on('request',lambda r:requests.append(r) if '/api/' in r.url else None)
    def ask(text):
        if not q('#assistant').is_visible():p.click('#ask')
        q('#ask-form input').fill(text)
        q('#ask-form input').press('Enter')
        expect(q('#chat-status')).to_be_empty()
    def edit(**data):
        a.evaluate("async d=>await api('admin/products',{id:1,...d})",data)
        assert not a.locator('#error').count() or not a.locator('#error').first.inner_text()
    def reset():
        p.click('#reset-thread')
    def check(i,ok=True):
        assert ok,i
        assert q('#assistant').evaluate("e=>e.scrollWidth<=e.clientWidth&&e.getBoundingClientRect().bottom<=innerHeight")
        assert p.evaluate("state.cart.length===0 && state.orders.length===0")
        print(i,'OK',flush=True)
    with p.expect_response('**/api/catalog') as captured:
        ask('Jarrón Arena')
    response=captured.value
    data=response.json()
    assert set(data)=={'products'} and len(data['products'])==20
    assert all(set(x)=={'id','name','category','description','price','stock','image','dimensions','care','materials'} for x in data['products'])
    expect(q('.chat-product')).to_have_count(1)
    check(17,'cookie' not in response.request.all_headers() and 'set-cookie' not in response.all_headers())
    reset()
    count=len(requests)
    for message in ['ejemplo@example.org','mi clave es de prueba','1234 5678 9101 1121']:
        ask(message)
        assert message not in q('#thread').inner_text()
    check(18,len(requests)==count and not q('.mine').count() and 'privacidad' in q('#thread').inner_text())
    ask("hasta 2000 USD")
    check(19,'Solo filtro en pesos' in q('#thread').inner_text() and len(requests)==count)
    ask('hasta 1.490,50')
    check(20,'monto entero' in q('#thread').inner_text() and len(requests)==count)
    edit(category="Mis pedidos")
    reset()
    ask("Ver categorías")
    q('.chat-category').filter(has_text='Mis pedidos').click()
    expect(q('.chat-product')).to_have_count(1)
    check(21,'Jarrón Arena' in q('.chat-product').inner_text() and not q('dialog').is_visible())
    edit(price=1550,stock=0)
    q('.chat-product').click()
    expect(q('.chat-product')).to_have_count(2)
    check(22,q('.chat-product').first.is_disabled() and '1.550' in q('.chat-product').last.inner_text() and 'Agotado' in q('.chat-product').last.inner_text())
    q('.chat-product').last.click()
    p.wait_for_selector('.detail')
    edit(price=1620)
    ask('Precio y stock')
    expect(q('#panel > strong')).to_have_text('$ 1.620')
    check(23,q('#panel .cta').is_disabled() and 'Agotado' in q('.detail-frame').inner_text())
    edit(active=False)
    ask('Precio y stock')
    expect(q('#panel > strong')).to_have_text('Artículo retirado')
    check(24,q('#panel .cta').is_disabled() and not q('[data-favorite="1"]').count())
    p.keyboard.press('Escape')
    p.click('#close')
    p.wait_for_url('**/')
    p.route('**/api/catalog',lambda r:r.abort(),times=1)
    ask("Lámpara Alba")
    again=p.get_by_role('button',name='Reintentar consulta')
    expect(again).to_be_visible()
    assert q('.chat-product').count()==0
    again.click()
    expect(q('.chat-product')).to_have_count(1)
    check(25,'Lámpara Alba' in q('.chat-product').inner_text() and all(r.method=='GET' for r in requests))

if __name__=="__main__":
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    with tienda() as (p,a):
        run(p,a)
