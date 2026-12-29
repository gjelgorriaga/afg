"""Ochenta ciclos reproducibles. Usa bases temporales y credenciales efímeras."""
import csv
import io
import unittest
from concurrent.futures import ProcessPoolExecutor
from test_afg import Tienda

def cycle(i):
    def scenario(t):
        admin,client=t.a,t.b
        t.administrador(admin)
        pid=i%20+1
        qty=i//20+1
        initial=qty+2
        price=1200+13*i
        cost=450+i
        t.enviar(admin,'admin/products',dict(id=pid,stock=initial,price=price,cost=cost))
        t.registro(client)
        t.carrito(client,t.producto(client,pid),qty)
        order=t.enviar(client,'checkout')['orders'][0]
        t.assertEqual(order['total'],qty*price)
        t.assertEqual(t.producto(admin,pid)['reserved'],qty)
        t.assertEqual(t.producto(admin,pid)['stock'],2)
        t.enviar(admin,'admin/products',dict(id=pid,price=price+100,cost=cost+1))
        route=f"orders/{order['id']}/"
        if qty==1:
            t.enviar(client,route+'cancel')
            t.assertEqual(t.producto(admin,pid)['stock'],initial)
            t.assertEqual(t.estado(admin)['metrics']['revenue'],0)
        else:
            t.enviar(client,route+'pay')
            for status in ['shipped','delivered'][:qty-2]:
                t.enviar(admin,f"admin/orders/{order['id']}",dict(status=status))
            t.assertEqual(t.estado(admin)['metrics']['profit'],qty*(price-cost))
            t.assertEqual(t.estado(admin)['metrics']['revenue'],qty*price)
            t.assertEqual(t.producto(admin,pid)['stock'],2)
        t.assertEqual(t.producto(admin,pid)['reserved'],0)
        t.enviar(admin,'admin/products',dict(id=pid,active=False))
        t.assertNotIn(pid,[p['id'] for p in t.estado(client)['products']])
        t.enviar(admin,'admin/products',dict(id=pid,active=True))
        t.assertTrue(t.producto(client,pid)['active'])
    class Ruta(Tienda):
        pass
    Ruta.test_ruta=scenario
    log=io.StringIO()
    result=unittest.TextTestRunner(stream=log).run(unittest.defaultTestLoader.loadTestsFromTestCase(Ruta))
    if not result.wasSuccessful():
        print(log.getvalue(),flush=True)
    return [i+1,i%20+1,1+i//20,['cancelación','pago','envío','entrega'][i//20],result.testsRun,len(result.errors)+len(result.failures)]

if __name__=='__main__':
    with ProcessPoolExecutor(7) as pool, open('revisiones.csv','w',encoding='utf-8-sig',newline='') as f:
        output=csv.writer(f)
        output.writerow(['Ciclo','Producto','Unidades','Flujo','Pruebas','Fallos'])
        failed=0
        for row in pool.map(cycle,range(80)):
            output.writerow(row)
            f.flush()
            failed+=row[-1]
        print('Fallos totales',failed)
        raise SystemExit(bool(failed))
