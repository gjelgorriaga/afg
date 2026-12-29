"""Pruebas locales de comprobantes, entregas y consultas con imágenes sintéticas.

Ejecutar con python -m unittest -v qa_nuevo. Cada caso usa una base efímera.
"""
import io
import unittest

from PIL import Image

import test_afg


class CompraYAsesoria(unittest.TestCase):
    def setUp(self):
        self.t = test_afg.Tienda()
        self.addCleanup(self.t.doCleanups)
        self.t.setUp()
        self.ana, self.bea = self.t.a, self.t.b
        self.admin = self.t.app.test_client()
        self.visitante = self.t.app.test_client()

    @staticmethod
    def foto(i):
        buffer = io.BytesIO()
        with Image.new("RGB", (320, 240), (20 + i * 45, 100, 180)) as img:
            img.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer, f"ambiente-{i}.png"

    def asesorar(self, cliente, fotos=0, consentimiento=True, codigos=(200, 201)):
        datos = {
            "budget": "25000",
            "brief": "Quiero renovar el living con madera clara, una lámpara y una mesa auxiliar.",
            "photos": [self.foto(i) for i in range(fotos)],
        }
        if consentimiento:
            datos["consent"] = "yes"
        csrf = self.t.estado(cliente)["csrf"]
        with cliente.post("/api/advice", data=datos, content_type="multipart/form-data",
                          headers={"X-CSRF-Token": csrf}) as respuesta:
            self.assertIn(respuesta.status_code, codigos, respuesta.get_json(silent=True))
            return respuesta.get_json()

    def privado(self, cliente, url):
        with cliente.get(url) as respuesta:
            self.assertIn(respuesta.status_code, (401, 403, 404))
            self.assertFalse(respuesta.mimetype.startswith(("application/pdf", "image/")))

    def comprobar_pdf(self, url):
        with self.ana.get(url) as r:
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.mimetype, "application/pdf")
            modo = "attachment" if "?download=1" in url else "inline"
            self.assertTrue(r.headers["Content-Disposition"].startswith(modo))
            self.assertIn("no-store", r.headers.get("Cache-Control", ""))
            self.assertTrue(r.data.startswith(b"%PDF-"))
            self.assertTrue(r.data.rstrip().endswith(b"%%EOF"))

    def test_comprobante_privado_tras_pago(self):
        _, pedido = self.t.reserva()
        ruta = f"orders/{pedido['id']}"
        url = f"/api/{ruta}/invoice"
        with self.ana.get(url) as r:
            self.assertIn(r.status_code, (400, 403, 404, 409, 422))
        self.t.enviar(self.ana, ruta + "/pay")
        self.comprobar_pdf(url)
        self.comprobar_pdf(url + "?download=1")
        self.t.administrador(self.admin)
        self.privado(self.admin, url)
        self.t.registro(self.bea, "bea")
        self.privado(self.bea, url)
        self.privado(self.visitante, url)
        self.t.enviar(self.ana, "logout")
        self.privado(self.ana, url)

    def test_comprobante_despues_de_entrega(self):
        _, pedido = self.t.reserva()
        ruta = f"orders/{pedido['id']}"
        self.t.enviar(self.ana, ruta + "/pay")
        self.t.enviar(self.ana, ruta + "/delivery", {"method":"pickup", "address":""})
        self.t.administrador(self.admin)
        for estado in ("shipped", "delivered"):
            self.t.enviar(self.admin, "admin/" + ruta, {"status": estado})
            self.comprobar_pdf(f"/api/{ruta}/invoice")
            self.t.enviar(self.ana, ruta + "/delivery", {"method":"dac","address":"Domicilio ficticio 1234"}, (403,409,422))

    def test_retiro_sin_direccion(self):
        _, pedido = self.t.reserva()
        ruta = f"orders/{pedido['id']}"
        self.assertIsNone(pedido["delivery"])
        retiro = {"method": "pickup", "address": ""}
        self.t.enviar(self.ana, ruta + "/delivery", retiro, (403,409,422))
        self.t.enviar(self.ana, ruta + "/pay")
        self.t.enviar(self.ana, ruta + "/delivery", {"method":"dac","address":"Domicilio ficticio 1234"})
        self.t.enviar(self.ana, ruta + "/delivery", retiro)
        self.assertEqual(self.t.estado(self.ana)["orders"][0]["delivery"], retiro)

    def test_dac_solo_titular_y_administracion(self):
        _, pedido = self.t.reserva()
        ruta = f"orders/{pedido['id']}/delivery"
        self.t.enviar(self.ana, f"orders/{pedido['id']}/pay")
        entrega = {"method": "dac", "address": "Calle de prueba 1234, Montevideo"}
        self.t.registro(self.bea, "bea")
        self.t.enviar(self.bea, ruta, entrega, (403, 404))
        self.assertIsNone(self.t.estado(self.ana)["orders"][0]["delivery"])
        self.t.enviar(self.ana, ruta, entrega)
        self.assertEqual(self.t.estado(self.ana)["orders"][0]["delivery"], entrega)
        self.assertEqual(self.t.estado(self.bea)["orders"], [])
        self.t.administrador(self.admin)
        self.assertEqual(self.t.estado(self.admin)["orders"][0]["delivery"], entrega)

    def test_dac_requiere_direccion(self):
        _, pedido = self.t.reserva()
        self.t.enviar(self.ana, f"orders/{pedido['id']}/pay")
        self.t.enviar(self.ana, f"orders/{pedido['id']}/delivery",
                      {"method": "dac", "address": ""}, (400, 422))
        self.assertIsNone(self.t.estado(self.ana)["orders"][0]["delivery"])

    def test_asesoria_sin_fotos_y_respuesta(self):
        self.t.registro(self.ana)
        self.asesorar(self.ana)
        consultas = self.t.estado(self.ana)["advice"]
        self.assertEqual(len(consultas), 1)
        item = consultas[0]
        self.assertEqual(item["email"], "ana@example.org")
        self.assertEqual(item["budget"], 25000)
        self.assertEqual(item["photos"], 0)
        self.assertIn("lámpara", item["brief"])
        self.assertFalse(item["reply"])
        self.t.registro(self.bea, "bea")
        self.assertEqual(self.t.estado(self.bea)["advice"], [])
        self.assertFalse(self.t.estado(self.visitante).get("advice"))
        self.t.administrador(self.admin)
        self.assertEqual(self.t.estado(self.admin)["advice"][0]["id"], item["id"])
        ruta = f"admin/advice/{item['id']}"
        datos = {"reply": "Te sugiero ubicar la lámpara junto a la mesa auxiliar."}
        self.t.enviar(self.ana, ruta, datos, (403,))
        self.t.enviar(self.admin, ruta, datos)
        self.assertEqual(self.t.estado(self.ana)["advice"][0]["reply"], datos["reply"])
        self.assertEqual(self.t.estado(self.bea)["advice"], [])

    def test_cuatro_imagenes_privadas_en_orden(self):
        self.t.registro(self.ana)
        self.t.registro(self.bea, "bea")
        self.t.administrador(self.admin)
        self.asesorar(self.ana, 4)
        consulta = self.t.estado(self.ana)["advice"][0]
        self.assertEqual(consulta["photos"], 4)
        for i in range(4):
            with self.subTest(foto=i):
                ruta = f"/api/advice/{consulta['id']}/photo/{i}"
                self.privado(self.visitante, ruta)
                self.privado(self.bea, ruta)
                for cliente in (self.ana, self.admin):
                    with cliente.get(ruta) as r:
                        self.assertEqual(r.status_code, 200)
                        self.assertIn("no-store", r.headers.get("Cache-Control", ""))
                        self.assertTrue(r.mimetype.startswith("image/"))
                        with Image.open(io.BytesIO(r.data)) as foto:
                            self.assertEqual(foto.size, (320, 240))
                            self.assertAlmostEqual(foto.getpixel((0, 0))[0], 20+i*45, delta=5)

    def test_limite_de_fotos_sin_creacion_parcial(self):
        self.t.registro(self.ana)
        self.asesorar(self.ana, fotos=5, codigos=(400, 413, 422))
        self.assertFalse(self.t.estado(self.ana)["advice"])

    def test_asesoria_requiere_cliente_y_consentimiento(self):
        self.t.administrador(self.admin)
        for cliente in (self.admin, self.visitante):
            self.asesorar(cliente, codigos=(401, 403))
        self.t.registro(self.ana)
        self.asesorar(self.ana, fotos=1, consentimiento=False, codigos=(400, 422))
        self.assertFalse(self.t.estado(self.admin)["advice"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
