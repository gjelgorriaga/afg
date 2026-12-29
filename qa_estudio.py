"""Prueba focalizada del asesoramiento, el PDF y la entrega en una tienda temporal."""
import secrets
from estados import tienda

def probar(p, a):
    for w,h in [(1360,860),(320,720)]:
        p.set_viewport_size(dict(width=w,height=h))
        assert p.locator(".photo").first.bounding_box()["y"] < min(725,h-80)
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    p.click(".studio-invite button")
    p.get_by_text("Crear cuenta",exact=True).click()
    p.fill("[name=email]","estudio@example.org")
    p.fill("[name=password]",secrets.token_urlsafe())
    p.click(".account-form .cta")
    p.fill("[name=brief]","Renovar el living")
    p.fill("[name=budget]","25000")
    files=[f"static/photos/{i}.webp" for i in range(1,6)]
    upload=p.locator(".studio-form input[type=file]")
    upload.set_input_files(files)
    assert not p.locator(".studio-pics img").count()
    upload.set_input_files(files[:4])
    assert p.locator(".studio-pics img").count()==4
    p.check("[name=consent]")
    p.click(".studio-form .studio-button")
    p.locator(".studio-case").wait_for()
    a.click('[data-key="tab:5"]')
    a.wait_for_function("()=>[...document.querySelectorAll('.studio-case img')].filter(i=>i.naturalWidth).length===4")
    a.fill("[name=reply]","Proponemos cortinas de lino")
    a.click(".studio-response button")
    a.get_by_text("Actualizar propuesta").wait_for()
    p.click("#close")
    p.click(".studio-invite button")
    p.get_by_text("Proponemos cortinas de lino").wait_for()
    p.click("#close")
    p.locator(".add").first.click()
    p.get_by_text("Reservar por 15 minutos",exact=True).click()
    p.get_by_text("Simular pago",exact=True).click()
    with p.expect_download() as download:
        p.locator(".receipt-links a").last.click()
    assert download.value.path().read_bytes().startswith(b"%PDF")
    for method in ["pickup","dac"]:
        if method=="dac":
            p.get_by_text("Cambiar entrega").click()
        p.check(f".delivery-options [value={method}]")
        if method=="dac":
            p.fill(".delivery-options textarea","Calle de prueba 123, Centro, Montevideo")
        p.click(".delivery-options .studio-button")
        p.locator(".delivery-info").filter(has_text="Elección guardada").wait_for()
    a.click('[data-key="tab:2"]')
    a.get_by_text("Calle de prueba",exact=False).first.wait_for()

if __name__=="__main__":
    with tienda() as pages:
        probar(*pages)
