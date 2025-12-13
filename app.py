from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os

from bd import (
    adicionar_usuario,
    verificar_usuario,
    listar_post,
    inserir_post,
    toggle_like,
    adicionar_comentario,
    listar_comentarios,
    listar_usuarios,
    buscar_usuario_por_id,
    editar_perfil2,
    alterar_status_usuario,
    totais
)

from config import SECRET_KEY, USUARIO_ADMIN, SENHA_ADMIN

app = Flask(__name__)
app.secret_key = SECRET_KEY

UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ===============================
# FUNÇÕES AUXILIARES
# ===============================
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ===============================
# ROTAS PRINCIPAIS
# ===============================
@app.route("/")
def index():
    postagens = listar_post()
    return render_template("index.html", postagens=postagens)


# ===============================
# CADASTRO
# ===============================
@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "GET":
        return render_template("cadastro.html")

    nome = request.form.get("nome", "").strip()
    user = request.form.get("user", "").strip().lower()
    senha = request.form.get("senha", "").strip()

    if not nome or not user or not senha:
        flash("Preencha todos os campos!")
        return redirect("/cadastro")

    senha_hash = generate_password_hash(senha)
    foto_usuario = "default.png"

    if "foto" in request.files:
        file = request.files["foto"]
        if file and allowed_file(file.filename):
            ext = file.filename.rsplit(".", 1)[1].lower()
            filename = secure_filename(f"{user}_perfil.{ext}")
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            foto_usuario = filename

    resultado = adicionar_usuario(nome, user, senha_hash, foto_usuario)

    if isinstance(resultado, tuple):
        sucesso, erro = resultado
    else:
        sucesso = resultado
        erro = None

    if sucesso:
        flash("Cadastro realizado com sucesso!")
        return redirect("/login")
    else:
        flash("Usuário já existe ou erro no cadastro.")
        print(erro)
        return redirect("/cadastro")


# ===============================
# LOGIN
# ===============================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    user = request.form["user"].strip()
    senha = request.form["senha"].strip()

    # LOGIN ADMIN
    if user == USUARIO_ADMIN and senha == SENHA_ADMIN:
        session["admin"] = True
        return redirect("/dashboard")

    usuario = verificar_usuario(user)

    if usuario and check_password_hash(usuario["senha"], senha):
        if usuario["ativo"] == 0:
            flash("Usuário bloqueado!")
            return redirect("/login")

        session["idusuario"] = usuario["idusuario"]
        session["user"] = usuario["user"]
        session["nome"] = usuario["nome"]
        session["foto"] = usuario["foto"]
        return redirect("/")

    flash("Usuário ou senha incorretos!")
    return redirect("/login")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ===============================
# POSTS
# ===============================
@app.route("/postar", methods=["POST"])
def postar():
    if "idusuario" not in session:
        return redirect("/login")

    titulo = request.form["titulo"]
    conteudo = request.form["conteudo"]

    inserir_post(titulo, conteudo, session["idusuario"])
    return redirect("/")


# ===============================
# CURTIDAS
# ===============================
@app.route("/curtir/<int:idpost>")
def curtir(idpost):
    if "idusuario" not in session:
        return redirect("/login")

    toggle_like(session["idusuario"], idpost)
    return redirect("/")


# ===============================
# COMENTÁRIOS
# ===============================
@app.route("/comentar/<int:idpost>", methods=["POST"])
def comentar(idpost):
    if "idusuario" not in session:
        return redirect("/login")

    texto = request.form["comentario"]
    adicionar_comentario(session["idusuario"], idpost, texto)
    return redirect("/")


# ===============================
# PERFIL
# ===============================
@app.route("/perfil", methods=["GET", "POST"])
def perfil():
    if "idusuario" not in session:
        return redirect("/login")

    usuario = buscar_usuario_por_id(session["idusuario"])

    if request.method == "GET":
        return render_template(
            "perfil.html",
            nome=usuario["nome"],
            user=usuario["user"],
            foto=usuario["foto"]
        )

    nome = request.form["nome"].strip()
    user = request.form["user"].strip()
    foto = request.files.get("foto")
    nome_foto = usuario["foto"]

    if foto and allowed_file(foto.filename):
        ext = foto.filename.rsplit(".", 1)[1].lower()
        nome_foto = f"{session['idusuario']}.{ext}"
        foto.save(os.path.join(app.config["UPLOAD_FOLDER"], nome_foto))

    editar_perfil2(nome, user, nome_foto, session["idusuario"])

    session["nome"] = nome
    session["user"] = user
    session["foto"] = nome_foto

    flash("Perfil atualizado!")
    return redirect("/perfil")


# ===============================
# DASHBOARD ADMIN
# ===============================
@app.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect("/login")

    usuarios = listar_usuarios()
    total_posts, total_usuarios = totais()

    return render_template(
        "dashboard.html",
        usuarios=usuarios,
        total_posts=total_posts,
        total_usuarios=total_usuarios
    )


@app.route("/admin/status/<int:idusuario>")
def status_usuario(idusuario):
    if "admin" not in session:
        return redirect("/login")

    alterar_status_usuario(idusuario)
    return redirect("/dashboard")


# ===============================
# EXECUÇÃO
# ===============================
if __name__ == "__main__":
    app.run(debug=True)
