"""Comprobar reutilización del catálogo, caché y acceso a ambientes."""
from estados import tienda
from playwright.sync_api import expect
import logging
logging.getLogger('werkzeug').setLevel(logging.WARNING)
with tienda() as (p,a):
    p.set_viewport_size(dict(width=1360,height=940))
    assert p.evaluate("""()=>{
      if(grid.childNodes.length!==20) return false;
      const original=Array.from(grid.children);
      render();
      if(!original.every(e=>e.isConnected))return false;
      state.cart=[{product_id:1,quantity:1}];
      render();
      return !original[0].isConnected && original.slice(1).every(e=>e.isConnected);
    }""")
    p.click('#room-look')
    expect(p.locator('.search-preview strong')).to_contain_text("Living")
    for route in ['/api/catalog','/api/state']:
        assert 'no-store' in p.request.get(p.url.rstrip('/')+route).headers['cache-control']
    assert 'max-age=86400' in p.request.get(p.url+'static/photos/hero.webp').headers['cache-control']
print('OK')
