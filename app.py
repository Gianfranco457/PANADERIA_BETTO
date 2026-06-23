from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///panaderia.db"
db = SQLAlchemy(app)


# ─── MODELOS ───────────────────────────────────────────────
class Usuario(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    usuario  = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    rol      = db.Column(db.String(20), default="cliente")

class Producto(db.Model):
    id     = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    precio = db.Column(db.Float)
    imagen = db.Column(db.String(200))

class Pedido(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    usuario  = db.Column(db.String(100))
    detalle  = db.Column(db.Text)          # JSON como texto
    total    = db.Column(db.Float)
    fecha    = db.Column(db.DateTime, default=datetime.now)

# ─── HELPERS ───────────────────────────────────────────────
def total_items_carrito():
    carrito = session.get("carrito", {})
    return sum(item["cantidad"] for item in carrito.values())

# ─── RUTAS PÚBLICAS ────────────────────────────────────────
@app.route("/")
def inicio():
    return render_template(
        "index.html",
        productos=Producto.query.all(),
        cantidad=total_items_carrito()
    )

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = Usuario.query.filter_by(usuario=request.form["usuario"]).first()
        if u and u.password == request.form["password"]:
            session["usuario"] = u.usuario
            session["rol"]     = u.rol
            return redirect("/")
        else:
            flash("Usuario o contraseña incorrectos. Inténtalo de nuevo.", "danger")
    return render_template("login.html")

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        existe = Usuario.query.filter_by(usuario=request.form["usuario"]).first()
        if existe:
            flash("Ese nombre de usuario ya está en uso. Elige otro.", "danger")
            return render_template("registro.html")
        db.session.add(Usuario(
            usuario  = request.form["usuario"],
            password = request.form["password"],
            rol      = "cliente"
        ))
        db.session.commit()
        flash("¡Cuenta creada! Ahora puedes iniciar sesión.", "success")
        return redirect("/login")
    return render_template("registro.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ─── CARRITO ───────────────────────────────────────────────
@app.route("/agregar_carrito/<int:id>", methods=["POST"])
def agregar_carrito(id):
    producto = Producto.query.get(id)
    if "carrito" not in session:
        session["carrito"] = {}
    carrito = session["carrito"]
    pid = str(id)
    if pid in carrito:
        carrito[pid]["cantidad"] += 1
    else:
        carrito[pid] = {
            "id":       producto.id,
            "nombre":   producto.nombre,
            "precio":   producto.precio,
            "cantidad": 1
        }
    session["carrito"] = carrito
    return redirect("/")

@app.route("/aumentar_carrito/<int:id>")
def aumentar_carrito(id):
    carrito = session.get("carrito", {})
    pid = str(id)
    if pid in carrito:
        carrito[pid]["cantidad"] += 1
        session["carrito"] = carrito
    return redirect("/carrito")

@app.route("/disminuir_carrito/<int:id>")
def disminuir_carrito(id):
    carrito = session.get("carrito", {})
    pid = str(id)
    if pid in carrito:
        if carrito[pid]["cantidad"] > 1:
            carrito[pid]["cantidad"] -= 1
        else:
            del carrito[pid]
        session["carrito"] = carrito
    return redirect("/carrito")

@app.route("/eliminar_carrito/<int:id>")
def eliminar_carrito(id):
    carrito = session.get("carrito", {})
    pid = str(id)
    if pid in carrito:
        del carrito[pid]
    session["carrito"] = carrito
    return redirect("/carrito")

@app.route("/carrito")
def carrito():
    carrito   = session.get("carrito", {})
    productos = list(carrito.values())
    total     = sum(p["precio"] * p["cantidad"] for p in productos)
    return render_template("carrito.html", productos=productos, total=total)

@app.route("/realizar_pedido", methods=["POST"])
def realizar_pedido():
    carrito = session.get("carrito", {})
    if not carrito:
        flash("Tu carrito está vacío.", "danger")
        return redirect("/carrito")

    productos = list(carrito.values())
    total     = sum(p["precio"] * p["cantidad"] for p in productos)

    import json
    detalle = json.dumps([
        {"nombre": p["nombre"], "cantidad": p["cantidad"], "precio": p["precio"]}
        for p in productos
    ], ensure_ascii=False)

    pedido = Pedido(
        usuario = session.get("usuario", "Invitado"),
        detalle = detalle,
        total   = total
    )
    db.session.add(pedido)
    db.session.commit()

    session["carrito"] = {}
    flash(f"¡Pedido #{pedido.id} realizado con éxito! Total: S/ {total:.2f}", "success")
    return redirect("/")

# ─── ADMIN ─────────────────────────────────────────────────
@app.route("/admin")
def admin():
    import json
    pedidos_raw = Pedido.query.order_by(Pedido.fecha.desc()).all()
    pedidos = []
    for p in pedidos_raw:
        items = json.loads(p.detalle) if p.detalle else []
        resumen = ", ".join(f"{i['nombre']} x{i['cantidad']}" for i in items)
        pedidos.append({
            "id":      p.id,
            "usuario": p.usuario,
            "resumen": resumen,
            "total":   p.total,
            "fecha":   p.fecha.strftime("%d/%m/%Y %H:%M")
        })

    return render_template(
        "admin.html",
        usuarios=Usuario.query.all(),
        productos=Producto.query.all(),
        pedidos=pedidos
    )

@app.route("/agregar_producto", methods=["POST"])
def agregar_producto():
    db.session.add(Producto(
        nombre = request.form["nombre"],
        precio = float(request.form["precio"]),
        imagen = request.form["imagen"]
    ))
    db.session.commit()
    return redirect("/admin")

@app.route("/eliminar_producto/<int:id>")
def eliminar_producto(id):
    producto = db.session.get(Producto, id)
    if producto:
        db.session.delete(producto)
        db.session.commit()
    return redirect("/admin")

@app.route("/editar_producto/<int:id>", methods=["GET", "POST"])
def editar_producto(id):
    producto = db.session.get(Producto, id)
    if request.method == "POST":
        producto.nombre = request.form["nombre"]
        producto.precio = float(request.form["precio"])
        producto.imagen = request.form["imagen"]
        db.session.commit()
        return redirect("/admin")
    return render_template("editar_producto.html", producto=producto)

# ─── INIT DB ───────────────────────────────────────────────
with app.app_context():
    db.create_all()

    if Producto.query.count() == 0:
        productos = [
            ("Pan Francés",          0.50,  "pan_frances.jpg"),
            ("Pan Integral",         1.00,  "pan_integral.jpg"),
            ("Pan de Yema",          0.80,  "pan_yema.jpg"),
            ("Pan Ciabatta",         2.50,  "ciabatta.jpg"),
            ("Pan de Molde",         4.50,  "molde.jpg"),
            ("Croissant",            3.50,  "croissant.jpg"),
            ("Pan con Pasas",        1.50,  "pasas.jpg"),
            ("Pan de Ajo",           2.00,  "ajo.jpg"),
            ("Pan Hamburguesa",      1.20,  "hamburguesa.jpg"),
            ("Empanada de Pollo",    4.00,  "empanada.jpg"),
            ("Torta de Chocolate",  45.00,  "torta_chocolate.jpg"),
            ("Torta Tres Leches",   50.00,  "tres_leches.jpg"),
            ("Pie de Manzana",      25.00,  "pie_manzana.jpg"),
            ("Cheesecake",          30.00,  "cheesecake.jpg"),
            ("Brownie",              6.00,  "brownie.jpg"),
            ("Alfajor",              3.00,  "alfajor.jpg"),
            ("Milhojas",             7.00,  "milhojas.jpg"),
            ("Donas",                4.00,  "donas.jpg"),
            ("Cupcake",              5.00,  "cupcake.jpg"),
            ("Galletas de Chocolate",8.00,  "galletas.jpg"),
        ]
        for nombre, precio, imagen in productos:
            db.session.add(Producto(nombre=nombre, precio=precio, imagen=imagen))

    if not Usuario.query.filter_by(rol="admin").first():
        db.session.add(Usuario(usuario="admin", password="admin123", rol="admin"))

    db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
