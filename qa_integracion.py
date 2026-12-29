"""Comprueba la ficha y los retornos entre paneles usando una base de muestra."""
import logging
from playwright.sync_api import expect
from estados import tienda

def comprobar(p,a):
    for page in (p,a):
        page.set_viewport_size(dict(width=360,height=760))
    p.locator('.item').first.click()
    assert not p.locator('.specifications').count()
    p.click('#close')
    a.click('[data-key="tab:1"]')
    a.click('[data-key="edit:1"]')
    a.click('.spec-editor summary')
    fields={'dimensions':'18 × 30 cm','materials':'Cerámica de prueba','care':'Limpiar con paño suave.'}
    for name,v in fields.items():
        a.fill(f'[name="{name}"]',v)
    a.click('.saveBar .solid')
    a.wait_for_selector('dialog',state='hidden')
    p.reload()
    p.click('[data-open="search"]')
    p.fill('[name=q]','jarrón')
    p.locator('.search-result').first.click()
    expect(p.locator('.specifications dd')).to_have_text(list(fields.values()))
    assert p.locator('dialog').evaluate('d=>d.scrollWidth<=d.clientWidth')
    with p.expect_popup() as popup:
        p.evaluate('window.open("/");void 0')
    other=popup.value
    other.click('[data-favorite="1"]')
    expect(p.locator('.detail-favorite')).to_have_text("Quitar de favoritos")
    other.close()
    p.go_back()
    expect(p.locator('[name=q]')).to_have_value('jarrón')
    expect(p.locator('.search-result').first).to_be_focused()
    p.click('#close')
    p.click('[data-open="account"]')
    p.locator('[name=password]').press('Tab')
    expect(p.locator('.reveal')).to_be_focused()
    p.keyboard.press('Tab')
    expect(p.locator('.account-form .cta')).to_be_focused()
    print('OK · Editor, ficha, favoritos entre pestañas, búsqueda y teclado')

if __name__=="__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with tienda() as (p,a):
        comprobar(p,a)
