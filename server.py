"""AFG Decoraciones. Local demo. No payment network or public listener."""
import getpass
import hashlib
import io
import json
import os
import re
import secrets
import sqlite3
import time
import webbrowser
from contextlib import closing
from pathlib import Path
from werkzeug.middleware.proxy_fix import ProxyFix

import pyotp
import qrcode
from flask import Flask, abort, g, jsonify, request, send_file
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from factura import invoice_pdf

MIB = 1024 * 1024
BASE = Path(__file__).resolve().parent
DATA = BASE / "instance"
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
 role TEXT NOT NULL, last_otp INTEGER DEFAULT -1);
CREATE TABLE IF NOT EXISTS sessions (
 sid TEXT PRIMARY KEY, csrf TEXT NOT NULL, uid INTEGER REFERENCES users,
 started INTEGER, seen INTEGER);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, name TEXT, category TEXT, description TEXT,
 price INTEGER, stock INTEGER CHECK(stock >= 0), cost INTEGER, active INTEGER,
 position INTEGER, image TEXT);
CREATE TABLE IF NOT EXISTS specifications (
 product_id INTEGER PRIMARY KEY REFERENCES products ON DELETE CASCADE,
 dimensions TEXT NOT NULL, materials TEXT NOT NULL, care TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS images (
 token TEXT PRIMARY KEY, data BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS cart (
 owner TEXT, product_id INTEGER REFERENCES products, quantity INTEGER, expires_at INTEGER NOT NULL,
 PRIMARY KEY(owner, product_id));
CREATE TABLE IF NOT EXISTS orders (
 id INTEGER PRIMARY KEY, uid INTEGER REFERENCES users, total INTEGER, status TEXT,
 created_at INTEGER, expires_at INTEGER, items TEXT);
CREATE TABLE IF NOT EXISTS delivery (
 order_id INTEGER PRIMARY KEY REFERENCES orders ON DELETE CASCADE,
 method TEXT NOT NULL CHECK(method IN ('pickup','dac')), address TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS advice (
 id INTEGER PRIMARY KEY, uid INTEGER NOT NULL REFERENCES users, budget INTEGER NOT NULL,
 brief TEXT NOT NULL, consent_at INTEGER NOT NULL, reply TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS advice_owner ON advice(uid,id DESC);
CREATE TABLE IF NOT EXISTS advice_photos (
 advice_id INTEGER NOT NULL REFERENCES advice ON DELETE CASCADE,
 position INTEGER NOT NULL CHECK(position BETWEEN 0 AND 3), data BLOB NOT NULL,
 PRIMARY KEY(advice_id,position));
CREATE INDEX IF NOT EXISTS customer_orders ON orders(uid,id DESC);
CREATE INDEX IF NOT EXISTS cart_product ON cart(product_id);
CREATE INDEX IF NOT EXISTS due ON orders(status, expires_at);
CREATE TABLE IF NOT EXISTS audit (action TEXT, created_at INTEGER);
CREATE TABLE IF NOT EXISTS attempts (ip TEXT, ts INTEGER);
CREATE INDEX IF NOT EXISTS attempt_time ON attempts(ts);
"""
CATALOG = [
 ("Jarrón Arena","Objetos",1490,"Cerámica mate de líneas orgánicas."),
 ("Lámpara Alba","Iluminación",2890,"Luz cálida y textura natural."),
 ("Almohadón Nube","Textiles",890,"Tejido suave con funda desmontable."),
 ("Mesa auxiliar Olivo","Muebles",4690,"Madera clara para rincones de lectura."),
 ("Espejo Sol","Objetos",3490,"Marco redondo de acabado natural."),
 ("Manta Sierra","Textiles",1990,"Trama envolvente para el sofá."),
 ("Silla Río","Muebles",5590,"Respaldo curvo y asiento cómodo."),
 ("Vela Higo","Objetos",690,"Aroma suave de higo y madera."),
 ("Lámpara Bruma","Iluminación",3790,"Pantalla que difunde la luz."),
 ("Jarrón Tierra","Objetos",1790,"Terminación cálida y silueta escultórica."),
 ("Canasto Junco","Objetos",1390,"Fibras trenzadas para ordenar la casa."),
 ("Mesa Litoral","Muebles",8490,"Una superficie amplia en tonos naturales."),
 ("Almohadón Duna","Textiles",990,"Relieve sutil para combinar texturas."),
 ("Vaso Rocío","Objetos",390,"Vidrio de perfil sencillo."),
 ("Bandeja Laurel","Objetos",1290,"Para servir y organizar pequeños objetos."),
 ("Lámpara Ocaso","Iluminación",4490,"Luz de ambiente para la noche."),
 ("Cuadro Horizonte","Objetos",2290,"Composición abstracta en tonos suaves."),
 ("Alfombra Prado","Textiles",6290,"Trama baja y tacto suave."),
 ("Florero Calma","Objetos",1190,"Boca estrecha para tallos largos."),
 ("Sofá Costa","Muebles",29990,"Asiento profundo y tapizado neutro."),
]

STATIC_IMAGE_EXTENSIONS = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}


def password_hash(password):
    return generate_password_hash(password, method="scrypt:131072:8:1")


def valid_text(value):
    return isinstance(value, str) and not re.search(r"[\x00\ud800-\udfff]", value)


def valid_email(value):
    return isinstance(value, str) and len(value) <= 254 and re.fullmatch(
        r"[a-z0-9._+%-]+@[a-z0-9.-]+\.[a-z]{2,63}", value)


def code_counter(secret, value, now):
    if not isinstance(value, str) or not re.fullmatch("[0-9]{6}", value):
        return -1
    otp = pyotp.TOTP(secret)
    for counter in (now // 30, now // 30 - 1):
        if secrets.compare_digest(otp.at(counter * 30), value):
            return counter
    return -1


def configure_admin():
    """Local-only bootstrap. Never ship passwords, OTP seeds or demo users."""
    DATA.mkdir(mode=0o700, exist_ok=True)
    path = DATA / "admin.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    email = input("Correo de administración: ").strip().lower()
    if not valid_email(email):
        raise SystemExit("Correo inválido.")
    password = getpass.getpass("Contraseña única (12 a 128 caracteres): ")
    if not 12 <= len(password) <= 128 or password != getpass.getpass("Repetila: "):
        raise SystemExit("Revisá la longitud y la confirmación.")
    secret = pyotp.random_base32()
    qr = qrcode.QRCode(border=2)
    qr.add_data(pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="AFG Decoraciones"))
    print("Escaneá con tu autenticador. Guardá la clave en un lugar seguro.")
    try:
        qr.print_ascii(invert=True)
    except UnicodeError:
        print("Usá la clave manual.")
    print("Clave manual TOTP:", secret)
    if code_counter(secret, input("Código de 6 dígitos: ").strip(), int(time.time())) < 0:
        raise SystemExit("Código inválido. Volvé a iniciar.")
    config = [email, password_hash(password), secret]
    with path.open("x", encoding="utf-8") as out:
        os.chmod(path, 0o600)
        json.dump(config, out)
    return config


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def sync_static_images(db):
    """Keep the bundled catalog images available in the database as well."""
    photos = BASE / "static" / "photos"
    if not photos.is_dir():
        return
    for photo in sorted(photos.iterdir()):
        if not photo.is_file() or photo.suffix.lower() not in STATIC_IMAGE_EXTENSIONS:
            continue
        token = "static-" + photo.stem
        data = photo.read_bytes()
        row = db.execute("SELECT data FROM images WHERE token=?", (token,)).fetchone()
        if row is None:
            db.execute("INSERT INTO images(token,data) VALUES(?,?)", (token, data))
        elif row[0] != data:
            db.execute("UPDATE images SET data=? WHERE token=?", (data, token))


def create_app(db_path=None):
    app = Flask(__name__)
    if os.environ.get("RAILWAY_ENVIRONMENT"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
    app.config.update(MAX_CONTENT_LENGTH=21*MIB+1,
                      MAX_FORM_PARTS=3,
                      TRUSTED_HOSTS=["localhost", "127.0.0.1", "afg-production.up.railway.app", "*.up.railway.app"])
    path = db_path or DATA / "store.sqlite3"
    if any(k in os.environ for k in ("AFG_ADMIN_EMAIL", "AFG_ADMIN_PASSWORD", "AFG_ADMIN_TOTP")):
        email = os.environ["AFG_ADMIN_EMAIL"].lower()
        pwd = os.environ["AFG_ADMIN_PASSWORD"]
        secret = os.environ["AFG_ADMIN_TOTP"]
        if not valid_email(email) or not 12 <= len(pwd) <= 128 or len(secret) < 32:
            raise ValueError("Configuración de administrador inválida")
        pyotp.TOTP(secret).now()
        hashed = password_hash(pwd)
    else:
        if db_path:
            raise ValueError("Configurá las tres variables AFG_ADMIN para pruebas aisladas.")
        email, hashed, secret = configure_admin()
    Path(path).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(connect(path)) as db, db:
        if os.name == "posix":
            os.chmod(path, 0o600)
        db.executescript(SCHEMA)
        # Los carritos de la versión anterior no descontaban stock.
        if "expires_at" not in {col[1] for col in db.execute("PRAGMA table_info(cart)")}:
            db.execute("DELETE FROM cart")
            db.execute("ALTER TABLE cart ADD COLUMN expires_at INTEGER NOT NULL DEFAULT 0")
        db.execute("CREATE INDEX IF NOT EXISTS cart_due ON cart(expires_at)")
        admin = db.execute("SELECT * FROM users WHERE role='admin'").fetchone()
        if admin and admin["email"] != email:
            raise ValueError("La base está asociada a otra cuenta de administración.")
        if not admin:
            db.execute("INSERT INTO users(email,password,role) VALUES(?,?,'admin')", (email, hashed))
        else:
            db.execute("UPDATE users SET password=? WHERE role='admin'", (hashed,))
        # El servidor local se inicia una sola vez por proceso. Una copia
        # restaurada no debe reactivar sesiones de clientes ni operadores.
        db.execute("DELETE FROM sessions")
        release_cart(db, "owner LIKE 's:%'")
        if not db.execute("SELECT 1 FROM products").fetchone():
            for i, (name, category, price, desc) in enumerate(CATALOG, 1):
                db.execute("INSERT INTO products VALUES(?,?,?,?,?,?,?,1,?,NULL)",
                           (i, name, category, desc, price, (i*7)%13+2, price*6//10, i))
        sync_static_images(db)

    @app.errorhandler(Exception)
    def handle_error(exc):
        if isinstance(exc, sqlite3.OperationalError) and getattr(exc, "sqlite_errorcode", 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return jsonify(error="La tienda está ocupada. Volvé a intentar en unos segundos."), 503, {"Retry-After":"3"}
        if isinstance(exc, HTTPException):
            msg = exc.description if exc.description != type(exc).description else "Solicitud inválida."
            return jsonify(error=msg), exc.code
        app.logger.exception("Error interno")
        return jsonify(error="Error interno. Volvé a intentar."), 500

    @app.after_request
    def protect(response):
        response.headers.update({
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; "
            "form-action 'self'; connect-src 'self'",
            "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin",
            "Cross-Origin-Opener-Policy": "same-origin",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Cache-Control": "no-store",
        })
        if request.endpoint=="static" and response.status_code in (200,304):
            response.headers["Cache-Control"]="public, max-age=0, must-revalidate"
            if request.path.startswith(("/static/fonts/","/static/photos/")):
                response.headers["Cache-Control"]="public, max-age=86400"
        if response.status_code < 400 and g.get("token"):
            response.set_cookie("afg_sid", g.token, httponly=True, samesite="Strict",
                                secure=request.is_secure)
        return response

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.get("/admin")
    @app.get("/admin/")
    def admin_page():
        return app.send_static_file("admin.html")

    @app.get("/media/<token>")
    def media(token):
        with closing(connect(path)) as db:
            now = int(time.time())
            sid = digest(request.cookies.get("afg_sid", ""))
            row = db.execute("""SELECT data FROM images JOIN products ON image='/media/' || token
                                WHERE token=? AND (active=1 OR EXISTS(
                                SELECT 1 FROM sessions s JOIN users u ON s.uid=u.id
                                WHERE s.sid=? AND u.role='admin' AND seen>=? AND started>=?))""",
                             (token,sid,now-900,now-43200)).fetchone()
            if not row:
                abort(404)
            return send_file(io.BytesIO(row[0]), mimetype="image/jpeg")

    @app.get("/api/catalog")
    def public_catalog():
        # No crear ni renovar sesiones cuando solo se necesita el catálogo.
        with closing(connect(path)) as db, db:
            g.db, g.now = db, int(time.time())
            if (db.execute("SELECT 1 FROM orders WHERE status='reserved' AND expires_at<=? LIMIT 1",(g.now,)).fetchone()
                    or db.execute("SELECT 1 FROM cart WHERE expires_at<=? LIMIT 1",(g.now,)).fetchone()):
                db.execute("BEGIN IMMEDIATE")
                g.now = int(time.time())
                expire_reservations()
                release_cart(db, "expires_at<=?", (g.now,))
            return jsonify(products=rows("""SELECT p.id,p.name,p.category,p.description,
                p.price,p.stock,p.image,s.dimensions,s.materials,s.care
                FROM products p LEFT JOIN specifications s ON s.product_id=p.id
                WHERE p.active=1 ORDER BY p.position"""))

    @app.route("/api/<path:action>", methods=["GET", "POST"])
    def api(action):
        now = int(time.time())
        post = request.method == "POST"
        if post:
            if request.headers.get("Origin", request.host_url.rstrip("/")) != request.host_url.rstrip("/"):
                abort(403, "Origen inválido.")
            if request.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
                abort(403, "Origen inválido.")
            if action == "advice":
                request.max_content_length = 21*MIB
                request.max_form_parts = 8
            elif not action.endswith("/image") and (request.content_length or 0) > 65536:
                abort(413)
        elif action != "state" and not re.fullmatch(r"orders/[0-9]{1,12}/invoice|advice/[0-9]{1,12}/photo/[0-9]{1,3}", action):
            abort(405)
        with closing(connect(path)) as db, db:
            # Serializar las reservas incluso con varios hilos de Waitress.
            db.execute("BEGIN IMMEDIATE")
            now = int(time.time())  # La espera por el bloqueo cuenta para el vencimiento.
            g.db, g.now = db, now
            cleanup()
            sid = digest(request.cookies.get("afg_sid", ""))
            row = db.execute("""SELECT s.*,u.email,u.role FROM sessions s
                              LEFT JOIN users u ON s.uid=u.id WHERE s.sid=?""", (sid,)).fetchone()
            if post and (not row or not secrets.compare_digest(row["csrf"].encode(),
                                                     request.headers.get("X-CSRF-Token", "").encode())):
                abort(403, "Sesión vencida. Recargá la página.")
            if row:
                db.execute("UPDATE sessions SET seen=? WHERE sid=?", (now, sid))
                g.sid, g.csrf, g.uid, g.role, g.email = sid, row["csrf"], row["uid"], row["role"], row["email"]
            else:
                rotate(None)
            if not post and action != "state":
                return private_file(action)
            if post:
                if action.startswith("admin/") and g.role != "admin":
                    abort(403, "Se requiere acceso de administración.")
                if action == "advice" or action.endswith("/image"):
                    data = {}
                else:
                    data = request.get_json()
                    if not isinstance(data, dict):
                        abort(400)
                if action in ("login", "register"):
                    # Registrar los intentos incluso si falla la autenticación.
                    ip = request.remote_addr or "local"
                    if db.execute("SELECT count(*) FROM attempts WHERE ip=?", (ip,)).fetchone()[0] >= 20:
                        abort(429, "Demasiados intentos. Esperá cinco minutos.")
                    db.execute("INSERT INTO attempts VALUES(?,?)", (ip, now))
                    db.commit()
                    db.execute("BEGIN IMMEDIATE")
                    if not db.execute("SELECT 1 FROM sessions WHERE sid=?", (g.sid,)).fetchone():
                        abort(403)
                    authenticate(action, data, secret, hashed)
                else:
                    mutate(action, data)
            return jsonify(snapshot())
    return app


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def cleanup():
    db = g.db
    db.execute("DELETE FROM attempts WHERE ts<?", (g.now - 300,))
    db.execute("""DELETE FROM sessions WHERE seen<? OR started<? OR
               (uid IN (SELECT id FROM users WHERE role='admin') AND seen<?)""",
               (g.now-3600, g.now-43200, g.now-900))
    release_cart(db, "expires_at<=? OR (owner LIKE 's:%' AND substr(owner,3) NOT IN (SELECT sid FROM sessions))", (g.now,))
    expire_reservations()


def release_cart(db, where, args=()):
    # Todas las condiciones son internas; seleccionar con parámetros.
    modes = {"owner LIKE 's:%'": 1, "expires_at<=?": 2,
             "expires_at<=? OR (owner LIKE 's:%' AND substr(owner,3) NOT IN (SELECT sid FROM sessions))": 3,
             "owner=?": 4, "product_id=?": 5}
    mode = modes[where]
    value = args[0] if args else None
    lines = db.execute("""SELECT owner,product_id,quantity FROM cart WHERE
        (?=1 AND owner LIKE 's:%') OR (? IN (2,3) AND expires_at<=?)
        OR (?=3 AND owner LIKE 's:%' AND substr(owner,3) NOT IN (SELECT sid FROM sessions))
        OR (?=4 AND owner=?) OR (?=5 AND product_id=?)""",
        (mode,mode,value,mode,mode,value,mode,value)).fetchall()
    for line in lines:
        db.execute("UPDATE products SET stock=stock+? WHERE id=?", (line["quantity"],line["product_id"]))
        db.execute("DELETE FROM cart WHERE owner=? AND product_id=?", (line["owner"],line["product_id"]))


def expire_reservations():
    db = g.db
    for order in db.execute("SELECT * FROM orders WHERE status='reserved' AND expires_at<=?", (g.now,)).fetchall():
        release(order, "expired")


def rotate(user):
    if g.get("sid"):
        g.db.execute("DELETE FROM sessions WHERE sid=?", (g.sid,))
    g.token = secrets.token_urlsafe(32)
    g.sid, g.csrf = digest(g.token), secrets.token_urlsafe(32)
    g.uid, g.role, g.email = (user["id"], user["role"], user["email"]) if user else (None, None, None)
    g.db.execute("INSERT INTO sessions VALUES(?,?,?,?,?)", (g.sid, g.csrf, g.uid, g.now, g.now))


def owner():
    return f"u:{g.uid}" if g.uid else "s:"+g.sid


def authenticate(action, data, secret, dummy):
    email, password = data.get("email"), data.get("password")
    email = email.strip().lower() if isinstance(email, str) else ""
    if not valid_email(email) or not isinstance(password, str) or not valid_text(password) or not 12 <= len(password) <= 128:
        abort(400, "Usá un correo válido y una contraseña de 12 a 128 caracteres.")
    db = g.db
    user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if action == "register":
        hashed = password_hash(password)
        if user:
            abort(409, "No se pudo crear la cuenta. Probá iniciar sesión.")
        db.execute("INSERT INTO users(email,password,role) VALUES(?,?,'customer')", (email, hashed))
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    else:
        if not check_password_hash(user["password"] if user else dummy, password) or not user:
            abort(401, "Credenciales incorrectas.")
        if user["role"] == "admin":
            counter = code_counter(secret, data.get("otp"), g.now)
            if counter <= user["last_otp"]:
                abort(401, "Credenciales incorrectas o código ya usado.")
            db.execute("UPDATE users SET last_otp=? WHERE id=?", (counter, user["id"]))
            audit("Inicio de sesión de administración")
    anon = owner() if not g.uid else None
    rotate(user)
    if anon:
        # Conservar la cantidad mayor y el vencimiento más próximo sin duplicar unidades.
        if g.role != "customer":
            release_cart(db, "owner=?", (anon,))
        else:
            for line in db.execute("SELECT * FROM cart WHERE owner=?", (anon,)).fetchall():
                existing = db.execute("SELECT * FROM cart WHERE owner=? AND product_id=?", (owner(),line["product_id"])).fetchone()
                qty, end = line["quantity"], line["expires_at"]
                if existing:
                    db.execute("UPDATE products SET stock=stock+? WHERE id=?", (min(qty,existing["quantity"]),line["product_id"]))
                    qty, end = max(qty,existing["quantity"]), min(end,existing["expires_at"])
                db.execute("INSERT OR REPLACE INTO cart(owner,product_id,quantity,expires_at) VALUES(?,?,?,?)", (owner(),line["product_id"],qty,end))
            db.execute("DELETE FROM cart WHERE owner=?", (anon,))


def integer(value, low=0, high=10000000):
    if type(value) is not int or not low <= value <= high:
        abort(400, "Número fuera de rango.")
    return value


def audit(action):
    g.db.execute("INSERT INTO audit VALUES(?,?)", (action, g.now))


def release(order, status):
    for item in json.loads(order["items"]):
        g.db.execute("UPDATE products SET stock=stock+? WHERE id=?", (item["quantity"], item["product_id"]))
    g.db.execute("UPDATE orders SET status=? WHERE id=?", (status, order["id"]))


def checkout(expected_lines=None):
    if not g.uid:
        abort(401, "Iniciá sesión para reservar.")
    if g.role != "customer":
        abort(403, "Para reservar, ingresá con una cuenta de cliente.")
    db = g.db
    if db.execute("SELECT 1 FROM orders WHERE uid=? AND status='reserved'", (g.uid,)).fetchone():
        abort(409, "Ya tenés una reserva pendiente.")
    items = []
    for row in db.execute("""SELECT product_id,quantity,name,price,cost FROM cart
                           JOIN products ON products.id=product_id WHERE owner=?""", (owner(),)).fetchall():
        if (type(row["price"]) is not int or row["price"] < 1 or
                type(row["quantity"]) is not int or not 1 <= row["quantity"] <= 99):
            abort(409, "Revisá los importes y cantidades antes de reservar.")
        if not db.execute("SELECT 1 FROM products WHERE id=? AND active=1", (row["product_id"],)).fetchone():
            abort(409, "Cambió el stock de un producto. Revisá tu carrito.")
        items.append(dict(row))
    if not items:
        abort(400, "El carrito está vacío.")
    if expected_lines is not None:
        # La vista previa permite detectar diferencias. El servidor fija los importes.
        pairs = sorted([i["product_id"],i["quantity"],i["price"]] for i in items)
        if expected_lines != pairs:
            abort(409,"El carrito cambió. Volvé a abrirlo para confirmar los importes actualizados.")
    total = sum(i["price"]*i["quantity"] for i in items)
    db.execute("""INSERT INTO orders(uid,total,status,created_at,expires_at,items)
                 VALUES(?,?,'reserved',?,?,?)""", (g.uid,total,g.now,g.now+900,json.dumps(items)))
    db.execute("DELETE FROM cart WHERE owner=?", (owner(),))


def mutate(action, data):
    db = g.db
    if action == "cart" and set(data) != {"product_id", "quantity"}:
        abort(400, "Revisá los campos del carrito.")
    if action == "checkout" and data and set(data) != {"expected_lines"}:
        abort(400, "Revisá los campos de la reserva.")
    if action == "advice":
        return create_advice()
    if m := re.fullmatch(r"admin/advice/([0-9]{1,12})", action):
        if set(data) != {"reply"}:
            abort(400, "Revisá los campos de la respuesta.")
        reply = required_text(data["reply"], 2000, "La respuesta")
        if not db.execute("UPDATE advice SET reply=? WHERE id=?", (reply,int(m[1]))).rowcount:
            abort(404)
        audit(f"Respuesta a asesoría #{int(m[1])}")
        return
    if m := re.fullmatch(r"orders/([0-9]{1,12})/delivery", action):
        return set_delivery(int(m[1]), data)
    if data and (action == "logout" or action.startswith("orders/")):
        abort(400, "Esta acción no acepta campos adicionales.")
    if action == "logout":
        release_cart(db, "owner=?", (owner(),))
        rotate(None)
    elif action == "cart":
        pid = integer(data.get("product_id"), 1)
        qty = integer(data.get("quantity"), 0, 99)
        if g.role == "admin":
            abort(403, "Usá una cuenta de cliente para comprar.")
        existing = db.execute("SELECT quantity,expires_at FROM cart WHERE owner=? AND product_id=?", (owner(),pid)).fetchone()
        previous = existing["quantity"] if existing else 0
        delta = qty - previous
        if qty and not db.execute("SELECT 1 FROM products WHERE id=? AND stock>=? AND active=1", (pid,max(0,delta))).fetchone():
            abort(409, "Producto sin disponibilidad.")
        if delta:
            db.execute("UPDATE products SET stock=stock-? WHERE id=?", (delta,pid))
        if qty:
            db.execute("INSERT OR REPLACE INTO cart(owner,product_id,quantity,expires_at) VALUES(?,?,?,?)",
                       (owner(),pid,qty,existing["expires_at"] if existing else g.now+900))
        else:
            db.execute("DELETE FROM cart WHERE owner=? AND product_id=?", (owner(),pid))
    elif action == "checkout":
        checkout(data.get("expected_lines"))
    elif m := re.fullmatch(r"orders/([0-9]{1,12})/(pay|cancel)", action):
        if not g.uid:
            abort(401)
        order = db.execute("SELECT * FROM orders WHERE id=?", (int(m[1]),)).fetchone()
        if not order or (order["uid"] != g.uid and not (g.role=="admin" and m[2]=="cancel")):
            abort(404, "Pedido no disponible.")
        if order["status"] != "reserved":
            abort(409, "Reserva vencida o ya procesada.")
        if m[2] == "pay":
            # Exclusivo de la demostración local. Reemplazar por conciliación del proveedor.
            db.execute("UPDATE orders SET status='paid' WHERE id=?", (order["id"],))
            audit(f"Pago simulado #{order['id']}")
        else:
            release(order,"cancelled")
            audit(f"Cancelación #{order['id']}")
    elif action == "admin/products":
        save_product(data)
    elif action == "admin/reorder":
        ids = data.get("ids")
        if not isinstance(ids,list) or any(type(x) is not int for x in ids) or sorted(ids) != [
            p[0] for p in db.execute("SELECT id FROM products ORDER BY id")]:
            abort(400, "La lista debe incluir todos los productos una sola vez.")
        db.executemany("UPDATE products SET position=? WHERE id=?", enumerate(ids,1))
        audit("Reordenamiento del catálogo")
    elif m := re.fullmatch(r"admin/products/([0-9]{1,12})/image", action):
        save_image(int(m[1]))
    elif m := re.fullmatch(r"admin/orders/([0-9]{1,12})", action):
        status = data.get("status")
        if status not in ("shipped","delivered"):
            abort(400)
        prev = "paid" if status=="shipped" else "shipped"
        if not db.execute("UPDATE orders SET status=? WHERE id=? AND status=?", (status,int(m[1]),prev)).rowcount:
            abort(409, "Cambio de estado inválido.")
        audit(f"Pedido #{m[1]} " + ("enviado" if status=="shipped" else "entregado"))
    else:
        abort(404)


def save_product(data):
    db = g.db
    pid = data.get("id")
    if pid is not None:
        row = db.execute("SELECT * FROM products WHERE id=?", (integer(pid,1),)).fetchone()
        if not row:
            abort(404)
        p = dict(row)
        if "expected_stock" in data and p["stock"] != data["expected_stock"]:
            abort(409, "Cambió el stock. Recargá antes de editar el producto.")
    else:
        p = dict(description="", category="Objetos", stock=0, cost=0, active=True)
    keys = ("dimensions", "materials", "care")
    if any(k in data for k in keys):
        old = db.execute("SELECT dimensions, materials, care FROM specifications WHERE product_id=?", (pid,)).fetchone()
        specs = [data.get(k, old[k] if old else "") for k in keys]
        if any(not valid_text(v) or len(v)>limit for v,limit in zip(specs,(160,300,600))):
            abort(400,"Revisá las medidas, los materiales y los cuidados.")
    else:
        specs = None
    p.update(data)
    for key, length in (("name",100),("description",1200),("category",60)):
        if not valid_text(p.get(key)) or len(p[key])>length or (key!="description" and not p[key].strip()):
            abort(400,"Revisá nombre, categoría y descripción.")
        p[key] = p[key].strip()
    for key in ("price", "stock", "cost"):
        integer(p.get(key), int(key=="price"))
    if "active" in data and type(data["active"]) is not bool:
        abort(400)
    if pid:
        db.execute("""UPDATE products SET name=:name,category=:category,description=:description,
                      price=:price,stock=:stock,cost=:cost,active=:active WHERE id=:id""", p)
        if not p["active"]:
            release_cart(db, "product_id=?", (pid,))
        audit(f"Edición de producto #{pid}")
    else:
        pid = db.execute("""INSERT INTO products(name,category,description,price,stock,cost,active,position)
                VALUES(:name,:category,:description,:price,:stock,:cost,:active,
                (SELECT coalesce(max(position),0)+1 FROM products))""", p).lastrowid
        audit(f"Alta de producto #{pid}")
    if specs is not None:
        db.execute("INSERT OR REPLACE INTO specifications(product_id,dimensions,materials,care) VALUES(?,?,?,?)",
                   (pid, specs[0].strip(), specs[1].strip(), specs[2].strip()))


def save_image(pid):
    db = g.db
    product = db.execute("SELECT image FROM products WHERE id=?", (pid,)).fetchone()
    if not product:
        abort(404)
    upload = request.files.get("image")
    if not upload:
        abort(400,"Falta la foto.")
    image = normalized_image(upload)
    token = secrets.token_hex(20)
    db.execute("INSERT INTO images VALUES(?,?)", (token,image))
    db.execute("UPDATE products SET image=? WHERE id=?", ("/media/"+token,pid))
    if product["image"]:
        db.execute("DELETE FROM images WHERE token=?", (product["image"].split("/")[-1],))
    audit(f"Foto del producto #{pid}")


def normalized_image(upload):
    output = io.BytesIO()
    try:
        with Image.open(upload.stream, formats=("JPEG","PNG","WEBP")) as pic:
            if pic.width*pic.height>16_000_000 or getattr(pic,"is_animated",False):
                abort(400,"Usá imágenes fijas de hasta 16 megapíxeles.")
            pic.thumbnail((1600,1600))
            photo = ImageOps.exif_transpose(pic).convert("RGB")
            photo.info.clear()
            photo.save(output, "JPEG", quality=88)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, UnidentifiedImageError):
        abort(400,"Foto inválida. Usá JPEG, PNG o WebP.")
    return output.getvalue()


def required_text(text, limit, label):
    if not valid_text(text) or not text.strip() or len(text)>limit:
        abort(400, f"{label} requiere de 1 a {limit} caracteres.")
    return text.strip()


def set_delivery(order_id, data):
    if g.role != "customer":
        abort(403, "Ingresá con tu cuenta de cliente.")
    row = g.db.execute("SELECT status FROM orders WHERE id=? AND uid=?", (order_id,g.uid)).fetchone()
    if not row:
        abort(404)
    if row["status"] != "paid":
        abort(409, "Elegí la entrega después del pago simulado y antes del envío.")
    if set(data) != {"method","address"} or data["method"] not in ("pickup","dac") or not valid_text(data["address"]):
        abort(400, "Revisá la opción de entrega.")
    method = data["method"]
    address = required_text(data["address"],300,"La dirección") if method=="dac" else ""
    g.db.execute("""INSERT INTO delivery(order_id,method,address) VALUES(?,?,?)
                    ON CONFLICT(order_id) DO UPDATE SET method=excluded.method,address=excluded.address""",
                 (order_id,method,address))
    audit(f"Preferencia de entrega del pedido #{order_id}")


def create_advice():
    if g.role != "customer":
        abort(403, "Ingresá con tu cuenta de cliente.")
    if request.mimetype != "multipart/form-data":
        abort(400, "Revisá el formulario de asesoría.")
    form = request.form
    if set(form) != {"budget","brief","consent"} or any(len(form.getlist(k)) != 1 for k in form):
        abort(400, "Revisá los campos de la asesoría.")
    if form["consent"] != "yes":
        abort(400, "Necesitamos tu consentimiento para guardar la solicitud.")
    if not re.fullmatch(r"[0-9]{1,8}", form["budget"]):
        abort(400, "Ingresá un presupuesto entero en pesos uruguayos.")
    budget = integer(int(form["budget"]),1)
    brief = required_text(form["brief"],1200,"La descripción")
    uploads = request.files.getlist("photos")
    if set(request.files)-{"photos"} or len(uploads)>4:
        abort(400, "Adjuntá hasta cuatro fotos.")
    if g.db.execute("SELECT count(*) FROM advice WHERE uid=? AND consent_at>?",(g.uid,g.now-3600)).fetchone()[0]>=20:
        abort(429,"Llegaste al límite de consultas por hora. Intentá más tarde.")
    uid = g.db.execute("INSERT INTO advice(uid,budget,brief,consent_at) VALUES(?,?,?,?)",
                       (g.uid,budget,brief,g.now)).lastrowid
    for position, upload in enumerate(uploads):
        if not upload or upload.stream.seek(0,2)>5*MIB:
            abort(400, "Cada foto debe pesar hasta 5 MiB.")
        upload.stream.seek(0)
        photo = normalized_image(upload)
        g.db.execute("INSERT INTO advice_photos(advice_id,position,data) VALUES(?,?,?)",
                     (uid,position,photo))
    audit(f"Solicitud de asesoría #{uid}")


def private_file(action):
    if not g.uid:
        abort(401, "Iniciá sesión.")
    if m := re.fullmatch(r"orders/([0-9]{1,12})/invoice", action):
        order_id = int(m[1])
        order = g.db.execute("""SELECT id,created_at,total,items,status FROM orders
                             WHERE id=? AND uid=?""", (order_id,g.uid)).fetchone()
        if not order or g.role!="customer":
            abort(404)
        if order["status"] not in ("paid","shipped","delivered"):
            abort(409, "La factura simulada se genera al simular el pago.")
        # No retener el bloqueo de escritura durante la generación del archivo.
        g.db.commit()
        pdf = invoice_pdf(order_id, order["created_at"], order["total"], json.loads(order["items"]))
        return send_file(io.BytesIO(pdf), mimetype="application/pdf",
                         as_attachment=request.args.get("download")=="1",
                         download_name=f"AFG-Factura-simulada-{order_id}.pdf")
    m = re.fullmatch(r"advice/([0-9]{1,12})/photo/([0-9]{1,3})", action)
    if not m:
        abort(404)
    photo = g.db.execute("""SELECT p.data FROM advice_photos p JOIN advice a ON a.id=p.advice_id
                           WHERE a.id=? AND p.position=? AND (a.uid=? OR ?)""",
                         (int(m[1]),int(m[2]),g.uid,g.role=="admin")).fetchone()
    if not photo:
        abort(404)
    return send_file(io.BytesIO(photo["data"]), mimetype="image/jpeg")


def rows(sql, args=()):
    return [dict(row) for row in g.db.execute(sql,args)]


def snapshot():
    admin = g.role == "admin"
    products = rows("SELECT p.*,s.dimensions,s.materials,s.care FROM products p LEFT JOIN specifications s ON p.id=s.product_id WHERE p.active=1 OR ? ORDER BY p.position", (admin,))
    if admin:
        history=rows("""SELECT o.id,email,total,status,created_at,expires_at,items FROM orders o
                        JOIN users u ON u.id=o.uid ORDER BY o.id DESC""")
    elif g.uid:
        history=rows("""SELECT o.id,email,total,status,created_at,expires_at,items FROM orders o
                        JOIN users u ON u.id=o.uid WHERE o.uid=? ORDER BY o.id DESC""",(g.uid,))
    else:
        history=[]
    state = dict(csrf=g.csrf,user=dict(email=g.email,role=g.role) if g.uid else None,
                 products=products,cart=rows("SELECT product_id,quantity,expires_at FROM cart WHERE owner=?",(owner(),)),
                 orders=history)
    state["advice"] = rows("""SELECT a.id,u.email,a.budget,a.brief,a.reply,
                   (SELECT count(*) FROM advice_photos p WHERE p.advice_id=a.id) photos
                   FROM advice a JOIN users u ON u.id=a.uid WHERE a.uid=? OR ? ORDER BY a.id DESC""",
                   (g.uid,admin)) if g.uid else []
    preferences = rows("""SELECT d.order_id,d.method,d.address FROM delivery d JOIN orders o ON d.order_id=o.id
                          WHERE o.uid=? OR ?""",(g.uid,admin)) if g.uid else []
    delivery = {d.pop("order_id"):d for d in preferences}
    reserved = {p["product_id"]: p["units"] for p in rows("SELECT product_id,sum(quantity) units FROM cart GROUP BY product_id")} if admin else {}
    revenue = profit = paid = pending = 0
    for order in state["orders"]:
        # El estado de la maqueta jamás autoriza preparar un envío físico.
        order["delivery"] = delivery.get(order["id"])
        order["payment_mode"] = "simulation"
        order["fulfillment_authorized"] = False
        items = order["items"] = json.loads(order["items"])
        if admin:
            if order["status"]=="reserved":
                pending += 1
                for line in items:
                    pid = line["product_id"]
                    reserved[pid] = reserved.get(pid,0) + line["quantity"]
            if order["status"] in ("paid","shipped","delivered"):
                revenue += order["total"]
                paid += 1
                profit += sum((x["price"]-x["cost"])*x["quantity"] for x in items)
        else:
            for line in items:
                del line["cost"]
    for p in products:
        p["active"] = bool(p["active"])
        if admin:
            p["reserved"] = reserved.get(p["id"],0)
        else:
            del p["cost"]
    if admin:
        count = g.db.execute("SELECT count(*) FROM users WHERE role='customer'").fetchone()[0]
        state["metrics"] = dict(revenue=revenue,profit=profit,paid=paid,customers=count,reserved=pending,
                                low_stock=sum(p["active"] and p["stock"]<=3 for p in products),
                                average=round(revenue/paid) if paid else 0)
        state["audit"] = rows("SELECT * FROM audit ORDER BY rowid DESC LIMIT 100")
    return state


# La aplicación se crea al importar cuando Railway entrega los tres secretos.
# La ejecución local sigue usando la configuración interactiva de configure_admin().
app = None
if os.environ.get("RAILWAY_ENVIRONMENT"):
    if not all(name in os.environ for name in ("AFG_ADMIN_EMAIL", "AFG_ADMIN_PASSWORD", "AFG_ADMIN_TOTP")):
        raise RuntimeError("Railway requiere AFG_ADMIN_EMAIL, AFG_ADMIN_PASSWORD y AFG_ADMIN_TOTP")
    app = create_app()


if __name__ == "__main__":
    from waitress import serve
    from threading import Timer
    if os.name == "posix":
        os.umask(0o077)
    app = create_app()
    if os.environ.get("RAILWAY_ENVIRONMENT"):
        host = "0.0.0.0"
        port = int(os.environ.get("PORT", "8080"))
        print("Tienda Railway en puerto", port)
    else:
        host = "127.0.0.1"
        port = 8080
        print("Tienda local http://127.0.0.1:8080/ · Administración http://127.0.0.1:8080/admin")
        print("Pagos simulados. Para detener la tienda, presioná Ctrl+C.")
        Timer(1, lambda: webbrowser.open("http://127.0.0.1:8080/")).start()
    serve(app, host=host, port=port, max_request_body_size=21*MIB+1, max_request_header_size=32768)
