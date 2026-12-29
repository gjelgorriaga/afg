"""Pruebas de stock y asistencia local con inventario de ejemplo."""
from estados import tienda,tamaños

with tienda() as (p,a):
    for width in tamaños(p):
        p.evaluate("state.products.slice(0,4).forEach((x,i)=>x.stock=[0,1,12,9999][i]);render()")
        for i in range(4):
            card=p.locator('article').nth(i)
            badge=card.locator('.photo-stock')
            assert badge.evaluate("""b=>{
              const r=b.getBoundingClientRect(),pic=b.parentElement.getBoundingClientRect(),
                heart=b.closest('article').querySelector('.heart').getBoundingClientRect();
              return r.top>=pic.top && r.bottom<=pic.bottom && r.right<=pic.right && r.top>=heart.bottom && b.scrollWidth<=b.clientWidth
            }""")
            card.locator('.item').click()
            assert p.locator('.detail-frame .photo-stock').inner_text()==badge.inner_text()
            assert p.locator('.detail-frame .photo-stock').evaluate('b=>b.getBoundingClientRect().bottom<=b.parentElement.getBoundingClientRect().bottom')
            p.click('#close')
        p.evaluate('scrollTo({top:0,behavior:"instant"})')
        p.click('#ask')
        p.fill('#ask-form input','¿Hay jarrones?')
        p.keyboard.press('Enter')
        p.wait_for_selector('#thread button:has-text("Jarrón Arena")')
        assert p.locator('#assistant').evaluate('e=>e.scrollWidth<=e.clientWidth && e.getBoundingClientRect().bottom<=innerHeight')
        p.click('#thread button:has-text("Jarrón Arena")')
        p.click('#ask')
        p.click('#thread button:has-text("Precio y stock")')
        p.wait_for_selector('#thread button:has-text("Jarrón Arena")')
        assert p.locator('.detail-frame .photo-stock').inner_text() in p.locator('#thread').inner_text()
        p.keyboard.press('Escape')
        p.wait_for_selector('#assistant',state='hidden')
        assert p.locator('dialog').is_visible()
        p.click('#close')
        p.click('#ask')
        p.keyboard.press('Escape')
        assert p.evaluate('document.activeElement.id')=='ask'
        print(width,'OK')
    p.route('**/api/catalog',lambda r:r.abort())
    p.click('#ask')
    p.fill('#ask-form input','lámpara')
    p.keyboard.press('Enter')
    p.wait_for_selector('#thread :text("No pude verificar")')
