"""
Camada de acesso ao banco de dados.

O psycopg2 é usado SOMENTE para abrir a conexão e enviar os comandos.
Todos os comandos SQL são escritos à mão nas telas (sem ORM).
"""

import configparser
import os
from contextlib import contextmanager

import psycopg2

PASTA_APP = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_CONFIG = os.path.join(PASTA_APP, "config.ini")

_conexao = None

# Viajante conectado ("" = sem restrição: ADMIN ou ninguém logado).
# Fica guardado aqui para ser reaplicado se a conexão for reaberta.
_viajante_sessao = ""


class ErroBanco(Exception):
    """Erro do banco já traduzido para uma mensagem amigável."""


def ler_config():
    config = configparser.ConfigParser()
    if not config.read(ARQUIVO_CONFIG, encoding="utf-8"):
        raise ErroBanco(
            "Arquivo config.ini não encontrado.\n"
            "Copie app/config.exemplo.ini para app/config.ini "
            "e preencha os dados do seu PostgreSQL."
        )
    secao = config["postgresql"]
    return {
        "host": secao.get("host", "localhost"),
        "port": secao.getint("port", 5432),
        "dbname": secao.get("dbname", "expedicoes"),
        "user": secao.get("user", "postgres"),
        "password": secao.get("password", ""),
    }


def conexao():
    """Devolve a conexão aberta (abre na primeira chamada)."""
    global _conexao
    if _conexao is None or _conexao.closed:
        try:
            _conexao = psycopg2.connect(**ler_config())
        except psycopg2.Error as erro:
            raise ErroBanco(f"Não foi possível conectar ao PostgreSQL:\n{erro}")
        _aplicar_sessao(_conexao)
    return _conexao


def _aplicar_sessao(con):
    with con.cursor() as cur:
        cur.execute("SELECT set_config('app.id_viajante', %s, false)",
                    (_viajante_sessao,))
    con.commit()


def definir_sessao(id_viajante):
    """
    Informa ao PostgreSQL qual viajante está usando o sistema.
    As funções e triggers do banco (sql/06_Usuarios.sql) leem esse valor
    para filtrar e proteger as viagens. None = sem restrição (ADMIN).
    """
    global _viajante_sessao
    _viajante_sessao = "" if id_viajante is None else str(id_viajante)
    try:
        _aplicar_sessao(conexao())
    except psycopg2.Error as erro:
        raise ErroBanco(traduzir_erro(erro))


def fechar():
    if _conexao is not None and not _conexao.closed:
        _conexao.close()


def consultar(sql, parametros=None):
    """Executa um SELECT e devolve (nomes_das_colunas, linhas)."""
    con = conexao()
    try:
        with con.cursor() as cur:
            cur.execute(sql, parametros)
            colunas = [c[0] for c in cur.description]
            linhas = cur.fetchall()
        con.commit()
        return colunas, linhas
    except psycopg2.Error as erro:
        con.rollback()
        raise ErroBanco(traduzir_erro(erro))


def executar(sql, parametros=None):
    """Executa INSERT/UPDATE/DELETE. Devolve a 1ª linha se houver RETURNING."""
    with transacao() as cur:
        cur.execute(sql, parametros)
        if cur.description is not None:
            return cur.fetchone()
        return None


@contextmanager
def transacao():
    """Agrupa vários comandos: ou todos são gravados, ou nenhum (COMMIT/ROLLBACK)."""
    con = conexao()
    cur = con.cursor()
    try:
        yield cur
        con.commit()
    except psycopg2.Error as erro:
        con.rollback()
        raise ErroBanco(traduzir_erro(erro))
    except Exception:
        con.rollback()
        raise
    finally:
        cur.close()


# ------------------------------------------------------------------
# Tradução das mensagens de erro do PostgreSQL
# ------------------------------------------------------------------

MENSAGENS_RESTRICOES = {
    "chk_periodo_viagem": "RN01: a data de término não pode ser anterior à data de início.",
    "chk_orcamento_viagem": "O orçamento não pode ser negativo.",
    "chk_valor_despesa": "O valor da despesa não pode ser negativo.",
    "chk_periodo_transporte": "A chegada do transporte deve ser depois da partida.",
    "chk_periodo_hospedagem": "A data de saída deve ser depois da data de entrada.",
    "chk_periodo_passeio": "A data final do passeio não pode ser anterior à inicial.",
    "chk_periodo_destino_via": "A data de saída do destino não pode ser anterior à de chegada.",
    "passeio_viaj_turno_check": "Turno inválido. Use Manhã, Tarde ou Noite.",
    "uq_passeio_data_turno": "RN03: já existe um passeio nesta viagem no mesmo dia e turno.",
    "uq_usuario_login": "Este login já está em uso. Escolha outro.",
    "uq_usuario_viajante": "Este viajante já tem um login.",
    "chk_login_formato": ("O login deve ter de 3 a 30 caracteres: letras minúsculas, "
                          "números, ponto ou sublinhado (sem espaços nem acentos)."),
    "chk_perfil_usuario": "Perfil inválido. Use ADMIN ou VIAJANTE.",
    "chk_viajante_do_usuario": "Usuários com perfil VIAJANTE precisam estar ligados a um viajante.",
}


def traduzir_erro(erro):
    codigo = erro.pgcode
    diag = erro.diag
    restricao = diag.constraint_name

    if restricao in MENSAGENS_RESTRICOES:
        return MENSAGENS_RESTRICOES[restricao]

    if codigo == "P0001":  # RAISE EXCEPTION das triggers
        return diag.message_primary

    if codigo == "23505":  # unique_violation
        return "Este registro já está cadastrado."

    if codigo == "23503":  # foreign_key_violation
        if "update or delete" in (diag.message_primary or ""):
            return ("Não é possível excluir/alterar: este registro está sendo "
                    "usado em outra parte do sistema.")
        return "O registro relacionado informado não existe."

    if codigo == "23502":  # not_null_violation
        if diag.column_name == "senha_hash":
            return "Informe a senha."
        return f"O campo '{diag.column_name}' é obrigatório."

    if codigo and codigo.startswith("22"):  # erros de dados (data, número...)
        return f"Valor inválido: {diag.message_primary}"

    return str(erro).strip()
