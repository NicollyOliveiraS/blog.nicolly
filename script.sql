CREATE DATABASE blog_nicolly;

USE blog_nicolly;

CREATE TABLE usuario(
    idusuario INT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(50) NOT NULL,
    user VARCHAR(20) NOT NULL UNIQUE,
    senha VARCHAR(255) NOT NULL,
    foto VARCHAR(100),
    datacadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ativo BOOLEAN NOT NULL DEFAULT 1,
);
CREATE TABLE post(
    idpost INT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(50) NOT NULL,
    conteudo TEXT NOT NULL,
    datapost TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    idusuario INT,
    FOREIGN KEY (idusuario) REFERENCES usuario(idusuario) ON DELETE CASCADE
);
...
CREATE TABLE post(
    idpost INT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(50) NOT NULL,
    conteudo TEXT NOT NULL,
    datapost TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    idusuario INT,
    FOREIGN KEY (idusuario) REFERENCES usuario(idusuario) ON DELETE CASCADE
);
CREATE TABLE curtida (
    idcurtida INT PRIMARY KEY AUTO_INCREMENT,
    idusuario INT NOT NULL,
    idpost INT NOT NULL,
    datalike TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(idusuario, idpost),
    FOREIGN KEY (idusuario) REFERENCES usuario(idusuario) ON DELETE CASCADE,
    FOREIGN KEY (idpost) REFERENCES post(idpost) ON DELETE CASCADE
);
CREATE TABLE comentario (
    idcomentario INT PRIMARY KEY AUTO_INCREMENT,
    idusuario INT NOT NULL,
    idpost INT NOT NULL,
    comentario TEXT NOT NULL,
    datacomentario TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    idcomentario_pai INT, 
    FOREIGN KEY (idusuario) REFERENCES usuario(idusuario) ON DELETE CASCADE,
    FOREIGN KEY (idpost) REFERENCES post(idpost) ON DELETE CASCADE,
    FOREIGN KEY (idcomentario_pai) REFERENCES comentario(idcomentario) ON DELETE CASCADE
);



--INSERT INTO usuario (nome,user,senha) VALUES ("teste","teste", "teste");
--TRUNCATE post; zerar os posts
DELETE FROM usuario WHERE idusuario = 0;
SELECT * FROM usuario;
drop table post;

create view vw_post AS
SELECT COUNT(*) AS total_posts
FROM post p 
JOIN usuario u ON p.idusuario = u.idusuario
WHERE u.ativo = 1;


CREATE VIEW vw_usuarios AS
SELECT COUNT(*) AS total_usuarios
FROM usuario
WHERE ativo = 1;
