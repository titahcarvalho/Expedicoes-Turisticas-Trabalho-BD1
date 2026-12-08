"""
RF05/RF06 - Despesas, transportes e hospedagens.

DESPESAS é a superclasse; TRANSPORTE e HOSPEDAGEM são especializações.
Gravar uma despesa de transporte = INSERT em despesas + INSERT em transporte,
dentro da mesma transação (ou grava tudo, ou nada).
"""

import tkinter as tk
from decimal import Decimal
from tkinter import messagebox, ttk

import db
from componentes import (Campo, Formulario, Tabela, avisar, cabecalho, card,
                         carregar_opcoes, id_da_opcao, moeda)
from estilo import COR, estilo_barra
from telas.cadastros import SQL_OPCOES_DESTINO, SQL_OPCOES_VIAGEM

TODAS = "(todas as viagens)"  # para o VIAJANTE: todas as viagens dele

SQL_LISTAR = """
    SELECT dd.id_despesas, dd.viagem, dd.despesa, dd.categoria, dd.valor
    FROM vw_despesas_detalhadas dd
    WHERE (%(id_viagem)s IS NULL OR dd.id_viagem = %(id_viagem)s)
      AND pode_acessar_viagem(dd.id_viagem)
    ORDER BY dd.viagem, dd.id_despesas
"""

SQL_ORCAMENTO = """
    SELECT orcamento, total_despesas, saldo, percentual_usado, situacao
    FROM vw_orcamento_viagem
    WHERE id_viagem = %(id_viagem)s
"""

SQL_BUSCAR_DESPESA = """
    SELECT id_despesas, nome, valor, id_viagem
    FROM despesas WHERE id_despesas = %(id_despesas)s
"""
SQL_BUSCAR_TRANSPORTE = """
    SELECT tipo, data_hora_partida, data_hora_chegada,
           loc_origem, loc_destino, nome_empresa
    FROM transporte WHERE id_despesas = %(id_despesas)s
"""
SQL_BUSCAR_HOSPEDAGEM = """
    SELECT nome_local, tipo, data_entrada, data_saida, id_destino
    FROM hospedagem WHERE id_despesas = %(id_despesas)s
"""

SQL_INSERIR_DESPESA = """
    INSERT INTO despesas (nome, valor, id_viagem)
    VALUES (%(nome)s, %(valor)s, %(id_viagem)s)
    RETURNING id_despesas
"""
SQL_ATUALIZAR_DESPESA = """
    UPDATE despesas
       SET nome = %(nome)s, valor = %(valor)s, id_viagem = %(id_viagem)s
     WHERE id_despesas = %(id_despesas)s
"""
SQL_INSERIR_TRANSPORTE = """
    INSERT INTO transporte (id_despesas, tipo, data_hora_partida, data_hora_chegada,
                            loc_origem, loc_destino, nome_empresa)
    VALUES (%(id_despesas)s, %(tipo)s, %(data_hora_partida)s, %(data_hora_chegada)s,
            %(loc_origem)s, %(loc_destino)s, %(nome_empresa)s)
"""
SQL_INSERIR_HOSPEDAGEM = """
    INSERT INTO hospedagem (id_despesas, nome_local, tipo, data_entrada,
                            data_saida, id_destino)
    VALUES (%(id_despesas)s, %(nome_local)s, %(tipo)s, %(data_entrada)s,
            %(data_saida)s, %(id_destino)s)
"""
SQL_REMOVER_TRANSPORTE = "DELETE FROM transporte WHERE id_despesas = %(id_despesas)s"
SQL_REMOVER_HOSPEDAGEM = "DELETE FROM hospedagem WHERE id_despesas = %(id_despesas)s"
SQL_EXCLUIR_DESPESA = "DELETE FROM despesas WHERE id_despesas = %(id_despesas)s"


class TelaDespesas(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=(28, 22))
        self.id_atual = None

        cabecalho(self, "Despesas",
                  "Gastos gerais, transportes e hospedagens de cada viagem.")

        # ---- filtro por viagem + barra do orçamento ----
        cartao, conteudo = card(self, padding=(16, 12))
        cartao.pack(fill="x")
        ttk.Label(conteudo, text="VIAGEM", style="Secao.TLabel").grid(
            row=0, column=0, sticky="w")
        self.filtro_viagem = ttk.Combobox(conteudo, state="readonly", width=42)
        self.filtro_viagem.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.filtro_viagem.bind("<<ComboboxSelected>>", lambda _e: self._ao_filtrar())

        self.resumo = ttk.Label(conteudo, text="", style="CardNegrito.TLabel")
        self.resumo.grid(row=0, column=1, sticky="e", padx=(24, 0))
        self.barra = ttk.Progressbar(conteudo, maximum=100, value=0,
                                     style="Verde.Horizontal.TProgressbar")
        self.barra.grid(row=1, column=1, sticky="ew", padx=(24, 0), pady=(8, 0))
        conteudo.columnconfigure(1, weight=1)

        # ---- formulário (superclasse DESPESAS + especializações) ----
        cartao, conteudo = card(self)
        cartao.pack(fill="x", pady=14)
        topo = ttk.Frame(conteudo, style="Interno.TFrame")
        topo.pack(fill="x", pady=(0, 8))
        ttk.Label(topo, text="DADOS DA DESPESA", style="Secao.TLabel").pack(side="left")
        self.modo = ttk.Label(topo, text="NOVA", style="Modo.TLabel")
        self.modo.pack(side="right")

        self.form_despesa = Formulario(conteudo, [
            Campo("id_despesas", "Código", "inteiro", somente_leitura=True, largura=10),
            Campo("nome", "Descrição", obrigatorio=True, largura=30),
            Campo("valor", "Valor (R$)", "numero", obrigatorio=True, largura=12),
            Campo("id_viagem", "Viagem", "fk", obrigatorio=True,
                  sql_opcoes=SQL_OPCOES_VIAGEM, largura=40),
        ], colunas=4)
        self.form_despesa.pack(fill="x")

        categorias = ttk.Frame(conteudo, style="Interno.TFrame")
        categorias.pack(fill="x", pady=(6, 4))
        ttk.Label(categorias, text="Categoria:", style="Campo.TLabel").pack(side="left")
        self.categoria = tk.StringVar(value="Outra")
        for nome in ("Outra", "Transporte", "Hospedagem"):
            ttk.Radiobutton(categorias, text=nome, value=nome, variable=self.categoria,
                            style="Card.TRadiobutton",
                            command=self._mostrar_subformulario).pack(side="left", padx=10)

        # Especializações: só uma fica visível por vez
        self.caixa_transporte = ttk.Frame(conteudo, style="Interno.TFrame")
        ttk.Label(self.caixa_transporte, text="TRANSPORTE", style="Secao.TLabel").pack(
            anchor="w", pady=(6, 2))
        self.form_transporte = Formulario(self.caixa_transporte, [
            Campo("tipo", "Tipo", "lista",
                  opcoes=["Avião", "Ônibus", "Carro", "4x4", "Barco", "Trem", "Outro"],
                  largura=12),
            Campo("data_hora_partida", "Partida", "datahora", obrigatorio=True, largura=16),
            Campo("data_hora_chegada", "Chegada", "datahora", obrigatorio=True, largura=16),
            Campo("nome_empresa", "Empresa", largura=20),
            Campo("loc_origem", "Origem", largura=20),
            Campo("loc_destino", "Destino", largura=20),
        ])
        self.form_transporte.pack(fill="x")

        self.caixa_hospedagem = ttk.Frame(conteudo, style="Interno.TFrame")
        ttk.Label(self.caixa_hospedagem, text="HOSPEDAGEM", style="Secao.TLabel").pack(
            anchor="w", pady=(6, 2))
        self.form_hospedagem = Formulario(self.caixa_hospedagem, [
            Campo("nome_local", "Nome do local", largura=22),
            Campo("tipo", "Tipo", "lista",
                  opcoes=["Hotel", "Pousada", "Hostel", "Apartamento", "Camping", "Outro"],
                  largura=12),
            Campo("id_destino", "Destino", "fk", obrigatorio=True,
                  sql_opcoes=SQL_OPCOES_DESTINO, largura=30),
            Campo("data_entrada", "Entrada", "data", obrigatorio=True, largura=12),
            Campo("data_saida", "Saída", "data", obrigatorio=True, largura=12),
        ])
        self.form_hospedagem.pack(fill="x")

        self.botoes = ttk.Frame(conteudo, style="Interno.TFrame")
        self.botoes.pack(fill="x", pady=(10, 0))
        ttk.Button(self.botoes, text="Salvar", style="Primario.TButton",
                   command=self.salvar).pack(side="left")
        ttk.Button(self.botoes, text="Limpar / Nova", command=self.novo).pack(
            side="left", padx=8)
        ttk.Button(self.botoes, text="Excluir", style="Perigo.TButton",
                   command=self.excluir).pack(side="right")

        # ---- lista ----
        cartao, conteudo = card(self)
        cartao.pack(fill="both", expand=True)
        barra = ttk.Frame(conteudo, style="Interno.TFrame")
        barra.pack(fill="x", pady=(0, 10))
        ttk.Label(barra, text="DESPESAS LANÇADAS", style="Secao.TLabel").pack(side="left")
        self.contador = ttk.Label(barra, text="", style="CardSuave.TLabel")
        self.contador.pack(side="left", padx=10)

        self.tabela = Tabela(conteudo, altura=6)
        self.tabela.pack(fill="both", expand=True)
        self.tabela.arvore.bind("<<TreeviewSelect>>", self._ao_selecionar)

    # --------------------------------------------------------------
    def atualizar(self):
        try:
            self.form_despesa.recarregar_opcoes()
            self.form_hospedagem.recarregar_opcoes()
            atual = self.filtro_viagem.get()
            opcoes = [TODAS] + carregar_opcoes(SQL_OPCOES_VIAGEM)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.filtro_viagem.configure(values=opcoes)
        self.filtro_viagem.set(atual if atual in opcoes else TODAS)
        self.listar()

    def _viagem_filtrada(self):
        texto = self.filtro_viagem.get()
        return None if texto in ("", TODAS) else id_da_opcao(texto)

    def _ao_filtrar(self):
        self.novo()
        self.listar()

    def listar(self):
        id_viagem = self._viagem_filtrada()
        try:
            colunas, linhas = db.consultar(SQL_LISTAR, {"id_viagem": id_viagem})
            orc = None
            if id_viagem is not None:
                _, orc = db.consultar(SQL_ORCAMENTO, {"id_viagem": id_viagem})
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.tabela.mostrar(colunas, linhas)
        total_linhas = len(linhas)
        self.contador.configure(
            text=f"{total_linhas} despesa{'s' if total_linhas != 1 else ''}")

        if not orc:  # todas as viagens (ou viagem excluída em outra tela)
            total = sum((linha[4] for linha in linhas), Decimal(0))
            self.resumo.configure(text=f"Total das viagens listadas: {moeda(total)}",
                                  foreground=COR["texto"])
            self.barra.grid_remove()
            return

        orcamento, total, saldo, percentual, situacao = orc[0]
        if orcamento is None or percentual is None:
            self.resumo.configure(text=f"Gasto: {moeda(total)}  ·  sem orçamento definido",
                                  foreground=COR["texto"])
            self.barra.grid_remove()
            return

        self.resumo.configure(
            text=(f"{moeda(total)} de {moeda(orcamento)}  ({float(percentual):.0f}%)"
                  f"  ·  saldo {moeda(saldo)}  ·  {situacao}"),
            foreground=COR["perigo"] if situacao == "Orçamento excedido" else COR["texto"])
        self.barra.configure(value=min(float(percentual), 100),
                             style=estilo_barra(percentual))
        self.barra.grid()

    def _mostrar_subformulario(self):
        self.caixa_transporte.pack_forget()
        self.caixa_hospedagem.pack_forget()
        if self.categoria.get() == "Transporte":
            self.caixa_transporte.pack(fill="x", before=self.botoes)
        elif self.categoria.get() == "Hospedagem":
            self.caixa_hospedagem.pack(fill="x", before=self.botoes)

    def novo(self):
        self.id_atual = None
        for form in (self.form_despesa, self.form_transporte, self.form_hospedagem):
            form.limpar()
        viagem = self._viagem_filtrada()
        if viagem is not None:
            self.form_despesa.preencher({"id_viagem": viagem})
        self.categoria.set("Outra")
        self._mostrar_subformulario()
        self.tabela.arvore.selection_remove(self.tabela.arvore.selection())
        self.modo.configure(text="NOVA")

    def _ao_selecionar(self, _evento):
        linha = self.tabela.linha_selecionada()
        if linha is None:
            return
        chave = {"id_despesas": linha[0]}
        try:
            colunas, dados = db.consultar(SQL_BUSCAR_DESPESA, chave)
            col_t, dados_t = db.consultar(SQL_BUSCAR_TRANSPORTE, chave)
            col_h, dados_h = db.consultar(SQL_BUSCAR_HOSPEDAGEM, chave)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        if not dados:
            return

        self.id_atual = linha[0]
        self.form_transporte.limpar()
        self.form_hospedagem.limpar()
        self.form_despesa.preencher(dict(zip(colunas, dados[0])))
        if dados_t:
            self.categoria.set("Transporte")
            self.form_transporte.preencher(dict(zip(col_t, dados_t[0])))
        elif dados_h:
            self.categoria.set("Hospedagem")
            self.form_hospedagem.preencher(dict(zip(col_h, dados_h[0])))
        else:
            self.categoria.set("Outra")
        self._mostrar_subformulario()
        self.modo.configure(text="EDITANDO")

    def salvar(self):
        categoria = self.categoria.get()
        try:
            despesa = self.form_despesa.valores()
            transporte = self.form_transporte.valores() if categoria == "Transporte" else None
            hospedagem = self.form_hospedagem.valores() if categoria == "Hospedagem" else None
        except ValueError as erro:
            messagebox.showwarning("Atenção", str(erro))
            return

        try:
            with db.transacao() as cur:
                if self.id_atual is None:
                    cur.execute(SQL_INSERIR_DESPESA, despesa)
                    id_despesas = cur.fetchone()[0]
                else:
                    id_despesas = self.id_atual
                    despesa["id_despesas"] = id_despesas
                    # remove a especialização antiga; ela é regravada abaixo
                    cur.execute(SQL_REMOVER_TRANSPORTE, {"id_despesas": id_despesas})
                    cur.execute(SQL_REMOVER_HOSPEDAGEM, {"id_despesas": id_despesas})
                    cur.execute(SQL_ATUALIZAR_DESPESA, despesa)

                if transporte is not None:
                    transporte["id_despesas"] = id_despesas
                    cur.execute(SQL_INSERIR_TRANSPORTE, transporte)
                elif hospedagem is not None:
                    hospedagem["id_despesas"] = id_despesas
                    cur.execute(SQL_INSERIR_HOSPEDAGEM, hospedagem)
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return

        self.novo()
        self.listar()
        avisar("Despesa gravada com sucesso.")

    def excluir(self):
        if self.id_atual is None:
            messagebox.showwarning("Atenção", "Selecione uma despesa na lista.")
            return
        if not messagebox.askyesno("Confirmar exclusão", "Excluir a despesa selecionada?"):
            return
        try:
            db.executar(SQL_EXCLUIR_DESPESA, {"id_despesas": self.id_atual})
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        self.novo()
        self.listar()
        avisar("Despesa excluída.")
