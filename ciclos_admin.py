"""Verificaciones de administración en un contexto de navegador y base temporales.
AFG_BROWSER=/ruta/chromium python -B ciclos_admin.py
"""
import secrets

from estados import tienda, tamaños


def ok(n, description):
    print(f"{n} · {description}", flush=True)


def setup(a):
    a.set_viewport_size(dict(width=320, height=720))
    assert a.evaluate("document.documentElement.scrollWidth<=innerWidth")


def section(a, index):
    a.click(f'[data-key="tab:{index}"]')
    a.wait_for_selector(f'nav [aria-current=page][data-key="tab:{index}"]')
    a.wait_for_function("!busy")


def access(p, a):
    p.goto(a.url)
    p.wait_for_selector("#reveal")
    setup(p)
    password = p.locator("#adminPassword")
    password.fill(secrets.token_urlsafe())
    p.click("#reveal")
    assert password.get_attribute("type") == "text"
    assert p.locator("#reveal").get_attribute("aria-pressed") == "true"
    p.fill("#auth [name=email]", "visitante@example.org")
    otp = p.locator("#auth [name=otp]")
    otp.evaluate("""el=>{
      const data=new DataTransfer();
      data.setData("text/plain","123 456");
      el.dispatchEvent(new ClipboardEvent("paste",{bubbles:true,clipboardData:data,cancelable:true}))
    }""")
    assert otp.input_value() == "123456"
    p.click("#auth button.solid")
    p.wait_for_selector("#authError:not(:empty)")
    assert password.get_attribute("type") == "password" and password.input_value() == ""
    ok(26,"El control Mostrar vuelve a ocultar la contraseña al fallar")
    assert otp.input_value() == ""
    ok(27,"El código pegado con espacio conserva sus seis dígitos y se vacía tras el error")
    p.goto(a.url.split("/admin")[0])
    p.wait_for_selector("article")


def nav(a):
    setup(a)
    section(a, 3)
    assert a.title().startswith("Clientes") and a.locator("nav [aria-current]").count() == 1
    a.locator(".skip").focus()
    a.keyboard.press("Enter")
    assert a.locator("#section-title:focus").inner_text()=="Clientes"
    ok(28,"El título, la sección activa y el enlace de salto coinciden")
    section(a, 0)
    a.locator("[data-key=reload]").press("Enter")
    a.wait_for_selector("#msg:visible")
    assert a.locator("[data-key=reload]:focus").count()==1
    assert a.locator(".refresh small").inner_text().split()[-1] in a.locator("#msg").inner_text()
    ok(29,"La actualización confirma hora y mantiene el foco")


def metrics(a):
    assert a.locator("[data-key=export]").is_disabled()
    a.evaluate("""()=>{
      const items=[{product_id:3,name:"Jarrón",quantity:1,price:200,cost:250},
                   {product_id:7,name:"Jarrón",quantity:2,price:200,cost:250}];
      state.orders=[{id:1,status:"paid",created_at:Date.now()/1000-2*86400,items,total:600}];
      state.products[1].stock=0;
      render()
    }""")
    for width in tamaños(a):
        rows = a.locator(".ranked")
        assert rows.count()==2 and "#7" in rows.first.inner_text()
        assert rows.locator("progress").evaluate_all("(ps)=>ps.map(p=>p.value)") == [2,1]
    ok(30,"Productos homónimos conservan cantidades independientes")
    assert "Pérdida bruta" in a.locator(".margin-rate.loss").inner_text()
    assert "25 %" in a.locator(".margin-rate").inner_text()
    ok(31,"Un costo mayor que la venta marca la pérdida del 25 %")
    assert "Agotado" in a.locator(".replenishment").first.inner_text()
    assert a.locator(".replenishment").first.locator("[data-key='edit:2']").count()==1
    ok(32,"La reposición comienza por el producto agotado")
    a.locator("#period").focus()
    a.select_option("#period", "1")
    assert a.locator("#period:focus").count()==1
    assert not a.locator(".margin-rate").count() and a.locator("[data-key=export]").is_disabled()
    a.select_option("#period", "7")
    with a.expect_download() as download:
        a.click("[data-key=export]")
    assert download.value.suggested_filename=="ventas-7d.csv"
    assert len(download.value.path().read_text(encoding="utf-8-sig").splitlines())==2
    ok(33,"La exportación respeta el período y no genera archivos vacíos")
    a.reload()
    a.wait_for_selector("#period")


def inventory(a):
    setup(a)
    section(a, 1)
    a.evaluate("state.products[0].stock=0; render()")
    rows = a.locator("#inventory [data-id]:visible")
    a.select_option("#stockChoice","zero")
    assert rows.count()==1 and rows.get_attribute("data-id")=="1"
    a.select_option("#stockChoice","low")
    assert rows.count()==4 and not rows.first.locator("[data-key^='down:']").is_visible()
    ok(34,"Filtros de agotados y reposición, sin reordenamiento parcial")
    a.select_option("#categoryChoice","Objetos")
    a.fill("#findProduct","jarron")
    assert rows.count()==1
    a.select_option("#visibility","off")
    assert rows.count()==0
    a.click("[data-key=clearFilter]")
    assert rows.count()==20 and a.input_value("#categoryChoice")==""
    ok(35,"Categoría combinada con texto, estado y disponibilidad")
    a.locator('[data-key="down:1"]').press("Enter")
    a.wait_for_selector('[data-key="down:1"]:focus')
    assert "Posición 2 de 20" in a.locator("#msg").inner_text()
    assert rows.nth(1).get_attribute("data-id")=="1"
    ok(36,"Una flecha mueve el producto y recupera el foco en la posición nueva")
    for width in tamaños(a):
        arrows=a.locator('#inventory button[data-key^="up:"],#inventory button[data-key^="down:"]')
        assert arrows.evaluate_all("""items=>items.length===38 && items.every(e=>e.getAttribute('aria-label')?.length>6 && e.offsetWidth>=44 && e.offsetHeight>=44)""")
        assert rows.evaluate_all("rows=>rows.every(r=>r.scrollWidth<=r.clientWidth)")
    ok(37,"Las 38 flechas tienen nombre contextual y al menos 44 píxeles por lado")


def editor(a):
    setup(a)
    a.click('[data-key="edit:1"]')
    a.fill('#product [name=price]',"100")
    a.fill('#product [name=cost]',"120")
    assert "-20 %" in a.locator("#marginPreview.loss").inner_text()
    a.fill('#product [name=cost]',"80")
    assert not a.locator("#marginPreview.loss").count()
    assert "20 %" in a.locator("#marginPreview").inner_text()
    ok(38,"El margen por unidad responde a precio y costo sin guardar")
    a.fill('#product [name=description]',"Á"*1200)
    assert a.locator("#length").inner_text()=="1200 / 1.200"
    assert a.locator("#product textarea").get_attribute("aria-describedby")=="length"
    ok(39,"Descripción de longitud máxima con contador vinculado")
    a.fill('#product [name=name]',"   ")
    a.fill('#product [name=stock]',"10000001")
    assert a.locator("#product").evaluate("f=>f.elements.name.validity.customError && f.elements.stock.validity.rangeOverflow")
    a.fill('#product [name=name]',"Nuevo")
    a.fill('#product [name=stock]',"10000000")
    assert a.locator("#product").evaluate("f=>f.checkValidity()")
    ok(40,"Validación local de espacios y máximo de unidades")
    a.once("dialog",lambda d:d.dismiss())
    a.keyboard.press("Escape")
    assert a.locator("dialog").is_visible() and a.input_value('#product [name=name]')=="Nuevo"
    a.once("dialog",lambda d:d.accept())
    a.click('[data-key="close"]')
    assert not a.locator("dialog").is_visible()
    ok(41,"Los cambios pendientes sobreviven al cancelar el descarte")
    a.click('[data-key="edit:1"]')
    a.set_input_files("#image","static/photos/1.webp")
    a.wait_for_function("document.querySelector('#preview').naturalWidth>0 && pending?.name==='1.webp'")
    a.set_input_files("#image",dict(name="aviso.txt",mimeType="text/plain",buffer=b"archivo de prueba"))
    assert a.locator("#preview").is_hidden() and a.evaluate("pending===undefined")
    assert a.locator("#error").inner_text().startswith("Elegí una foto")
    ok(42,"Un segundo archivo inválido anula la selección previa")
    a.once("dialog",lambda d:d.accept())
    a.keyboard.press("Escape")
    a.click('[data-key="copy:1"]')
    assert a.input_value("#product [name=name]")=="Copia de Jarrón Arena"
    assert a.input_value("#product [name=stock]")=="0"
    assert not a.is_checked("#product [name=active]")
    assert a.locator("dialog").get_attribute("data-editing")==""
    ok(43,"El duplicado comienza sin publicar, sin identificador y sin stock")
    for width in tamaños(a):
        for edge in ("0","e.scrollHeight"):
            a.locator("dialog").evaluate(f"e=>e.scrollTop={edge}")
            assert a.locator(".saveBar button").evaluate("""e=>{
              const r=e.getBoundingClientRect();
              return r.top>0 && r.bottom<=innerHeight && document.elementFromPoint(r.left+10,r.top+12)===e
            }""")
            assert a.locator("dialog").evaluate("e=>e.scrollWidth<=e.clientWidth")
    a.keyboard.press("Escape")
    ok(44,"Guardar sigue visible al inicio y final de la ficha en cinco anchos")


def operations(p,a):
    for email, count, product in [("primera@example.org",2,1),("otra@example.org",1,20)]:
        p.evaluate("""async ([email,password,n,id])=>{
          if (state.user) await api("logout",{});
          await api("register",{email,password});
          for(let i=0;i<n;i++){
            await api("cart",{product_id:id,quantity:1});
            await api("checkout",{});
            await api("orders/"+state.orders[0].id+"/pay",{});
          }
        }""",[email,secrets.token_urlsafe(),count,product])
    setup(a)
    section(a,2)
    cards = a.locator(".order-card:visible")
    assert cards.count()==3
    a.fill("#orderQuery","#2")
    assert cards.count()==1 and cards.get_attribute("data-order")=="2"
    a.fill("#orderQuery","ninguno")
    assert not cards.count() and "No encontramos" in a.locator("#orderMatches").inner_text()
    a.fill("#orderQuery","")
    ok(45,"Búsqueda por número exacto con recuperación de resultado vacío")
    a.evaluate("""()=>{state.orders[0].items[0].name="M".repeat(100);render()}""")
    for width in tamaños(a):
        line=a.locator(".order-line").first
        assert line.evaluate("""e=>e.scrollWidth<=e.clientWidth &&
           (e.firstChild.getBoundingClientRect().right<=e.lastChild.getBoundingClientRect().left ||
            e.firstChild.getBoundingClientRect().bottom<=e.lastChild.getBoundingClientRect().top)""")
    ok(46,"El importe se mantiene visible junto a nombres de cien caracteres")
    messages=[]
    def reject(d):
        messages.append(d.message)
        d.dismiss()
    a.once("dialog",reject)
    a.click("[data-key='shipped:3']")
    assert "envío" in messages[0] and "#3" in messages[0]
    assert a.locator("[data-order='3'] [data-status=paid]").count()==1
    ok(47,"La confirmación identifica pedido y operación y admite volver sin cambios")
    section(a,3)
    a.select_option("#buyerRanking","count")
    assert a.locator(".buyerOrders").first.inner_text()=="primera@example.org"
    a.select_option("#buyerRanking","amount")
    assert a.locator(".buyerOrders").first.inner_text()=="otra@example.org"
    ok(48,"Frecuencia y monto total generan órdenes distintos")
    a.locator(".buyerOrders").last.click()
    assert cards.count()==2
    assert cards.locator(".order-owner").all_inner_texts()==["primera@example.org"]*2
    assert a.locator("#orderQuery:focus").count()==1
    ok(49,"El enlace de una compradora lleva a sus dos pedidos")
    section(a,4)
    a.fill("#auditQuery","pago simulado")
    events = a.locator(".audit-row:visible")
    assert events.count()==3
    a.fill("#auditQuery","no coincide")
    assert events.count()==0 and "Sin eventos" in a.locator("#auditMatches").inner_text()
    a.fill("#auditQuery","")
    assert events.count()>3
    ok(50,"La búsqueda de actividad separa pagos del resto de acciones")


if __name__ == "__main__":
    with tienda() as (buyer,admin):
        access(buyer,admin)
        nav(admin)
        metrics(admin)
        inventory(admin)
        editor(admin)
        operations(buyer,admin)
