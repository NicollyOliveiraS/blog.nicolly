import mysql.connector
from werkzeug.security import check_password_hash
from config import * # importando as variáveis do config.py


# Função para se conectar ao Banco de Dados SQL
def conectar():
    conexao = mysql.connector.connect(
        host=HOST,   # variável do config.py
        user=USER,   # variável do config.py
        password=PASSWORD,   # variável do config.py
        database=DATABASE   
    )
    if conexao.is_connected():
        print("Conexão com BD OK!")
    
    return conexao

# Função para listar as postagens
def listar_post():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            # Retorna dados do post e do autor (user, nome, foto)
            sql = "SELECT p.*, u.user, u.nome, u.foto, u.idusuario FROM post p INNER JOIN usuario u ON u.idusuario = p.idusuario WHERE u.ativo = 1 ORDER BY idpost DESC"
            cursor.execute(sql)
            return cursor.fetchall()
        
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        return[] 
    
def adicionar_post(titulo,conteudo,idUsuario):

    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO post (titulo,conteudo,idUsuario) VALUES (%s, %s, %s)"
            cursor.execute(sql,(titulo,conteudo,idUsuario))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de bd! Erro:{erro}")
        return False
    
def listar_usuarios():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("SELECT * FROM usuario")
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        return[]   
    
# 🚨 CORRIGIDO: Adicionado campo 'foto' 🚨
def adicionar_usuario(nome,usuario,senha, foto='placeholder.jpg'):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO usuario (nome,user,senha, foto) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql,(nome,usuario,senha, foto))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        return False, erro
    
# Correção em bd.py para a função verificar_usuario
def verificar_usuario(usuario, senha):
    try:
        usuario_lower = usuario.lower()
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT * FROM usuario WHERE user = %s"
            cursor.execute(sql, (usuario_lower,))
            usuario_encontrado = cursor.fetchone()
            if usuario_encontrado:
                # Permite login com senha padrão 1234
                if usuario_encontrado['senha'] == '1234' and senha == '1234':
                    return True, usuario_encontrado
                
                if check_password_hash(usuario_encontrado['senha'], senha):
                    return True, usuario_encontrado
                    
            return False, None
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        return False, None
    
def alterar_status(idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT ativo FROM usuario WHERE idusuario = %s"
            cursor.execute(sql, (idusuario,))
            status = cursor.fetchone()

            if status['ativo']==1:
                sql = "UPDATE usuario SET ativo = 0 WHERE idusuario = %s"
            else:
                sql = "UPDATE usuario SET ativo = 1 WHERE idusuario = %s"
            
            cursor.execute(sql, (idusuario,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de bd! Erro:{erro}")
        return False
    
# Mantive sua função deletar_usuario, mas o app.py pode usar um helper para não confundir
def deletar_usuario(idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "DELETE FROM usuario WHERE idusuario = %s"
            cursor.execute(sql, (idusuario,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de bd! Erro:{erro}")
        return False

def atualizar_post(titulo,conteudo,idpost):
    try:
         with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE post SET titulo=%s, conteudo=%s WHERE idpost = %s"
            cursor.execute(sql,(titulo,conteudo,idpost))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de bd! Erro:{erro}")
        return False
    
def totais():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)

            cursor.execute("SELECT total_posts FROM vw_post")
            total_posts = cursor.fetchone()

            cursor.execute("SELECT total_usuarios FROM vw_usuarios")
            total_usuarios = cursor.fetchone()

            return (
                total_posts['total_posts'] if total_posts else 0,
                total_usuarios['total_usuarios'] if total_usuarios else 0
            )

    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        return 0,0

    
def reset_senha(idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "UPDATE usuario SET senha = '1234' WHERE idusuario = %s"
            cursor.execute(sql, (idusuario,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        conexao.rollback()
        return False

def alterar_senha( senha_hash,idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "UPDATE usuario SET senha = %s WHERE idusuario = %s"
            cursor.execute(sql, (senha_hash, idusuario))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"Erro de bd! Erro:{erro}")
        conexao.rollback()
        return False
        
# -----------------------------------------------------------
# 🚨 NOVAS FUNÇÕES: LIKES 🚨
# -----------------------------------------------------------

def toggle_like(idusuario, idpost):
    """Adiciona ou remove a curtida. Retorna (True/False, 'curtiu'/'descurtiu')"""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            # Verifica se já existe a curtida
            sql_check = "SELECT idcurtida FROM curtida WHERE idusuario = %s AND idpost = %s"
            cursor.execute(sql_check, (idusuario, idpost))
            curtida_existente = cursor.fetchone()

            if curtida_existente:
                # Se existe, remove (descurtir)
                sql_delete = "DELETE FROM curtida WHERE idcurtida = %s"
                cursor.execute(sql_delete, curtida_existente)
                acao = "descurtiu"
            else:
                # Se não existe, insere (curtir)
                sql_insert = "INSERT INTO curtida (idusuario, idpost) VALUES (%s, %s)"
                cursor.execute(sql_insert, (idusuario, idpost))
                acao = "curtiu"
            
            conexao.commit()
            return True, acao
            
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de BD ao dar like/deslike! Erro: {erro}")
        return False, None

def get_likes_count(idpost):
    """Conta quantas curtidas um post tem."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT COUNT(*) FROM curtida WHERE idpost = %s"
            cursor.execute(sql, (idpost,))
            count = cursor.fetchone()
            return count[0] if count else 0
    except mysql.connector.Error as erro:
        print(f"Erro de BD ao contar likes! Erro: {erro}")
        return 0

def is_liked(idusuario, idpost):
    """Verifica se o usuário já curtiu o post."""
    if not idusuario:
        return False
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT 1 FROM curtida WHERE idusuario = %s AND idpost = %s"
            cursor.execute(sql, (idusuario, idpost))
            return cursor.fetchone() is not None
    except mysql.connector.Error as erro:
        print(f"Erro de BD ao verificar like! Erro: {erro}")
        return False

# -----------------------------------------------------------
# 🚨 NOVAS FUNÇÕES: COMENTÁRIOS 🚨
# -----------------------------------------------------------

def adicionar_comentario(idusuario, idpost, comentario_texto, idcomentario_pai=None):
    """Adiciona um novo comentário ou resposta."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO comentario (idusuario, idpost, comentario, idcomentario_pai) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (idusuario, idpost, comentario_texto, idcomentario_pai))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de BD ao adicionar comentário! Erro: {erro}")
        return False

def listar_comentarios(idpost):
    """Lista comentários principais e suas respostas para um post."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            # Query para buscar todos os comentários e respostas, ordenados por data
            sql_all = """
                SELECT c.*, u.user, u.foto 
                FROM comentario c 
                JOIN usuario u ON c.idusuario = u.idusuario
                WHERE c.idpost = %s
                ORDER BY c.datacomentario ASC
            """
            cursor.execute(sql_all, (idpost,))
            comentarios_db = cursor.fetchall()
            
            comentarios_principais = []
            respostas_map = {} # Mapa para armazenar respostas por ID do pai

            # Processamento para estruturar comentários e respostas
            for c in comentarios_db:
                c['respostas'] = []
                if c['idcomentario_pai'] is None:
                    comentarios_principais.append(c)
                else:
                    if c['idcomentario_pai'] not in respostas_map:
                        respostas_map[c['idcomentario_pai']] = []
                    respostas_map[c['idcomentario_pai']].append(c)

            # Anexar respostas aos comentários principais
            for c in comentarios_principais:
                if c['idcomentario'] in respostas_map:
                    c['respostas'] = respostas_map[c['idcomentario']]

            return comentarios_principais

    except mysql.connector.Error as erro:
        print(f"Erro de BD ao listar comentários! Erro: {erro}")
        return []

def buscar_comentario(idcomentario):
    """Busca um único comentário pelo ID."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT * FROM comentario WHERE idcomentario = %s"
            cursor.execute(sql, (idcomentario,))
            return cursor.fetchone()
    except mysql.connector.Error as erro:
        print(f"Erro de BD ao buscar comentário! Erro: {erro}")
        return None

def excluir_comentario(idcomentario):
    """Exclui um comentário e todas as suas respostas (ON DELETE CASCADE é recomendado no DB)."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            # A exclusão das respostas deve ser tratada pelo ON DELETE CASCADE no seu script SQL
            sql = "DELETE FROM comentario WHERE idcomentario = %s"
            cursor.execute(sql, (idcomentario,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de BD ao excluir comentário! Erro: {erro}")
        return False
    
def atualizar_comentario(idcomentario, novo_texto):
    """Atualiza o texto de um comentário existente."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE comentario SET comentario = %s WHERE idcomentario = %s"
            cursor.execute(sql, (novo_texto, idcomentario))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de BD ao atualizar comentário! Erro: {erro}")
        return False


# -----------------------------------------------------------
# 🚨 NOVAS FUNÇÕES: PERFIL 🚨
# -----------------------------------------------------------

def buscar_usuario_por_id(idusuario):
    """Busca os dados de um usuário pelo ID, incluindo seus posts."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            
            # 1. Buscar dados do usuário (incluindo datacadastro)
            sql_user = "SELECT idusuario, nome, user, foto, datacadastro FROM usuario WHERE idusuario = %s AND ativo = 1"
            cursor.execute(sql_user, (idusuario,))
            usuario = cursor.fetchone()

            if usuario:
                # 2. Buscar posts do usuário
                sql_posts = "SELECT * FROM post WHERE idusuario = %s ORDER BY datapost DESC"
                cursor.execute(sql_posts, (idusuario,))
                posts = cursor.fetchall()
                usuario['posts'] = posts
            
            return usuario
            
    except mysql.connector.Error as erro:
        print(f"Erro de bd ao buscar usuário! Erro:{erro}")
        return None

def atualizar_perfil(idusuario, nome, nome_foto):
    """Atualiza o nome e a foto do usuário."""
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            # A query atualiza o nome e o campo 'foto'
            sql = "UPDATE usuario SET nome = %s, foto = %s WHERE idusuario = %s"
            cursor.execute(sql, (nome, nome_foto, idusuario))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de BD ao atualizar perfil! Erro: {erro}")
        return False
    
def editar_perfil2(nome,user,nome_foto,idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            if nome_foto:
                sql = "UPDATE usuario SET nome = %s, user = %s, foto = %s WHERE idusuario = %s"
                cursor.execute(sql, (nome,user, nome_foto, idusuario))
            else:
                sql = "UPDATE usuario SET nome = %s, user = %s WHERE idusuario = %s"
                cursor.execute(sql, (nome,user, idusuario))   
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"Erro de BD ao atualizar perfil! Erro: {erro}")
        return False