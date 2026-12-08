"""
RF06 e consultas gerenciais. A tela mostra o SQL de cada relatório
junto com o resultado, o que ajuda na apresentação do trabalho.
"""

import tkinter as tk
from tkinter import messagebox, ttk

import db
from componentes import Tabela, cabecalho, card
from estilo import COR, FONTE, caixa_codigo

RELATORIOS = {
    "Controle de orçamento por viagem (RN04)": (
        "Compara o orçamento planejado com o total de despesas (view vw_orcamento_viagem).",
        """SELECT viagem, orcamento, total_despesas, saldo,
       percentual_usado, situacao
FROM vw_orcamento_viagem
ORDER BY percentual_usado DESC NULLS LAST;"""),

    "Viagens com orçamento excedido": (
        "Apenas as viagens cujo gasto ultrapassou o orçamento.",
        """SELECT viagem, orcamento, total_despesas, saldo
FROM vw_orcamento_viagem
WHERE situacao = 'Orçamento excedido';"""),

    "Resumo das viagens": (
        "Duração e quantidade de viajantes, destinos e passeios (view vw_resumo_viagem).",
        """SELECT viagem, data_inicio, data_fim, dias,
       viajantes, destinos, passeios
FROM vw_resumo_viagem
ORDER BY data_inicio;"""),

    "Gastos por categoria": (
        "Total e quantidade de despesas por tipo (especialização de DESPESAS).",
        """SELECT categoria, COUNT(*) AS quantidade, SUM(valor) AS total
FROM vw_despesas_detalhadas
GROUP BY categoria
ORDER BY total DESC;"""),

    "Gastos por categoria em cada viagem": (
        "Agrupamento por viagem e categoria.",
        """SELECT viagem, categoria, SUM(valor) AS total
FROM vw_despesas_detalhadas
GROUP BY viagem, categoria
ORDER BY viagem, total DESC;"""),

    "Custo por viajante": (
        "Total de despesas dividido pelo número de viajantes de cada viagem.",
        """SELECT o.viagem, o.total_despesas, r.viajantes,
       ROUND(o.total_despesas / NULLIF(r.viajantes, 0), 2) AS custo_por_viajante
FROM vw_orcamento_viagem o
JOIN vw_resumo_viagem r ON r.id_viagem = o.id_viagem
ORDER BY custo_por_viajante DESC NULLS LAST;"""),

    "Viajantes com mais de uma viagem": (
        "Uso de GROUP BY com HAVING.",
        """SELECT vj.nome, COUNT(*) AS viagens
FROM viajante vj
JOIN reserva r ON r.id_viajante = vj.id_viajante
GROUP BY vj.id_viajante, vj.nome
HAVING COUNT(*) > 1
ORDER BY viagens DESC;"""),

    "Viagens sem destino cadastrado (RN02)": (
        "Junção externa (LEFT JOIN) para achar viagens ainda sem destino.",
        """SELECT v.id_viagem, v.nome
FROM viagem v
LEFT JOIN destino_via dv ON dv.id_viagem = v.id_viagem
WHERE dv.id_destino IS NULL;"""),

    "Passeios nunca agendados": (
        "Uso de NOT EXISTS.",
        """SELECT p.nome AS passeio, d.cidade
FROM passeios p
JOIN destinos d ON d.id_destino = p.id_destino
WHERE NOT EXISTS (
    SELECT 1 FROM passeio_viaj pv
    WHERE pv.id_passeio = p.id_passeio
);"""),

    "Destinos mais visitados": (
        "Quantidade de viagens que passam por cada destino.",
        """SELECT d.cidade, d.estado, COUNT(dv.id_viagem) AS viagens
FROM destinos d
LEFT JOIN destino_via dv ON dv.id_destino = d.id_destino
GROUP BY d.id_destino, d.cidade, d.estado
ORDER BY viagens DESC, d.cidade;"""),

    "Viagens com gasto acima da média": (
        "Subconsulta com AVG.",
        """SELECT viagem, total_despesas
FROM vw_orcamento_viagem
WHERE total_despesas > (SELECT AVG(total_despesas)
                        FROM vw_orcamento_viagem)
ORDER BY total_despesas DESC;"""),

    "Transportes cadastrados": (
        "Junção da superclasse DESPESAS com a subclasse TRANSPORTE.",
        """SELECT v.nome AS viagem, t.tipo, t.nome_empresa,
       t.loc_origem, t.loc_destino,
       t.data_hora_partida, t.data_hora_chegada, d.valor
FROM transporte t
JOIN despesas d ON d.id_despesas = t.id_despesas
JOIN viagem v   ON v.id_viagem = d.id_viagem
ORDER BY t.data_hora_partida;"""),

    "Hospedagens cadastradas": (
        "Junção de DESPESAS, HOSPEDAGEM, VIAGEM e DESTINOS.",
        """SELECT v.nome AS viagem, h.nome_local, h.tipo, de.cidade,
       h.data_entrada, h.data_saida,
       (h.data_saida - h.data_entrada) AS diarias, d.valor
FROM hospedagem h
JOIN despesas d  ON d.id_despesas = h.id_despesas
JOIN viagem v    ON v.id_viagem = d.id_viagem
JOIN destinos de ON de.id_destino = h.id_destino
ORDER BY h.data_entrada;"""),

    "Usuários e último acesso": (
        "Logins do sistema, perfil e quantas viagens cada um enxerga (view vw_usuarios).",
        """SELECT login, perfil, viajante, ativo, ultimo_acesso, viagens
FROM vw_usuarios
ORDER BY ultimo_acesso DESC NULLS LAST, login;"""),

    "Viajantes sem login": (
        "Pessoas cadastradas que ainda não têm acesso ao sistema (LEFT JOIN com IS NULL).",
        """SELECT vj.id_viajante, vj.nome
FROM viajante vj
LEFT JOIN usuario u ON u.id_viajante = vj.id_viajante
WHERE u.id_usuario IS NULL
ORDER BY vj.nome;"""),
}


class TelaRelatorios(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=(28, 22))
        cabecalho(self, "Orçamento e relatórios",
                  "Consultas prontas: o SQL executado aparece junto com o resultado.")

        corpo = ttk.Frame(self)
        corpo.pack(fill="both", expand=True)
        corpo.columnconfigure(1, weight=1)
        corpo.rowconfigure(0, weight=1)

        # ---- lista de relatórios ----
        cartao, conteudo = card(corpo, "Relatórios", padding=(0, 16))
        cartao.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        conteudo.winfo_children()[0].pack_configure(padx=16)  # título do cartão
        self.lista = tk.Listbox(
            conteudo, width=36, activestyle="none", exportselection=False,
            font=FONTE["normal"], relief="flat", borderwidth=0, highlightthickness=0,
            background=COR["card"], foreground=COR["texto"],
            selectbackground=COR["primaria_clara"], selectforeground=COR["primaria"])
        for titulo in RELATORIOS:
            self.lista.insert(tk.END, "  " + titulo)
        self.lista.pack(fill="both", expand=True)
        self.lista.bind("<<ListboxSelect>>", lambda _e: self.executar())

        # ---- SQL + resultado ----
        cartao, conteudo = card(corpo)
        cartao.grid(row=0, column=1, sticky="nsew")
        self.titulo = ttk.Label(conteudo, text="", style="CardNegrito.TLabel")
        self.titulo.pack(anchor="w")
        self.descricao = ttk.Label(conteudo, text="", style="CardSuave.TLabel")
        self.descricao.pack(anchor="w", pady=(2, 10))

        ttk.Label(conteudo, text="SQL EXECUTADO", style="Secao.TLabel").pack(anchor="w")
        self.sql = caixa_codigo(conteudo, altura=9)
        self.sql.pack(fill="x", pady=(4, 12))
        self.sql.configure(state="disabled")

        barra = ttk.Frame(conteudo, style="Interno.TFrame")
        barra.pack(fill="x", pady=(0, 6))
        ttk.Label(barra, text="RESULTADO", style="Secao.TLabel").pack(side="left")
        self.contador = ttk.Label(barra, text="", style="CardSuave.TLabel")
        self.contador.pack(side="left", padx=10)

        self.tabela = Tabela(conteudo, altura=8)
        self.tabela.pack(fill="both", expand=True)

        self.lista.selection_set(0)

    def atualizar(self):
        self.executar()

    def executar(self):
        selecao = self.lista.curselection()
        if not selecao:
            return
        titulo = list(RELATORIOS)[selecao[0]]
        descricao, sql = RELATORIOS[titulo]
        self.titulo.configure(text=titulo)
        self.descricao.configure(text=descricao)
        self.sql.configure(state="normal")
        self.sql.delete("1.0", tk.END)
        self.sql.insert("1.0", sql)
        self.sql.configure(state="disabled")
        try:
            colunas, linhas = db.consultar(sql)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.tabela.mostrar(colunas, linhas)
        total = len(linhas)
        self.contador.configure(text=f"{total} linha{'s' if total != 1 else ''}")
