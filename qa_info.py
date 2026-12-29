"""Recorrido local de información, asistente y catálogo con base de datos efímera."""
import logging

from playwright.sync_api import expect

from estados import tienda, tamaños


def revisar_informacion(pagina, ancho):
    pagina.evaluate('window.scrollTo({top: document.body.scrollHeight, behavior: "instant"})')
    for identificador, contenido, titulo in [
        ("about", ".story", "Sobre nosotros"),
        ("faq", ".faq", "Preguntas frecuentes"),
    ]:
        enlace = pagina.locator(f'footer button[data-info="{identificador}"]')
        expect(enlace).to_be_visible()
        expect(enlace).to_have_accessible_name(titulo)
        assert enlace.evaluate("""boton => {
            const r = boton.getBoundingClientRect();
            const c = document.querySelector('#ask').getBoundingClientRect();
            return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight
              && (r.right <= c.left || c.right <= r.left || r.bottom <= c.top || c.bottom <= r.top)
        }"""), (ancho, titulo, "enlace fuera de pantalla o cubierto por el asistente")
        if ancho <= 390:
            enlace.tap()
        else:
            enlace.focus()
            enlace.press("Enter")
        panel = pagina.locator("#panel " + contenido).first
        expect(panel).to_be_visible()
        expect(pagina.locator("#panelTitle")).to_contain_text(titulo)
        expect(pagina.locator("#ask")).to_be_visible()
        for selector in ("#ask", "#assistant"):
            assert pagina.locator(selector).evaluate("""e=>{
                const r=e.getBoundingClientRect();
                return getComputedStyle(e).position==='fixed' &&
                       Math.abs(innerWidth-r.right-14)<1 && Math.abs(innerHeight-r.bottom-14)<1
            }"""), (ancho, selector)
            if selector=="#ask":
                pagina.click("#ask")
        pagina.keyboard.press("Escape")
        expect(panel).to_be_visible()
        assert panel.inner_text().strip()
        assert pagina.locator("dialog").evaluate("d=>d.scrollWidth<=d.clientWidth"), (ancho, titulo)
        if identificador == "about":
            imagen = panel.locator("img")
            expect(imagen).to_be_visible()
            imagen.evaluate("e=>e.decode()")
            assert imagen.evaluate("e=>e.naturalWidth>0")
            panel.locator('button[data-info="faq"]').click()
            expect(pagina.locator("#panel .faq")).to_be_visible()
            expect(pagina.locator("#panelTitle")).to_have_text("Preguntas frecuentes")
        if identificador == "faq":
            preguntas = pagina.locator("#panel .faq details")
            assert preguntas.count() >= 2
            for i in range(preguntas.count()):
                seccion = preguntas.nth(i)
                resumen = seccion.locator("summary")
                if seccion.evaluate("e=>e.open"):
                    resumen.press("Enter")
                resumen.press("Enter")
                assert seccion.evaluate("e=>e.open"), (ancho, i, "no abre")
                assert len(seccion.inner_text().strip()) > len(resumen.inner_text().strip())
                assert pagina.locator("dialog").evaluate("d=>d.scrollWidth<=d.clientWidth"), (ancho, i)
                resumen.press("Space")
                assert not seccion.evaluate("e=>e.open"), (ancho, i, "no cierra")
        pagina.keyboard.press("Escape")
        expect(pagina.locator("dialog")).to_be_hidden()
        expect(pagina.locator("#ask")).to_be_visible()
        expect(enlace).to_be_focused()


def revisar_asistente(pagina, admin, unidades):
    # Registro nuevo de prueba por cada ejecución de tienda(), sin datos comerciales.
    admin.evaluate("""async stock=>{await api('admin/products',{id:1,stock})}""", unidades)
    pagina.click("#ask")
    consulta = pagina.locator("#ask-form input")
    consulta.fill("Jarrón Arena")
    consulta.press("Enter")
    rotulo = {0:"Agotado",1:"1 disponible"}.get(unidades, f"{unidades} disponibles")
    respuesta = pagina.locator("#thread button").filter(has_text="Jarrón Arena").last
    expect(respuesta).to_contain_text(rotulo)
    respuesta.click()
    expect(pagina.locator("#assistant")).to_be_hidden()
    expect(pagina.locator("#panel .detail-frame .photo-stock")).to_have_text(rotulo)
    boton = pagina.locator("#panel .cta").first
    if unidades:
        expect(boton).to_be_enabled()
    else:
        expect(boton).to_be_disabled()
    pagina.click("#close")
    ficha = pagina.locator("article").filter(has_text="Jarrón Arena").first
    expect(ficha.locator(".photo-stock")).to_have_text(rotulo)
    expect(ficha.locator(".add")).to_have_count(int(unidades > 0))


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with tienda() as (cliente, administrador):
        for i, ancho in enumerate(tamaños(cliente)):
            revisar_informacion(cliente, ancho)
            for nombre,clase in [("Sobre nosotros","story"),("Preguntas frecuentes","faq")]:
                cliente.click("#ask")
                cliente.locator("#thread button").filter(has_text=nombre).first.click()
                expect(cliente.locator("#panel ."+clase)).to_be_visible()
                cliente.keyboard.press("Escape")
                expect(cliente.locator("#ask")).to_be_focused()
            revisar_asistente(cliente, administrador, [0, 1, 12][i % 3])
            print(f"{ancho} px · Información, preguntas, teclado, asistente y stock OK", flush=True)
