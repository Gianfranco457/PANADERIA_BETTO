
from flask import Flask,render_template,request,redirect,url_for,session,flash
from flask_sqlalchemy import SQLAlchemy

app=Flask(__name__)
app.secret_key="secret123"
app.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///panaderia.db"
db=SQLAlchemy(app)

class Usuario(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    usuario=db.Column(db.String(100),unique=True)
    password=db.Column(db.String(100))
    rol=db.Column(db.String(20),default="cliente")

class Producto(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    nombre=db.Column(db.String(100))
    precio=db.Column(db.Float)
    imagen=db.Column(db.String(200))

@app.route("/")
def inicio():

    cantidad = len(session.get("carrito", []))

    return render_template(
        "index.html",
        productos=Producto.query.all(),
        cantidad=cantidad
    )

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=Usuario.query.filter_by(usuario=request.form["usuario"],password=request.form["password"]).first()
        if u:
            session["usuario"]=u.usuario
            session["rol"]=u.rol
            return redirect("/")
    return render_template("login.html")

@app.route("/registro",methods=["GET","POST"])
def registro():
    if request.method=="POST":
        db.session.add(Usuario(usuario=request.form["usuario"],password=request.form["password"]))
        db.session.commit()
        return redirect("/login")
    return render_template("registro.html")

@app.route("/admin")
def admin():
    return render_template("admin.html",
        usuarios=Usuario.query.all(),
        productos=Producto.query.all())

@app.route("/agregar_producto", methods=["POST"])
def agregar_producto():

    db.session.add(
        Producto(
            nombre=request.form["nombre"],
            precio=float(request.form["precio"]),
            imagen=request.form["imagen"]
        )
    )

    db.session.commit()

    return redirect("/admin")

@app.route("/agregar_carrito/<int:id>", methods=["POST"])
def agregar_carrito(id):

    producto = Producto.query.get(id)

    if "carrito" not in session:
        session["carrito"] = []

    carrito = session["carrito"]

    carrito.append({
        "id": producto.id,
        "nombre": producto.nombre,
        "precio": producto.precio
    })

    session["carrito"] = carrito

    return redirect("/")

@app.route("/carrito")
def carrito():
    productos = session.get("carrito", [])
    total = sum(p["precio"] for p in productos)

    return render_template(
        "carrito.html",
        productos=productos,
        total=total
    )

@app.route("/eliminar_carrito/<int:indice>")
def eliminar_carrito(indice):

    carrito = session.get("carrito", [])

    if 0 <= indice < len(carrito):
        carrito.pop(indice)

    session["carrito"] = carrito

    return redirect("/carrito")

@app.route("/eliminar_producto/<int:id>")
def eliminar_producto(id):

    producto = db.session.get(Producto, id)

    if producto:
        db.session.delete(producto)
        db.session.commit()

    return redirect("/admin")

@app.route("/editar_producto/<int:id>", methods=["GET","POST"])
def editar_producto(id):

    producto = db.session.get(Producto, id)

    if request.method == "POST":

        producto.nombre = request.form["nombre"]
        producto.precio = float(request.form["precio"])
        producto.imagen = request.form["imagen"]

        db.session.commit()

        return redirect("/admin")

    return render_template(
        "editar_producto.html",
        producto=producto
    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

with app.app_context():
    db.create_all()

    if Producto.query.count() == 0:

        productos = [

            ("Pan Francés", 0.50, "pan_frances.jpg"),
            ("Pan Integral", 1.00, "pan_integral.jpg"),
            ("Pan de Yema", 0.80, "pan_yema.jpg"),
            ("Pan Ciabatta", 2.50, "ciabatta.jpg"),
            ("Pan de Molde", 4.50, "molde.jpg"),
            ("Croissant", 3.50, "croissant.jpg"),
            ("Pan con Pasas", 1.50, "pasas.jpg"),
            ("Pan de Ajo", 2.00, "ajo.jpg"),
            ("Pan Hamburguesa", 1.20, "hamburguesa.jpg"),
            ("Empanada de Pollo", 4.00, "empanada.jpg"),

            ("Torta de Chocolate", 45.00, "torta_chocolate.jpg"),
            ("Torta Tres Leches", 50.00, "tres_leches.jpg"),
            ("Pie de Manzana", 25.00, "pie_manzana.jpg"),
            ("Cheesecake", 30.00, "cheesecake.jpg"),
            ("Brownie", 6.00, "brownie.jpg"),
            ("Alfajor", 3.00, "alfajor.jpg"),
            ("Milhojas", 7.00, "milhojas.jpg"),
            ("Donas", 4.00, "donas.jpg"),
            ("Cupcake", 5.00, "cupcake.jpg"),
            ("Galletas de Chocolate", 8.00, "galletas.jpg")

        ]

        for nombre, precio, imagen in productos:
            db.session.add(
                Producto(
                    nombre=nombre,
                    precio=precio,
                    imagen=imagen
                )
            )

        db.session.commit()

if __name__=="__main__":
    app.run(debug=True)
