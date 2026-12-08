"""
Usuário que está usando o sistema agora.

O login é conferido no próprio PostgreSQL (crypt da extensão pgcrypto) e,
depois dele, o id do viajante é gravado na sessão do banco com set_config.
A partir daí as funções e triggers de sql/06_Usuarios.sql limitam o que
um VIAJANTE pode ver e alterar. O ADMIN não tem restrição.
"""

import db

ADMIN = "ADMIN"
VIAJANTE = "VIAJANTE"

SQL_LOGIN = """
    SELECT u.id_usuario, u.login, u.perfil, u.id_viajante, u.ativo,
           COALESCE(vj.nome, 'Administrador') AS nome
    FROM usuario u
    LEFT JOIN viajante vj ON vj.id_viajante = u.id_viajante
    WHERE u.login = lower(%(login)s)
      AND u.senha_hash = crypt(%(senha)s, u.senha_hash)
"""

SQL_REGISTRAR_ACESSO = """
    UPDATE usuario SET ultimo_acesso = now()
    WHERE id_usuario = %(id_usuario)s
"""

SQL_NOVO_VIAJANTE = """
    INSERT INTO viajante (nome, tipo_documento)
    VALUES (%(nome)s, %(tipo_documento)s)
    RETURNING id_viajante
"""

SQL_NOVO_USUARIO = """
    INSERT INTO usuario (login, senha_hash, perfil, id_viajante)
    VALUES (lower(%(login)s), crypt(%(senha)s, gen_salt('bf')),
            'VIAJANTE', %(id_viajante)s)
"""

SENHA_MINIMA = 6

usuario = None  # dicionário com os dados de quem entrou


def entrar(login, senha):
    """Confere login e senha. Devolve None se der certo, ou a mensagem de erro."""
    global usuario
    if not login.strip() or not senha:
        return "Informe o login e a senha."
    db.definir_sessao(None)
    colunas, linhas = db.consultar(SQL_LOGIN, {"login": login.strip(), "senha": senha})
    if not linhas:
        return "Login ou senha incorretos."
    dados = dict(zip(colunas, linhas[0]))
    if not dados["ativo"]:
        return "Esta conta está desativada. Procure o administrador."

    db.executar(SQL_REGISTRAR_ACESSO, dados)
    usuario = dados
    db.definir_sessao(None if eh_admin() else dados["id_viajante"])
    return None


def criar_conta(nome, tipo_documento, login, senha, confirmacao):
    """Cria o viajante e o login dele na mesma transação."""
    if not nome.strip():
        return "Informe o seu nome."
    if len(senha) < SENHA_MINIMA:
        return f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres."
    if senha != confirmacao:
        return "A confirmação não é igual à senha."
    db.definir_sessao(None)
    with db.transacao() as cur:
        cur.execute(SQL_NOVO_VIAJANTE, {"nome": nome.strip(),
                                        "tipo_documento": tipo_documento or None})
        id_viajante = cur.fetchone()[0]
        cur.execute(SQL_NOVO_USUARIO, {"login": login.strip(), "senha": senha,
                                       "id_viajante": id_viajante})
    return entrar(login, senha)


def sair():
    global usuario
    usuario = None
    db.definir_sessao(None)


def eh_admin():
    return usuario is not None and usuario["perfil"] == ADMIN


def nome():
    return usuario["nome"] if usuario else ""
