import mysql.connector
from mysql.connector import Error
from config import *
import os


# =============================
# CONEXÃO COM O BANCO DE DADOS
# =============================
def conectar():
    try:
        conexao = mysql.connector.connect(
            host=HOST,
            user=USER,
            password=PASSWORD,
            database=DATABASE
        )
        if conexao.is_connected():
            return conexao
    except Error as erro:
        print(f"ERRO AO CONECTAR: {erro}")
        return None



# =============================
# USUÁRIOS
# =============================

# ---- ADICIONAR USUÁRIO ----
def adicionar_usuario(nome, usuario, senha, foto='default.png'):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO usuario (nome, `user`, senha, foto) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (nome, usuario, senha, foto))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"Erro ao adicionar usuário: {erro}")
        return False, erro



# ---- VERIFICAR LOGIN ----
def verificar_usuario(usuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT * FROM usuario WHERE `user` = %s AND ativo = 1"
            cursor.execute(sql, (usuario,))
            return cursor.fetchone()
    except Error as erro:
        print(f"Erro ao verificar usuário: {erro}")
        return None



# ---- LISTAR USUÁRIOS ----
def listar_usuarios():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("SELECT * FROM usuario ORDER BY idusuario DESC")
            return cursor.fetchall()
    except Error as erro:
        print("Erro ao listar usuários:", erro)
        return []



# ---- BUSCAR USUÁRIO POR ID ----
def buscar_usuario_por_id(idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("SELECT * FROM usuario WHERE idusuario = %s", (idusuario,))
            return cursor.fetchone()
    except Error as erro:
        print("Erro ao buscar usuário:", erro)
        return None



# ---- ATUALIZAR PERFIL ----
def atualizar_perfil(idusuario, nome, foto):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE usuario SET nome = %s, foto = %s WHERE idusuario = %s"
            cursor.execute(sql, (nome, foto, idusuario))
            conexao.commit()
            return True
    except Error as erro:
        print("Erro ao atualizar perfil:", erro)
        return False



# ---- ALTERAR NOME E USER ----
def editar_perfil2(nome, user, foto, idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE usuario SET nome = %s, `user` = %s, foto = %s WHERE idusuario = %s"
            cursor.execute(sql, (nome, user, foto, idusuario))
            conexao.commit()
            return True
    except Error as erro:
        print("Erro ao editar perfil:", erro)
        return False



# ---- ALTERAR STATUS ----
def alterar_status_usuario(idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)

            cursor.execute("SELECT ativo FROM usuario WHERE idusuario = %s", (idusuario,))
            usuario = cursor.fetchone()

            if usuario:
                novo_status = 0 if usuario['ativo'] else 1
                cursor.execute("UPDATE usuario SET ativo = %s WHERE idusuario = %s", (novo_status, idusuario))
                conexao.commit()
                return True
            return False

    except Error as erro:
        print("Erro ao alterar status:", erro)
        return False



# =============================
# POSTS
# =============================

def inserir_post(titulo, conteudo, idusuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO post (titulo, conteudo, idusuario) VALUES (%s, %s, %s)"
            cursor.execute(sql, (titulo, conteudo, idusuario))
            conexao.commit()
            return True
    except Error as erro:
        print("Erro ao inserir post:", erro)
        return False



def listar_post():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("""
                SELECT 
                    p.*, 
                    u.nome,
                    u.`user`,
                    u.foto,
                    (SELECT COUNT(*) FROM curtida WHERE idpost = p.idpost) AS likes
                FROM post p
                JOIN usuario u ON u.idusuario = p.idusuario
                ORDER BY idpost DESC
            """)
            posts = cursor.fetchall()
            return posts
    except Error as erro:
        print("Erro ao listar posts:", erro)
        return []



def excluir_post(idpost):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            cursor.execute("DELETE FROM post WHERE idpost = %s", (idpost,))
            conexao.commit()
            return True
    except Error as erro:
        print("Erro ao excluir post:", erro)
        return False



# =============================
# CURTIDAS
# =============================

def toggle_like(idusuario, idpost):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()

            cursor.execute("SELECT * FROM curtida WHERE idusuario = %s AND idpost = %s",
                           (idusuario, idpost))
            existe = cursor.fetchone()

            if existe:
                cursor.execute("DELETE FROM curtida WHERE idusuario = %s AND idpost = %s",
                               (idusuario, idpost))
            else:
                cursor.execute("INSERT INTO curtida (idusuario, idpost) VALUES (%s, %s)",
                               (idusuario, idpost))

            conexao.commit()
            return True

    except Error as erro:
        print("Erro no like:", erro)
        return False



# =============================
# COMENTÁRIOS
# =============================

def adicionar_comentario(idusuario, idpost, texto):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO comentario (idusuario, idpost, comentario) VALUES (%s, %s, %s)"
            cursor.execute(sql, (idusuario, idpost, texto))
            conexao.commit()
            return True
    except Error as erro:
        print("Erro ao adicionar comentário:", erro)
        return False



def listar_comentarios(idpost):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = """
                SELECT c.*, u.nome, u.`user`, u.foto 
                FROM comentario c
                JOIN usuario u ON u.idusuario = c.idusuario
                WHERE c.idpost = %s
                ORDER BY c.idcomentario DESC
            """
            cursor.execute(sql, (idpost,))
            return cursor.fetchall()

    except Error as erro:
        print("Erro ao listar comentários:", erro)
        return []



# =============================
# DASHBOARD
# =============================

def totais():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)

            cursor.execute("SELECT total_posts FROM vw_post")
            total_posts = cursor.fetchone()

            cursor.execute("SELECT total_usuarios FROM vw_usuarios")
            total_usuarios = cursor.fetchone()

            return (
                total_posts["total_posts"] if total_posts else 0,
                total_usuarios["total_usuarios"] if total_usuarios else 0
            )
    except Error as erro:
        print("Erro ao pegar totais:", erro)
        return 0, 0
