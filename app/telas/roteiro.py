"""
RF07 - Roteiro diário da viagem (consulta à view vw_roteiro_diario).
"""

import tkinter as tk
from datetime import timedelta
from tkinter import messagebox, ttk

import db
from componentes import cabecalho, card, carregar_opcoes, formatar, id_da_opcao, moeda
from estilo import COR, FONTE
from telas.cadastros import SQL_OPCOES_VIAGEM

DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

SQL_VIAGEM = """
    SELECT r.data_inicio, r.data_fim, r.dias, r.viajantes, r.destinos, r.passeios,
           o.orcamento, o.total_despesas, o.situacao
    FROM vw_resumo_viagem r
    JOIN vw_orcamento_viagem o ON o.id_viagem = r.id_viagem
    WHERE r.id_viagem = %(id_viagem)s
      AND pode_acessar_viagem(r.id_viagem)
"""

SQL_VIAJANTES = """
    SELECT vj.nome
    FROM reserva r
    JOIN viajante vj ON vj.id_viajante = r.id_viajante
    WHERE r.id_viagem = %(id_viagem)s
    ORDER BY vj.nome
"""

SQL_ROTEIRO = """
    SELECT dia, turno, horario, tipo, descricao
    FROM vw_roteiro_diario
    WHERE id_viagem = %(id_viagem)s
    ORDER BY dia,
             CASE turno WHEN 'Manhã' THEN 1 WHEN 'Tarde' THEN 2 ELSE 3 END,
             horario NULLS LAST,
             tipo
"""


CORES_TIPO = {
    "Passeio": "#15803D",
    "Transporte": "#1D4ED8",
    "Check-in": "#7C3AED",
    "Check-out": "#7C3AED",
}


class TelaRoteiro(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=(28, 22))
        cabecalho(self, "Roteiro diário",
                  "Linha do tempo de cada viagem: passeios, transportes e hospedagens.")

        # ---- seleção da viagem + resumo ----
        cartao, conteudo = card(self, padding=(16, 12))
        cartao.pack(fill="x")
        ttk.Label(conteudo, text="VIAGEM", style="Secao.TLabel").grid(
            row=0, column=0, sticky="w")
        self.viagem = ttk.Combobox(conteudo, state="readonly", width=46)
        self.viagem.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.viagem.bind("<<ComboboxSelected>>", lambda _e: self.mostrar())

        self.resumo = ttk.Label(conteudo, text="Selecione uma viagem para ver o roteiro.",
                                style="Card.TLabel", justify="left")
        self.resumo.grid(row=0, column=1, rowspan=2, sticky="w", padx=(28, 0))
        self.situacao = ttk.Label(conteudo, text="", style="Modo.TLabel")
        self.situacao.grid(row=0, column=2, rowspan=2, sticky="e")
        conteudo.columnconfigure(1, weight=1)

        # ---- linha do tempo ----
        cartao, conteudo = card(self, "Dia a dia")
        cartao.pack(fill="both", expand=True, pady=(14, 0))
        quadro = ttk.Frame(conteudo, style="Interno.TFrame")
        quadro.pack(fill="both", expand=True)

        colunas = ("turno", "horario", "tipo", "descricao")
        self.arvore = ttk.Treeview(quadro, columns=colunas, show="tree headings")
        rolagem = ttk.Scrollbar(quadro, orient="vertical", command=self.arvore.yview)
        self.arvore.configure(yscrollcommand=rolagem.set)
        self.arvore.grid(row=0, column=0, sticky="nsew")
        rolagem.grid(row=0, column=1, sticky="ns")
        quadro.rowconfigure(0, weight=1)
        quadro.columnconfigure(0, weight=1)

        self.arvore.heading("#0", text="DIA", anchor="w")
        self.arvore.column("#0", width=260, stretch=False)
        for col, titulo, largura in (("turno", "TURNO", 90), ("horario", "HORÁRIO", 90),
                                     ("tipo", "TIPO", 110), ("descricao", "DESCRIÇÃO", 420)):
            self.arvore.heading(col, text=titulo, anchor="w")
            self.arvore.column(col, width=largura, anchor="w",
                               stretch=(col == "descricao"))

        self.arvore.tag_configure("dia", font=FONTE["negrito"],
                                  background=COR["cabecalho_tabela"])
        self.arvore.tag_configure("vazio", foreground=COR["suave"])
        for tipo, cor in CORES_TIPO.items():
            self.arvore.tag_configure(tipo, foreground=cor)

    def atualizar(self):
        try:
            opcoes = carregar_opcoes(SQL_OPCOES_VIAGEM)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        atual = self.viagem.get()
        self.viagem.configure(values=opcoes)
        if not opcoes:
            return
        self.viagem.set(atual if atual in opcoes else opcoes[0])
        self.mostrar()

    def mostrar(self):
        if not self.viagem.get():
            return
        parametros = {"id_viagem": id_da_opcao(self.viagem.get())}
        try:
            _, dados = db.consultar(SQL_VIAGEM, parametros)
            _, viajantes = db.consultar(SQL_VIAJANTES, parametros)
            _, eventos = db.consultar(SQL_ROTEIRO, parametros)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.arvore.delete(*self.arvore.get_children())
        if not dados:  # a viagem pode ter sido excluída em outra tela
            self.viagem.set("")
            self.resumo.configure(text="Selecione uma viagem para ver o roteiro.")
            self.situacao.configure(text="")
            return

        (inicio, fim, dias, n_viajantes, n_destinos, n_passeios,
         orcamento, total, situacao) = dados[0]
        nomes = ", ".join(v[0] for v in viajantes) or "nenhum viajante"
        self.resumo.configure(text=(
            f"{formatar(inicio)} a {formatar(fim)}  ·  {dias} dias  ·  "
            f"{n_destinos} destino(s)  ·  {n_passeios} passeio(s)\n"
            f"Viajantes ({n_viajantes}): {nomes}\n"
            f"Gasto {moeda(total)} de {moeda(orcamento)}"
        ))
        self.situacao.configure(
            text=situacao.upper(),
            foreground=COR["perigo"] if situacao == "Orçamento excedido" else COR["primaria"])

        # Agrupa os eventos por dia
        por_dia = {}
        for dia, turno, horario, tipo, descricao in eventos:
            por_dia.setdefault(dia, []).append((turno, horario, tipo, descricao))

        dia = inicio
        numero = 1
        while dia <= fim:
            texto = f"Dia {numero}  ·  {formatar(dia)}  ({DIAS_SEMANA[dia.weekday()]})"
            no = self.arvore.insert("", tk.END, text=texto, open=True, tags=("dia",))
            itens = por_dia.get(dia, [])
            if not itens:
                self.arvore.insert(no, tk.END, values=("", "", "", "Dia livre"),
                                   tags=("vazio",))
            for turno, horario, tipo, descricao in itens:
                hora = horario.strftime("%H:%M") if horario else ""
                self.arvore.insert(no, tk.END, values=(turno, hora, tipo, descricao),
                                   tags=(tipo,))
            dia += timedelta(days=1)
            numero += 1
