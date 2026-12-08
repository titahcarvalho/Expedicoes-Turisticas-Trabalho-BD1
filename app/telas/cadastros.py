"""
Telas de cadastro simples. Cada função monta uma TelaCadastro
informando os comandos SQL escritos à mão para aquela tabela.

Controle de acesso: as consultas usam a função do banco
pode_acessar_viagem(id_viagem), que devolve TRUE para o ADMIN e, para um
VIAJANTE, só nas viagens em que ele tem reserva (sql/06_Usuarios.sql).
Assim o mesmo SQL serve aos dois perfis.
"""

import sessao
from componentes import Campo, TelaCadastro

# Listas de opções reutilizadas (SELECT id, descrição)
SQL_OPCOES_VIAGEM = """
    SELECT id_viagem, nome || ' (' || to_char(data_inicio, 'DD/MM/YYYY') || ')'
    FROM viagem
    WHERE pode_acessar_viagem(id_viagem)
    ORDER BY data_inicio
"""
SQL_OPCOES_VIAJANTE = "SELECT id_viajante, nome FROM viajante ORDER BY nome"
SQL_OPCOES_DESTINO = """
    SELECT id_destino, cidade || COALESCE(' / ' || estado, '') || ' - ' || pais
    FROM destinos
    ORDER BY cidade
"""
SQL_OPCOES_PASSEIO = """
    SELECT p.id_passeio, p.nome || ' (' || d.cidade || ')'
    FROM passeios p
    JOIN destinos d ON d.id_destino = p.id_destino
    ORDER BY p.nome
"""


# ------------------------------------------------------------------
# RF01 - Viagens
# ------------------------------------------------------------------

def tela_viagens(master):
    campos = [
        Campo("id_viagem", "Código", "inteiro", somente_leitura=True, largura=10),
        Campo("nome", "Nome da viagem", obrigatorio=True, largura=35),
        Campo("data_inicio", "Início", "data", obrigatorio=True, largura=12),
        Campo("data_fim", "Término", "data", obrigatorio=True, largura=12),
        Campo("orcamento", "Orçamento (R$)", "numero", largura=12),
    ]
    admin = sessao.eh_admin()
    return TelaCadastro(
        master, "Viagens" if admin else "Minhas viagens", campos,
        descricao=("Planeje as viagens com período e orçamento." if admin else
                   "Suas viagens. Ao criar uma viagem você entra nela automaticamente."),
        chave=["id_viagem"],
        sql_listar="""
            SELECT v.id_viagem, v.nome, v.data_inicio, v.data_fim,
                   v.orcamento, o.total_despesas, o.situacao
            FROM viagem v
            JOIN vw_orcamento_viagem o ON o.id_viagem = v.id_viagem
            WHERE v.nome ILIKE %(busca)s
              AND pode_acessar_viagem(v.id_viagem)
            ORDER BY v.data_inicio
        """,
        sql_buscar="""
            SELECT id_viagem, nome, data_inicio, data_fim, orcamento
            FROM viagem
            WHERE id_viagem = %(id_viagem)s
        """,
        sql_inserir="""
            INSERT INTO viagem (nome, data_inicio, data_fim, orcamento)
            VALUES (%(nome)s, %(data_inicio)s, %(data_fim)s, %(orcamento)s)
        """,
        sql_atualizar="""
            UPDATE viagem
               SET nome = %(nome)s,
                   data_inicio = %(data_inicio)s,
                   data_fim = %(data_fim)s,
                   orcamento = %(orcamento)s
             WHERE id_viagem = %(antigo_id_viagem)s
        """,
        sql_excluir="DELETE FROM viagem WHERE id_viagem = %(id_viagem)s",
        aviso_exclusao=("Excluir esta viagem também apaga as reservas, os destinos, "
                        "os passeios agendados e as despesas dela. Continuar?"),
    )


# ------------------------------------------------------------------
# Viajantes
# ------------------------------------------------------------------

def tela_viajantes(master):
    campos = [
        Campo("id_viajante", "Código", "inteiro", somente_leitura=True, largura=10),
        Campo("nome", "Nome", obrigatorio=True, largura=35),
        Campo("tipo_documento", "Tipo de documento", "lista",
              opcoes=["Passaporte", "RG", "CNH", "Outro"], largura=15),
    ]
    return TelaCadastro(
        master, "Viajantes", campos,
        descricao="Pessoas que participam das viagens.",
        chave=["id_viajante"],
        sql_listar="""
            SELECT vj.id_viajante, vj.nome, vj.tipo_documento,
                   COUNT(r.id_viagem) AS viagens
            FROM viajante vj
            LEFT JOIN reserva r ON r.id_viajante = vj.id_viajante
            WHERE vj.nome ILIKE %(busca)s
            GROUP BY vj.id_viajante, vj.nome, vj.tipo_documento
            ORDER BY vj.nome
        """,
        sql_buscar="""
            SELECT id_viajante, nome, tipo_documento
            FROM viajante
            WHERE id_viajante = %(id_viajante)s
        """,
        sql_inserir="""
            INSERT INTO viajante (nome, tipo_documento)
            VALUES (%(nome)s, %(tipo_documento)s)
        """,
        sql_atualizar="""
            UPDATE viajante
               SET nome = %(nome)s,
                   tipo_documento = %(tipo_documento)s
             WHERE id_viajante = %(antigo_id_viajante)s
        """,
        sql_excluir="DELETE FROM viajante WHERE id_viajante = %(id_viajante)s",
        aviso_exclusao="Excluir o viajante também remove as reservas dele. Continuar?",
    )


# ------------------------------------------------------------------
# Reservas (viajante x viagem)
# ------------------------------------------------------------------

def tela_reservas(master):
    campos = [
        Campo("id_viajante", "Viajante", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_VIAJANTE, largura=30),
        Campo("id_viagem", "Viagem", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_VIAGEM, largura=40),
    ]
    admin = sessao.eh_admin()
    return TelaCadastro(
        master, "Reservas" if admin else "Participantes", campos,
        descricao=("Quem vai em cada viagem." if admin else
                   "Quem vai com você em cada viagem. Inclua seus companheiros de viagem."),
        chave=["id_viajante", "id_viagem"],
        sql_listar="""
            SELECT r.id_viajante, r.id_viagem,
                   vj.nome AS viajante, v.nome AS viagem,
                   v.data_inicio, v.data_fim
            FROM reserva r
            JOIN viajante vj ON vj.id_viajante = r.id_viajante
            JOIN viagem v    ON v.id_viagem = r.id_viagem
            WHERE (vj.nome ILIKE %(busca)s OR v.nome ILIKE %(busca)s)
              AND pode_acessar_viagem(r.id_viagem)
            ORDER BY v.data_inicio, vj.nome
        """,
        sql_buscar="""
            SELECT id_viajante, id_viagem
            FROM reserva
            WHERE id_viajante = %(id_viajante)s AND id_viagem = %(id_viagem)s
        """,
        sql_inserir="""
            INSERT INTO reserva (id_viajante, id_viagem)
            VALUES (%(id_viajante)s, %(id_viagem)s)
        """,
        sql_atualizar="""
            UPDATE reserva
               SET id_viajante = %(id_viajante)s,
                   id_viagem = %(id_viagem)s
             WHERE id_viajante = %(antigo_id_viajante)s
               AND id_viagem = %(antigo_id_viagem)s
        """,
        sql_excluir="""
            DELETE FROM reserva
            WHERE id_viajante = %(id_viajante)s AND id_viagem = %(id_viagem)s
        """,
    )


# ------------------------------------------------------------------
# RF02 - Destinos
# ------------------------------------------------------------------

def tela_destinos(master):
    campos = [
        Campo("id_destino", "Código", "inteiro", somente_leitura=True, largura=10),
        Campo("cidade", "Cidade", obrigatorio=True),
        Campo("estado", "Estado"),
        Campo("pais", "País", obrigatorio=True),
    ]
    admin = sessao.eh_admin()
    return TelaCadastro(
        master, "Destinos", campos,
        descricao=("Cidades que podem fazer parte das viagens." if admin else
                   "Catálogo de cidades. Você pode incluir novas; alterar e excluir "
                   "é com o administrador."),
        permite_excluir=admin,
        chave=["id_destino"],
        sql_listar="""
            SELECT d.id_destino, d.cidade, d.estado, d.pais,
                   COUNT(p.id_passeio) AS passeios
            FROM destinos d
            LEFT JOIN passeios p ON p.id_destino = d.id_destino
            WHERE d.cidade ILIKE %(busca)s OR d.estado ILIKE %(busca)s
               OR d.pais ILIKE %(busca)s
            GROUP BY d.id_destino, d.cidade, d.estado, d.pais
            ORDER BY d.cidade
        """,
        sql_buscar="""
            SELECT id_destino, cidade, estado, pais
            FROM destinos
            WHERE id_destino = %(id_destino)s
        """,
        sql_inserir="""
            INSERT INTO destinos (cidade, estado, pais)
            VALUES (%(cidade)s, %(estado)s, %(pais)s)
        """,
        sql_atualizar="""
            UPDATE destinos
               SET cidade = %(cidade)s, estado = %(estado)s, pais = %(pais)s
             WHERE id_destino = %(antigo_id_destino)s
        """,
        sql_excluir="DELETE FROM destinos WHERE id_destino = %(id_destino)s",
    )


# ------------------------------------------------------------------
# RF03 - Passeios
# ------------------------------------------------------------------

def tela_passeios(master):
    campos = [
        Campo("id_passeio", "Código", "inteiro", somente_leitura=True, largura=10),
        Campo("nome", "Nome do passeio", obrigatorio=True, largura=35),
        Campo("descricao", "Descrição", largura=35),
        Campo("id_destino", "Destino", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_DESTINO, largura=35),
    ]
    admin = sessao.eh_admin()
    return TelaCadastro(
        master, "Passeios", campos,
        descricao=("Atividades turísticas disponíveis em cada destino." if admin else
                   "Catálogo de passeios. Você pode incluir novos; alterar e excluir "
                   "é com o administrador."),
        permite_excluir=admin,
        chave=["id_passeio"],
        sql_listar="""
            SELECT p.id_passeio, p.nome, p.descricao, d.cidade, d.estado
            FROM passeios p
            JOIN destinos d ON d.id_destino = p.id_destino
            WHERE p.nome ILIKE %(busca)s OR d.cidade ILIKE %(busca)s
            ORDER BY d.cidade, p.nome
        """,
        sql_buscar="""
            SELECT id_passeio, nome, descricao, id_destino
            FROM passeios
            WHERE id_passeio = %(id_passeio)s
        """,
        sql_inserir="""
            INSERT INTO passeios (nome, descricao, id_destino)
            VALUES (%(nome)s, %(descricao)s, %(id_destino)s)
        """,
        sql_atualizar="""
            UPDATE passeios
               SET nome = %(nome)s, descricao = %(descricao)s,
                   id_destino = %(id_destino)s
             WHERE id_passeio = %(antigo_id_passeio)s
        """,
        sql_excluir="DELETE FROM passeios WHERE id_passeio = %(id_passeio)s",
    )


# ------------------------------------------------------------------
# RF02 - Destinos de cada viagem
# ------------------------------------------------------------------

def tela_destinos_viagem(master):
    campos = [
        Campo("id_viagem", "Viagem", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_VIAGEM, largura=40),
        Campo("id_destino", "Destino", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_DESTINO, largura=35),
        Campo("data_inicio", "Chegada", "data", largura=12),
        Campo("data_fim", "Saída", "data", largura=12),
    ]
    return TelaCadastro(
        master, "Destinos da viagem", campos,
        descricao="Quais destinos cada viagem visita e em quais datas.",
        chave=["id_viagem", "id_destino"],
        sql_listar="""
            SELECT dv.id_viagem, dv.id_destino, v.nome AS viagem,
                   d.cidade, d.estado, dv.data_inicio, dv.data_fim
            FROM destino_via dv
            JOIN viagem v   ON v.id_viagem = dv.id_viagem
            JOIN destinos d ON d.id_destino = dv.id_destino
            WHERE (v.nome ILIKE %(busca)s OR d.cidade ILIKE %(busca)s)
              AND pode_acessar_viagem(dv.id_viagem)
            ORDER BY v.data_inicio, dv.data_inicio
        """,
        sql_buscar="""
            SELECT id_viagem, id_destino, data_inicio, data_fim
            FROM destino_via
            WHERE id_viagem = %(id_viagem)s AND id_destino = %(id_destino)s
        """,
        sql_inserir="""
            INSERT INTO destino_via (id_viagem, id_destino, data_inicio, data_fim)
            VALUES (%(id_viagem)s, %(id_destino)s, %(data_inicio)s, %(data_fim)s)
        """,
        sql_atualizar="""
            UPDATE destino_via
               SET id_viagem = %(id_viagem)s, id_destino = %(id_destino)s,
                   data_inicio = %(data_inicio)s, data_fim = %(data_fim)s
             WHERE id_viagem = %(antigo_id_viagem)s
               AND id_destino = %(antigo_id_destino)s
        """,
        sql_excluir="""
            DELETE FROM destino_via
            WHERE id_viagem = %(id_viagem)s AND id_destino = %(id_destino)s
        """,
    )


# ------------------------------------------------------------------
# RF03 - Agenda de passeios da viagem
# ------------------------------------------------------------------

def tela_agenda_passeios(master):
    campos = [
        Campo("id_viagem", "Viagem", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_VIAGEM, largura=40),
        Campo("id_passeio", "Passeio", "fk", obrigatorio=True,
              sql_opcoes=SQL_OPCOES_PASSEIO, largura=40),
        Campo("data_inicio", "Data", "data", obrigatorio=True, largura=12),
        Campo("data_fim", "Data final", "data", largura=12),
        Campo("turno", "Turno", "lista", obrigatorio=True,
              opcoes=["Manhã", "Tarde", "Noite"], largura=10),
    ]
    return TelaCadastro(
        master, "Agenda de passeios", campos,
        descricao="Passeios marcados por dia e turno (um por turno).",
        chave=["id_viagem", "id_passeio"],
        sql_listar="""
            SELECT pv.id_viagem, pv.id_passeio, v.nome AS viagem,
                   p.nome AS passeio, d.cidade, pv.data_inicio AS data,
                   pv.turno
            FROM passeio_viaj pv
            JOIN viagem v   ON v.id_viagem = pv.id_viagem
            JOIN passeios p ON p.id_passeio = pv.id_passeio
            JOIN destinos d ON d.id_destino = p.id_destino
            WHERE (v.nome ILIKE %(busca)s OR p.nome ILIKE %(busca)s)
              AND pode_acessar_viagem(pv.id_viagem)
            ORDER BY pv.data_inicio,
                     CASE pv.turno WHEN 'Manhã' THEN 1 WHEN 'Tarde' THEN 2 ELSE 3 END
        """,
        sql_buscar="""
            SELECT id_viagem, id_passeio, data_inicio, data_fim, turno
            FROM passeio_viaj
            WHERE id_viagem = %(id_viagem)s AND id_passeio = %(id_passeio)s
        """,
        sql_inserir="""
            INSERT INTO passeio_viaj (id_viagem, id_passeio, data_inicio, data_fim, turno)
            VALUES (%(id_viagem)s, %(id_passeio)s, %(data_inicio)s,
                    %(data_fim)s, %(turno)s)
        """,
        sql_atualizar="""
            UPDATE passeio_viaj
               SET id_viagem = %(id_viagem)s, id_passeio = %(id_passeio)s,
                   data_inicio = %(data_inicio)s, data_fim = %(data_fim)s,
                   turno = %(turno)s
             WHERE id_viagem = %(antigo_id_viagem)s
               AND id_passeio = %(antigo_id_passeio)s
        """,
        sql_excluir="""
            DELETE FROM passeio_viaj
            WHERE id_viagem = %(id_viagem)s AND id_passeio = %(id_passeio)s
        """,
    )
