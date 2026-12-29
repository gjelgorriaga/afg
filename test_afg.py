"""Pruebas funcionales sin red, sin pagos y con una base temporal por caso."""
import io
import os
import secrets
import sqlite3
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import pyotp
from PIL import Image


class Tienda(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.db = str(Path(carpeta.name) / 'prueba.sqlite')
        self.admin = 'admin@example.org'
        self.password = secrets.token_urlsafe(22)
        self.key = pyotp.random_base32()
        env = patch.dict(os.environ, AFG_ADMIN_EMAIL=self.admin,
                         AFG_ADMIN_PASSWORD=self.password, AFG_ADMIN_TOTP=self.key)
        env.start()
        self.addCleanup(env.stop)
        from server import create_app
        self.app = create_app(self.db)
        self.app.testing = True
        self.a = self.app.test_client()
        self.b = self.app.test_client()

    def estado(self, cliente):
        r = cliente.get('/api/state')
        self.assertEqual(r.status_code, 200)
        return r.get_json()

    def enviar(self, cliente, recurso, datos=None, permite=(200, 201)):
        csrf = self.estado(cliente)['csrf']
        r = cliente.post('/api/' + recurso, json=datos or {}, headers={'X-CSRF-Token': csrf})
        self.assertIn(r.status_code, permite, f'{recurso} / {r.get_json().get("error", "")}')
        return r.get_json()

    def registro(self, cliente, nombre='ana'):
        return self.enviar(cliente, 'register', {'email': nombre+'@example.org', 'password':self.password})

    def administrador(self, cliente):
        return self.enviar(cliente, 'login', {'email':self.admin, 'password':self.password,
                                                'otp':pyotp.TOTP(self.key).now()})

    def producto(self, cliente, id_producto=None):
        return next(p for p in self.estado(cliente)['products']
                    if (p['id'] == id_producto if id_producto is not None else p['stock'] > 0))

    def carrito(self, cliente, p, cantidad=1):
        return self.enviar(cliente, 'cart', {'product_id':p['id'], 'quantity':cantidad})

    def reserva(self):
        self.registro(self.a)
        p = self.producto(self.a)
        self.carrito(self.a, p)
        pedido = self.enviar(self.a, 'checkout')['orders'][0]
        return p, pedido

    def test_restauracion_invalida_sesion(self):
        from server import create_app
        import shutil
        _, pedido = self.reserva()
        self.enviar(self.a, f"orders/{pedido['id']}/pay")
        anterior = self.a.get_cookie('afg_sid').value
        copia = self.db + '.restaurada'
        shutil.copyfile(self.db, copia)
        cliente = create_app(copia).test_client()
        cliente.set_cookie('afg_sid', anterior)
        e = self.estado(cliente)
        self.assertIsNone(e['user'])
        self.assertEqual(e['orders'], [])
        e = self.enviar(cliente, 'login', dict(email='ana@example.org',password=self.password))
        self.assertEqual(e['orders'][0]['id'], pedido['id'])
        self.assertEqual(e['orders'][0]['status'], 'paid')

    def test_catalogo_publico(self):
        e = self.estado(self.a)
        self.assertIsNone(e['user'])
        self.assertEqual(len(e['products']), 20)
        self.assertTrue(all('cost' not in p for p in e['products']))
        self.assertFalse(e['orders'])

    def test_sesion_y_cabeceras(self):
        r = self.a.get('/api/state')
        self.assertIn('no-store', r.headers['Cache-Control'])
        self.assertIn('HttpOnly', r.headers['Set-Cookie'])
        self.assertIn('SameSite=', r.headers['Set-Cookie'])
        with self.a.get('/') as pagina:
            self.assertIn('Content-Security-Policy', pagina.headers)
        inicial = self.a.get_cookie('afg_sid').value
        registrado = self.registro(self.a)
        self.assertEqual(registrado['user']['role'], 'customer')
        self.assertNotEqual(inicial, self.a.get_cookie('afg_sid').value)
        self.enviar(self.a, 'logout')
        self.assertIsNone(self.estado(self.a)['user'])

    def test_modificacion_requiere_csrf(self):
        p = self.producto(self.a)
        r = self.a.post('/api/cart', json={'product_id':p['id'], 'quantity':1})
        self.assertIn(r.status_code, (400, 403))
        self.assertFalse(self.estado(self.a)['cart'])

    def test_admin_segundo_factor(self):
        self.enviar(self.a, 'login', {'email': self.admin,'password':self.password}, (400, 401, 403))
        self.assertIsNone(self.estado(self.a)['user'])
        self.assertEqual(self.administrador(self.a)['user']['role'], 'admin')

    def test_permisos_catalogo(self):
        p = self.producto(self.a)
        cambio = {'id':p['id'], 'active':False}
        self.enviar(self.a, 'admin/products', cambio, (401, 403))
        self.registro(self.a)
        self.enviar(self.a, 'admin/products', cambio, (401, 403))
        self.assertEqual(self.producto(self.a, p['id']), p)
        self.administrador(self.b)
        self.enviar(self.b, 'admin/products', cambio)
        self.assertNotIn(p['id'], [x['id'] for x in self.estado(self.a)['products']])

    def test_imagen_administrativa(self):
        e = self.administrador(self.a)
        p = self.producto(self.a)
        datos = io.BytesIO()
        imagen = Image.new('RGB', (320, 240), '#ab9060')
        imagen.save(datos, format='PNG')
        datos.seek(0)
        r = self.a.post(f"/api/admin/products/{p['id']}/image", data={'image':(datos, 'prueba.png')},
                        headers={'X-CSRF-Token':e['csrf']})
        self.assertEqual(r.status_code, 200)
        url = self.producto(self.b, p['id'])['image']
        r = self.b.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, 'image/jpeg')
        with Image.open(io.BytesIO(r.data)) as salida:
            self.assertEqual(salida.format, 'JPEG')
            self.assertFalse(salida.getexif())

    def test_vencimiento_administrativo(self):
        self.administrador(self.a)
        conn = sqlite3.connect(self.db)
        try:
            with conn:
                conn.execute('UPDATE sessions SET seen=? WHERE uid IS NOT NULL', (int(time.time())-901,))
        finally:
            conn.close()
        self.assertIsNone(self.estado(self.a)['user'])

    def test_checkout_requiere_cuenta(self):
        p = self.producto(self.a)
        self.carrito(self.a, p)
        self.enviar(self.a, 'checkout', permite=(401, 403))
        self.assertEqual(self.producto(self.b, p['id'])['stock'], p['stock']-1)

    def test_pedido_privado(self):
        p, pedido = self.reserva()
        self.registro(self.b, 'bea')
        self.assertFalse(self.estado(self.b)['orders'])
        for accion in ('pay', 'cancel'):
            self.enviar(self.b, f"orders/{pedido['id']}/{accion}", permite=(403,404))
        self.assertEqual(self.estado(self.a)['orders'][0]['status'], 'reserved')
        self.assertEqual(self.producto(self.b, p['id'])['stock'], p['stock'] - 1)

    def test_cancelacion_restituye_stock(self):
        p, pedido = self.reserva()
        self.assertAlmostEqual(pedido['expires_at'] - time.time(), 900, delta=5)
        e = self.enviar(self.a, f"orders/{pedido['id']}/cancel")
        self.assertEqual(e['orders'][0]['status'], 'cancelled')
        self.assertEqual(self.producto(self.a, p['id'])['stock'], p['stock'])

    def test_reserva_vencida(self):
        p, pedido = self.reserva()
        conn = sqlite3.connect(self.db)
        try:
            with conn:
                conn.execute('UPDATE orders SET expires_at=? WHERE id=?', (int(time.time())-1, pedido['id']))
        finally:
            conn.close()
        self.assertEqual(self.estado(self.a)['orders'][0]['status'], 'expired')
        self.assertEqual(self.producto(self.a, p['id'])['stock'], p['stock'])

    def test_pago_simulado(self):
        p, pedido = self.reserva()
        self.assertEqual(pedido['total'], p['price'])
        self.assertNotIn('cost', pedido['items'][0])
        e = self.enviar(self.a, f"orders/{pedido['id']}/pay")
        self.assertEqual(e['orders'][0]['status'], 'paid')
        self.assertEqual(self.producto(self.a, p['id'])['stock'], p['stock']-1)
        self.assertFalse(e['cart'])

    def test_reservas_simultaneas(self):
        inicial = self.app.test_client()
        self.administrador(inicial)
        p = self.producto(self.a)
        self.enviar(inicial, 'admin/products', {'id':p['id'], 'stock':1})
        clientes = (self.a, self.b)
        for cliente, nombre in zip(clientes, ('ana', 'bea')):
            self.registro(cliente, nombre)
        barrera = Barrier(2, timeout=10)
        def confirmar(cliente):
            token = self.estado(cliente)['csrf']
            barrera.wait()
            return cliente.post('/api/cart', json={'product_id':p['id'],'quantity':1}, headers={'X-CSRF-Token': token}).status_code
        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            estados = sorted(ejecutor.map(confirmar, clientes))
        self.assertIn(estados[0], (200, 201))
        self.assertIn(estados[1], (400,409,422))
        self.assertEqual(sum(len(self.estado(c)['cart']) for c in clientes), 1)
        ganador=next(c for c in clientes if self.estado(c)['cart'])
        self.enviar(ganador,'checkout')
        self.assertEqual(sum(len(self.estado(c)['orders']) for c in clientes), 1)
        self.assertEqual(self.producto(inicial, p['id'])['stock'], 0)

    def test_carrito_restaura_stock_y_vencimiento(self):
        p = self.producto(self.a)
        state = self.carrito(self.a,p,2)
        self.assertEqual(self.producto(self.b,p['id'])['stock'],p['stock']-2)
        expires = state['cart'][0]['expires_at']
        state = self.carrito(self.a,p,1)
        self.assertEqual(state['cart'][0]['expires_at'],expires)
        self.assertEqual(self.producto(self.b,p['id'])['stock'],p['stock']-1)
        self.carrito(self.a,p,0)
        self.assertEqual(self.producto(self.b,p['id'])['stock'],p['stock'])
        self.carrito(self.a,p,2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE cart SET expires_at=?", (int(time.time())-1,))
        catalog=self.b.get('/api/catalog').get_json()
        self.assertEqual(next(x for x in catalog['products'] if x['id']==p['id'])['stock'],p['stock'])
        self.assertFalse(self.estado(self.a)['cart'])

    def test_carrito_login_y_logout(self):
        p=self.producto(self.a)
        first=self.carrito(self.a,p,2)
        state=self.registro(self.a)
        self.assertEqual(state['cart'],first['cart'])
        self.enviar(self.a,'logout')
        self.assertEqual(self.producto(self.b,p['id'])['stock'],p['stock'])

    def test_carritos_aislados_y_datos_invalidos(self):
        p=self.producto(self.a)
        self.carrito(self.a,p,p['stock'])
        self.enviar(self.b,'cart',{'product_id':p['id'],'quantity':1},permite=(409,))
        for qty in (-1,100,"1 OR 1=1",True):
            self.enviar(self.b,'cart',{'product_id':p['id'],'quantity':qty},permite=(400,))
        self.carrito(self.b,p,0)
        self.assertEqual(self.producto(self.b,p['id'])['stock'],0)
        self.assertFalse(self.estado(self.b)['cart'])
        self.assertEqual(self.estado(self.a)['cart'][0]['quantity'],p['stock'])


if __name__ == '__main__':
    unittest.main()
