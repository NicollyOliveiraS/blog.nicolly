SECRET_KEY = "bl0g_n1c077y"     # senha secreta para sessão e outras coisas
USUARIO_ADMIN = "adm"        # senha do adm (alterar para uma mais segura
SENHA_ADMIN = "adm"          # senha do adm (alterar para uma mais segura

# Variável de controle de ambiente, poderá ser "local" ou "produção"
ambiente = "local"

if ambiente == "local":
	# ------ INFORMAÇÕES DO SEU BLOG LOCAL, DEIXE COMO ESTÁ
	HOST = "localhost"
	USER = "root"
	PASSWORD = "nico77y"
	DATABASE = "blog_nicolly"
elif ambiente == "produção":
	# ------ INFORMAÇÕES VINDAS DO DATABASE DO PYTHON ANYWHERE
	HOST =  "Nicolly77.mysql.pythonanywhere-services.com"
	USER = "nicolly77"
	PASSWORD = "160779senai"
	DATABASE = "Nicolly77$blog_nicolly"