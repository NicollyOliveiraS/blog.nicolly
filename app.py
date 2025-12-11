from flask import Flask, render_template, request, redirect, flash, session
from bd import *
import mysql.connector
import os
from werkzeug.security import generate_password_hash,check_password_hash
from werkzeug.utils import secure_filename # 🚨 IMPORT NECESSÁRIO PARA ARQUIVOS 🚨
from config import *


#Acessar as variáveis
secret_key = SECRET_KEY
usuario_admin = USUARIO_ADMIN
senha_admin = SENHA_ADMIN
# Configuração do Flask
app = Flask(__name__)
app.secret_key = secret_key 
#conf pasta upload
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')

# 🚨 CONFIGURAÇÕES PARA UPLOAD DE FOTOS 🚨
UPLOAD_FOLDER = 'static/uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
# ----------------------------------------

# helper para deletar usuário (retorna True/False)
def deletar_usuario_helper(idusuario): # Renomeado para evitar conflito com a função do bd.py
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            cursor.execute("DELETE FROM usuario WHERE idusuario = %s", (idusuario,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        return False


# página inicial
@app.route('/')
def index():
    postagens = listar_post()
    
    idusuario_logado = session.get('idusuario') # ID do usuário logado ou None
    
    # Adicionar status de curtida e dados de comentários a cada post
    for post in postagens:
        # Lógica de Curtidas
        post['likes'] = get_likes_count(post['idpost'])
        post['liked'] = is_liked(idusuario_logado, post['idpost']) if idusuario_logado else False
        
        # Lógica de Comentários
        post['comentarios'] = listar_comentarios(post['idpost'])

    # Verifica se há um comentário para edição vindo da rota GET /editarcomentario
    comentario_editar = session.pop('comentario_editar', None)

    return render_template('index.html', postagens=postagens, comentario_editar=comentario_editar)


# rota do form de postagem
@app.route('/novopost', methods=['GET','POST'])
def novopost():
    if 'idusuario' not in session:
        flash("Você precisa estar logado para postar!")
        return redirect('/login')
    
    if request.method == 'GET':
        return redirect('/')
    else:
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()
        idUsuario = session['idusuario']

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect('/')
        post = adicionar_post(titulo, conteudo, idUsuario)

        if post:
            flash("Post realizado com sucesso")
        else:
           flash("Erro! falha ao postar!")

        return redirect('/')

# editar o post
@app.route('/editarpost/<int:idpost>', methods=['GET','POST'])
def editarpost(idpost):
    if 'user' not in session and 'admin' not in session: 
        flash("Acesso não autorizado.")
        return redirect('/')
    
    # Lógica de permissão (Admin ou Autor)
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("SELECT idusuario FROM post WHERE idpost = %s", (idpost,))
            autor = cursor.fetchone()
            
            is_author = autor and autor['idusuario'] == session.get('idusuario')
            is_admin = 'admin' in session
            
            if not (is_author or is_admin):
                flash("Você não tem permissão para editar esta postagem.")
                return redirect('/')
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        flash("Houve um erro! Tente mais tarde!")
        return redirect('/')
    
    if request.method == 'GET':
        try:
            with conectar() as conexao:
                cursor = conexao.cursor(dictionary=True)
                cursor.execute("SELECT * FROM post WHERE idpost = %s", (idpost,))
                post = cursor.fetchone()
                postagens = listar_post()
                return render_template('index.html', postagens=postagens, post=post)

        except mysql.connector.Error as erro:
            print(f"Erro de bd! Erro:{erro}")
            flash("Houve um erro! Tente mais tarde!")
            return redirect('/')
        
    if request.method == "POST":        
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect(f'/editarpost/{idpost}')
        sucesso = atualizar_post(titulo,conteudo,idpost)
        if sucesso:
            flash("Post atualizado com sucesso!")
            
        else:
            flash("Erro ao atualizar post!")
        return redirect('/')
    
@app.route('/excluirpost/<int:idpost>')
def excluirpost(idpost):
    if not session:
        print("Usuário não autorizado rota excluir")
        return redirect('/')
    
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            
            is_admin = 'admin' in session
            
            if not is_admin:
                cursor.execute("SELECT idusuario FROM post WHERE idpost = %s", (idpost,))
                autor_post = cursor.fetchone()
                if not autor_post or autor_post['idusuario'] != session.get('idusuario'):
                    print("Tentativa de exclusão inválida!")
                    return redirect('/')
            
         
            cursor.execute("DELETE FROM post WHERE idpost = %s", (idpost,))
            conexao.commit()
            flash("Post excluido com sucesso!")
            if is_admin:
                return redirect('/dashboard')
            else:
                return redirect('/')

    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de bd! Erro:{erro}")
        flash("Erro! falha ao postar!")
        return redirect('/')

               
@app.route('/login', methods= ['GET', 'POST'])
def login():
    if request.method =="GET": 
        return render_template('login.html')
    elif request.method == "POST":
        usuario = request.form['User'].lower().strip()
        senha = request.form['Senha'].strip()

        if not usuario or not senha:
            flash("Preencha todos os campos!")
            return redirect('/login')
        if usuario == usuario_admin and senha == senha_admin:
            session['admin'] = True
            return redirect('/dashboard')
        
        resultado, usuario_encontrado = verificar_usuario(usuario, senha)
        if resultado:
            if usuario_encontrado['ativo'] == 0:
                flash("Usuário bloqueado! Contate o adm.")
                return redirect('/login')
            
            if usuario_encontrado['senha'] == '1234':
                session['idusuario'] = usuario_encontrado['idusuario']
                return render_template('novasenha.html')
            
            session['idusuario'] = usuario_encontrado['idusuario']
            session['user'] = usuario_encontrado['user']
            session['nome'] = usuario_encontrado['nome'] # 🚨 Novo: armazena nome na sessão 🚨
            session['foto'] = usuario_encontrado['foto']
            return redirect('/')

        else:
            flash("Usuário ou senha incorretos")
            return redirect('/login')
        
@app.route('/dashboard')
def dashboard():
    if not session or "admin" not in session:
        return redirect('/')
     
    usuarios = listar_usuarios()
    posts = listar_post()
    total_posts, total_usuarios = totais()
    return render_template('dashboard.html', posts=posts, usuarios=usuarios,  total_posts=total_posts, total_usuarios=total_usuarios)


@app.route('/logout')
def logout():
    session.clear() 
    return redirect('/')

# cadastro do usuário
# No app.py, localize a rota @app.route('/cadastro', methods=['GET','POST'])
# e substitua-a por esta:

@app.route('/cadastro', methods=['GET','POST'])
def cadastro():
    if request.method == 'GET':
        return render_template('cadastro.html')
    
    elif request.method == 'POST':
        nome = request.form.get('nome').strip()
        usuario = request.form.get('user').lower().strip()
        senha = request.form.get('senha').strip()

        if not nome or not usuario or not senha:
            flash('Preencha todos os campos!')
            return redirect('/cadastro')

        usuario = usuario.lower()
        senha_hash = generate_password_hash(senha)

        foto_usuario = "default.png" # Define a foto padrão inicialmente

        # 🚨 NOVA LÓGICA DE UPLOAD NO CADASTRO 🚨
        if 'foto' in request.files:
            file = request.files['foto']
            
            # Se um arquivo foi enviado E é permitido
            if file and allowed_file(file.filename):
                # Gerar um nome de arquivo seguro. Usaremos o 'user' como parte do nome.
                extensao = file.filename.rsplit('.', 1)[1].lower()
                # Ex: "joaozinho_profile.png"
                nome_seguro_foto = f"{usuario}_profile.{extensao}"
                filename_safe = secure_filename(nome_seguro_foto)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename_safe))
                foto_usuario = filename_safe # Atualiza para o nome da foto enviada
            elif file.filename != '':
                # Se um arquivo foi enviado mas não é permitido
                flash("Formato de imagem não permitido! Use PNG, JPG, JPEG ou GIF.")
                return redirect('/cadastro')
        # 🚨 FIM DA NOVA LÓGICA 🚨
        foto = "placeholder.jpg"
        retorno = adicionar_usuario(nome, usuario, senha_hash, foto) # Passa a foto_usuario

        if isinstance(retorno, tuple):
            resultado, erro = retorno
        else:
            resultado = retorno
            erro = None

        if resultado:
            flash("Usuário cadastrado com sucesso!")
            return redirect('/login')
        else:
            if erro is not None and getattr(erro, 'errno', None) == 1062:
                flash("Esse user já existe. Tente outro!")
            else:
                flash("Erro ao cadastrar! Procure o suporte.")
            return redirect('/cadastro')
           
@app.route('/usuario/status/<int:idusuario>')
def status_usuario(idusuario):
    if not session or "admin" not in session:
        return redirect('/')

    sucesso = alterar_status(idusuario)
    if sucesso:
        flash("Status alterado com sucesso!")
    else:
        flash("Erro ao alterar status!")

    return redirect('/dashboard')
        

@app.route('/usuario/excluir/<int:idusuario>')
def excluir_usuario(idusuario):
    if 'admin' not in session:
        return redirect('/')
    sucesso = deletar_usuario_helper(idusuario) # Usando helper
    if sucesso:
        flash("Usuário excluído com sucesso!")
    else:
        flash("Erro ao excluir usuário!")

    return redirect('/dashboard')

@app.route('/usuario/reset/<int:idusuario>')
def reset(idusuario):
    if 'admin' not in session:
        return redirect('/')
    
    sucesso = reset_senha(idusuario)
    if sucesso:
        flash("Senha resetada para '1234' com sucesso!")
    else:
        flash("Erro ao resetar senha!")
    return redirect('/dashboard')

@app.route('/usuario/novasenha', methods=['GET','POST'])
def novasenha():
    if 'idusuario' not in session:
        return redirect('/')
    if request.method == 'GET':
        return render_template('novasenha.html')

    if request.method == 'POST':
        senha = request.form['novasenha'].strip()
        confirmacao = request.form['confirmarsenha'].strip()
        if not senha or not confirmacao:
            flash('Preencha todos os campos')
            return render_template('novasenha.html')
        if senha != confirmacao:
            flash('As senhas não são iguais!')
            return render_template('novasenha.html')
        if senha == '1234':
            flash('A senha precisa ser alterada!')
            return render_template('novasenha.html')

        senha_hash = generate_password_hash(senha)
        idusuario = session['idusuario']
        sucesso = alterar_senha(senha_hash, idusuario)
        if sucesso:
            flash('Senha alterada com sucesso!')
            if 'user' in session:
                return redirect('/perfil')
            return redirect('/login')
        else:
            flash('Erro no cadastro da nova senha!')
            return redirect('novasenha.html')
        
@app.route("/curtir/<int:idpost>")
def curtir(idpost):
    if 'idusuario' not in session:
        flash("Você precisa estar logado para curtir!")
        return redirect('/login')

    sucesso, acao = toggle_like(session['idusuario'], idpost)
    
    if sucesso:
        if acao == "curtiu":
            flash("Você curtiu a publicação!")
        elif acao == "descurtiu":
            flash("Você descurtiu a publicação.")
    else:
        flash("Erro ao processar a curtida/descurtida.")
        
    return redirect('/')

# ROTA PARA COMENTÁRIOS E RESPOSTAS
@app.route('/comentar', methods=['POST'])
def comentar():
    if 'idusuario' not in session:
        flash("Você precisa estar logado para comentar!")
        return redirect('/login')

    idusuario = session['idusuario']
    idpost = request.form.get('idpost')
    comentario_texto = request.form.get('comentario').strip()
    idcomentario_pai = request.form.get('idcomentario_pai')
    
    try:
        idpost = int(idpost)
        idcomentario_pai = int(idcomentario_pai) if idcomentario_pai else None
    except (ValueError, TypeError):
        flash("Dados inválidos para postagem ou comentário.")
        return redirect('/')

    if not comentario_texto:
        flash("O comentário não pode estar vazio.")
        return redirect('/')
    
    sucesso = adicionar_comentario(idusuario, idpost, comentario_texto, idcomentario_pai)
    
    if sucesso:
        flash("Comentário adicionado com sucesso!")
    else:
        flash("Erro ao adicionar o comentário.")
        
    return redirect('/')

# ROTA PARA EXCLUIR COMENTÁRIOS
@app.route('/excluircomentario/<int:idcomentario>')
def excluircomentario(idcomentario):
    if 'idusuario' not in session and 'admin' not in session:
        flash("Você precisa estar logado para excluir comentários.")
        return redirect('/')

    comentario = buscar_comentario(idcomentario)
    if not comentario:
        flash("Comentário não encontrado.")
        return redirect('/')
    
    is_author = comentario['idusuario'] == session.get('idusuario')
    is_admin = 'admin' in session

    if not (is_author or is_admin):
        flash("Você não tem permissão para excluir este comentário.")
        return redirect('/')

    if excluir_comentario(idcomentario):
        flash("Comentário excluído com sucesso!")
    else:
        flash("Erro ao excluir comentário.")

    return redirect('/')

# ROTA PARA EDITAR COMENTÁRIOS
@app.route('/editarcomentario/<int:idcomentario>', methods=['GET', 'POST'])
def editarcomentario(idcomentario):
    if 'idusuario' not in session:
        flash("Você precisa estar logado para editar comentários.")
        return redirect('/login')

    comentario = buscar_comentario(idcomentario)
    if not comentario:
        flash("Comentário não encontrado.")
        return redirect('/')
    
    if comentario['idusuario'] != session.get('idusuario'):
        flash("Você não tem permissão para editar este comentário.")
        return redirect('/')

    if request.method == 'POST':
        novo_texto = request.form.get('comentario').strip()
        if not novo_texto:
            flash("O comentário não pode estar vazio.")
            return redirect('/') 
        
        if atualizar_comentario(idcomentario, novo_texto):
            flash("Comentário atualizado com sucesso!")
        else:
            flash("Erro ao atualizar o comentário.")
            
        return redirect('/')
    
    # GET: Armazena o comentário na sessão e redireciona para a home para renderizar o formulário inline
    session['comentario_editar'] = comentario
    return redirect('/')

# 🚨 ROTAS DE PERFIL E EDIÇÃO 🚨
@app.route('/usuario/<int:idusuario>')
def perfil_usuario(idusuario):
    usuario_perfil = buscar_usuario_por_id(idusuario)

    if not usuario_perfil:
        flash("Usuário não encontrado ou inativo.")
        return redirect('/')
    
    return render_template('usuario.html', perfil=usuario_perfil)


@app.route('/usuario/editar_perfil', methods=['GET', 'POST'])
def editar_perfil():
    if 'idusuario' not in session:
        flash("Você precisa estar logado para editar seu perfil.")
        return redirect('/login')

    idusuario = session['idusuario']
    usuario_atual = buscar_usuario_por_id(idusuario) 

    if request.method == 'GET':
        return render_template('editar_perfil.html', perfil=usuario_atual)

    elif request.method == 'POST':
        nome = request.form['nome'].strip()
        
        if not nome:
            flash("O nome não pode ser vazio.")
            return redirect('/usuario/editar_perfil')

        nome_foto = usuario_atual.get('foto', 'default.png')  # Mantém a foto atual

        # Lógica de Upload de Arquivo
        if 'foto' in request.files:
            file = request.files['foto']
            
            if file and allowed_file(file.filename):
                # Usar o ID do usuário como nome para garantir unicidade
                extensao = file.filename.rsplit('.', 1)[1].lower()
                nome_foto = f"{idusuario}_perfil.{extensao}"
                filename_safe = secure_filename(nome_foto)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename_safe))
            elif file.filename != '':
                flash("Formato de imagem não permitido! Use PNG, JPG ou GIF.")
                return redirect('/usuario/editar_perfil')

        # Atualizar no Banco de Dados
        sucesso = atualizar_perfil(idusuario, nome, nome_foto)
        
        if sucesso:
            # Atualiza o nome de exibição na sessão
            session['user'] = usuario_atual['user']  # se tiver campo 'user' no update

            # Nota: session['user'] é o campo 'user' (login), que não é alterado aqui.
            flash("Perfil atualizado com sucesso!")
        else:
            flash("Erro ao atualizar o perfil. Tente novamente.")

        return redirect(f'/usuario/{idusuario}')

@app.route('/perfil', methods=['GET','POST'])
def perfil():
    if 'user' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        lista_usuarios= listar_usuarios()
        usuario = None
        for u in lista_usuarios:
            if u['idusuario'] == session['idusuario']:
                usuario = u
                break
        return render_template('perfil.html',
                                nome=usuario['nome'],
                                user=usuario['user'],
                                foto=usuario['foto'])
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        user = request.form['user'].strip()
        foto = request.files['foto']
        idusuario = session['idusuario']
        nome_foto = ""

        if not nome or not user:
            flash('Os campos Nome e User não podem estar vazios!')
            return redirect('/perfil')
        if foto:
            if foto.filename == '':
                flash('Arquivo inválido!')
                return redirect('/perfil')
            extensao = foto.filename.rsplit('.',1)[-1].lower() #rsplit divide o nome do arquivo e o ,1 corta somente uma vez 
            if extensao not in ('png', 'jpg', 'webp'):
                flash("Extensão inválida!")
                return redirect('/perfil')
            if len(foto.read()) > 2 * 1024 * 1024:
                flash("Arquivo acima de 2MB não é aceito!")
                return redirect('/perfil')
            
            foto.seek(0)
            nome_foto = f"{idusuario}.{extensao}"
           
        

        sucesso = editar_perfil2(nome,user,nome_foto,idusuario)
        if sucesso:
            session['nome'] = nome
            session['user'] = user
            if foto:
                foto.save(f"static/uploads/{nome_foto}")
            flash("Dados alterados com sucesso!")
        else:
            flash("Erro ao alterar os dados!")
        return redirect('/perfil')

# pag não encontrada
@app.errorhandler(404)
def pagina_nao_encontrada_404(error):
    return render_template('erro404.html'), 404


@app.errorhandler(500)
def pagina_nao_encontrada_500(error):
    return render_template('erro500.html'), 500


# sempre no final do arquivo
if __name__ =="__main__":
    app.run(debug=True)