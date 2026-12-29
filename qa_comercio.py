"""Casos locales reproducibles. La app y la base se crean de cero en cada caso."""
import sqlite3
import unittest
from unittest.mock import patch
from contextlib import closing
import test_afg

cases = []
def case(name, run):
    cases.append((name, run))

def rejected(t,client,path,data,status=400):
    before=t.estado(client)
    t.enviar(client,path,data,(status,))
    after=t.estado(client)
    for k in ("products","cart","orders","user"):
        t.assertEqual(before[k],after[k],k)

def cart(t,field,value):
    d=dict(product_id=1,quantity=1)
    d[field]=value
    rejected(t,t.a,"cart",d)

for field, values in [("quantity",[-1,100,1.5,True,None,"1",[],{}]),
                      ("product_id",[0,-1,10000001,1.5,False,None,"1",[]])]:
    for value in values:
        case(f"Carrito · rechazar {field} de tipo {type(value).__name__} ({value})",
             lambda t,f=field,v=value:cart(t,f,v))

def money(t,route,key):
    t.registro(t.a)
    p=t.producto(t.a)
    t.carrito(t.a,p)
    body={key:0}
    if route=="cart":
        body.update(product_id=p["id"],quantity=1)
    if route=="pay":
        o=t.enviar(t.a,'checkout')['orders'][0]
        route=f"orders/{o['id']}/pay"
    rejected(t,t.a,route,body)

for route in ("cart","checkout","pay"):
    for key in ("price","total","discount","cost"):
        case(f"Importes · {route} solo admite sus campos, excluye {key}",
             lambda t,r=route,k=key:money(t,r,k))

def roles(t,role,route):
    if role=="cliente": t.registro(t.a)
    rejected(t,t.a,route,{},403)

for role in ("visitante","cliente"):
    for route in ("admin/products","admin/reorder","admin/orders/1","admin/products/1/image"):
        case(f"Permisos · {role} sin acceso a {route}",lambda t,r=role,a=route:roles(t,r,a))

def product(t,k,v):
    t.administrador(t.a)
    rejected(t,t.a,"admin/products",{"id":1,k:v})

for key,values in dict(name=[" ",None,"a"*101],category=[" ",False,"x"*61],
                       description=[1,"x"*1201],price=[0,-1,False,0.5],
                       cost=[-1,"10"],stock=[-1,True],active=[1,"sí"]).items():
    for i,v in enumerate(values):
        why=f"{len(v)} caracteres" if isinstance(v,str) and len(v)>10 else repr(v)
        case(f"Catálogo · {key} rechaza {why}",lambda t,k=key,x=v:product(t,k,x))

def order(t,begin,end):
    p,o=t.reserva()
    oid=o["id"]
    t.administrador(t.b)
    def step(status,expected):
        if status in ("pay","cancel"):
            return t.enviar(t.a,f"orders/{oid}/{status}",{},(expected,))
        return t.enviar(t.b,f"admin/orders/{oid}",dict(status=status),(expected,))
    if begin in ("paid","shipped","delivered"): step("pay",200)
    if begin in ("shipped","delivered"): step("shipped",200)
    if begin=="delivered": step("delivered",200)
    if begin=="cancelled": step("cancel",200)
    before=t.estado(t.a)
    t.assertEqual(before["orders"][0]["status"],begin)
    step(end,409)
    after=t.estado(t.a)
    t.assertEqual(after["orders"],before["orders"])
    t.assertEqual(after["products"],before["products"])
    t.assertIs(after["orders"][0]["fulfillment_authorized"],False)

for start,ends in dict(reserved=["shipped","delivered"],paid=["pay","cancel","delivered"],
                       cancelled=["pay","cancel","shipped"],shipped=["shipped","pay"],delivered=["shipped","delivered"]).items():
    for end in ends:
        case(f"Pedidos · bloquear transición {start} a {end}",lambda t,s=start,e=end:order(t,s,e))

def inventory(t,field,value):
    t.registro(t.a)
    for pid in [1,2]: t.carrito(t.a,t.producto(t.a,pid))
    with closing(sqlite3.connect(t.db)) as db,db:
        if field=="price":
            db.execute("UPDATE products SET price=? WHERE id=2",(value,))
        elif field=="stock":
            db.execute("UPDATE products SET stock=? WHERE id=2",(value,))
        elif field=="active":
            db.execute("UPDATE products SET active=? WHERE id=2",(value,))
        elif field=="quantity":
            db.execute("UPDATE cart SET quantity=? WHERE product_id=2",(value,))
        else:
            raise ValueError(field)
    rejected(t,t.a,"checkout",{},409)

for key,values in dict(price=[0,-1,None,0.5],stock=[0],active=[0],quantity=[0,-1,100,0.5]).items():
    for v in values:
        case(f"Atomicidad · revertir ambas líneas si {key} vale {v} en la segunda",
             lambda t,k=key,x=v:inventory(t,k,x))

def lock(t):
    t.registro(t.a)
    t.carrito(t.a,t.producto(t.a))
    before=t.estado(t.a)
    exc=sqlite3.OperationalError("base temporalmente ocupada")
    exc.sqlite_errorcode=sqlite3.SQLITE_BUSY
    with patch("server.connect",side_effect=exc):
        r=t.a.post("/api/checkout",json={},headers={"X-CSRF-Token":before["csrf"]})
        t.assertEqual(r.status_code,503)
        t.assertEqual(r.headers["Retry-After"],"3")
    t.assertEqual(t.estado(t.a),before)
    t.assertEqual(len(t.enviar(t.a,"checkout")["orders"]),1)

case("Recuperación · base ocupada, respuesta temporal y reintento único",lock)

def abort_write(t):
    t.registro(t.a)
    t.carrito(t.a,t.producto(t.a))
    with closing(sqlite3.connect(t.db)) as db,db:
        db.execute("CREATE TRIGGER test_stop BEFORE INSERT ON orders BEGIN SELECT RAISE(ABORT,'prueba local'); END")
    with t.assertLogs(t.app.logger,level='ERROR'):
        rejected(t,t.a,"checkout",{},500)
    with closing(sqlite3.connect(t.db)) as db,db:
        db.execute("DROP TRIGGER test_stop")
    t.assertEqual(len(t.enviar(t.a,"checkout")["orders"]),1)

case("Recuperación · interrupción al guardar el pedido y reintento sin duplicados",abort_write)

def new_price(t):
    t.registro(t.a)
    t.carrito(t.a,t.producto(t.a,1),2)
    t.administrador(t.b)
    t.enviar(t.b,"admin/products",dict(id=1,price=3200))
    o=t.enviar(t.a,"checkout")["orders"][0]
    t.assertEqual(o["total"],6400)
    t.assertFalse(o["fulfillment_authorized"])

case("Importes · dos unidades se calculan con el precio vigente del servidor",new_price)

def state_isolation(t):
    t.registro(t.a)
    t.carrito(t.a,t.producto(t.a))
    t.enviar(t.a,"checkout")
    rejected(t,t.a,"checkout",{},409)
    t.assertEqual(len(t.estado(t.a)["orders"]),1)

case("Reserva · doble confirmación conserva exactamente un pedido",state_isolation)

class Control(unittest.TestCase):
    pass

def check(fn):
    def run(self):
        t=test_afg.Tienda()
        self.addCleanup(t.doCleanups)
        t.setUp()
        fn(t)
    return run

assert len(cases)==len(set(n for n,_ in cases))==80,len(cases)
for number,(name,fn) in enumerate(cases,1):
    method=check(fn)
    method.__doc__=name
    setattr(Control,f"test_{number:02}",method)

if __name__=="__main__":
    unittest.main(verbosity=2)
