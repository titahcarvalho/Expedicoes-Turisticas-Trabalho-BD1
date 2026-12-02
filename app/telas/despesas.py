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
from componentes import Campo, Formulario, Tabela, carregar_opcoes, formatar, id_da_opcao
from telas.cadastros import SQL_OPCOES_DESTINO, SQL_OPCOES_VIAGEM

TODAS = "(todas as viagens)"

SQL_LISTAR = """
    SELECT dd.id_despesas, dd.viagem, dd.despesa, dd.categoria, dd.valor
    FROM vw_despesas_detalhadas dd
    WHERE %(id_viagem)s IS NULL OR dd.id_viagem = %(id_viagem)s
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
        super().__init__(master, padding=10)
        self.id_atual = None

        ttk.Label(self, text="Despesas, transportes e hospedagens",
                  style="Titulo.TLabel").pack(anchor="w")

        # ---- filtro por viagem + resumo do orçamento ----
        filtro = ttk.Frame(self)
        filtro.pack(fill="x", pady=(6, 0))
        ttk.Label(filtro, text="Mostrar despesas de:").pack(side="left")
        self.filtro_viagem = ttk.Combobox(filtro, state="readonly", width=45)
        self.filtro_viagem.pack(side="left", padx=4)
        self.filtro_viagem.bind("<<ComboboxSelected>>", lambda _e: self.listar())
        self.resumo = ttk.Label(filtro, text="", style="Destaque.TLabel")
        self.resumo.pack(side="left", padx=12)

        # ---- dados comuns (superclasse DESPESAS) ----
        caixa = ttk.LabelFrame(self, text="Despesa", padding=6)
        caixa.pack(fill="x", pady=6)
        self.form_despesa = Formulario(caixa, [
            Campo("id_despesas", "Código", "inteiro", somente_leitura=True, largura=10),
            Campo("nome", "Descrição", obrigatorio=True, largura=30),
            Campo("valor", "Valor (R$)", "numero", obrigatorio=True, largura=12),
            Campo("id_viagem", "Viagem", "fk", obrigatorio=True,
                  sql_opcoes=SQL_OPCOES_VIAGEM, largura=40),
        ])
        self.form_despesa.grid(row=0, column=0, sticky="w")

        categorias = ttk.Frame(caixa)
        categorias.grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Label(categorias, text="Categoria:").pack(side="left", padx=(8, 4))
        self.categoria = tk.StringVar(value="Outra")
        for nome in ("Outra", "Transporte", "Hospedagem"):
            ttk.Radiobutton(categorias, text=nome, value=nome, variable=self.categoria,
                            command=self._mostrar_subformulario).pack(side="left", padx=4)

        # ---- especializações ----
        self.caixa_transporte = ttk.LabelFrame(self, text="Transporte", padding=6)
        self.form_transporte = Formulario(self.caixa_transporte, [
            Campo("tipo", "Tipo", "lista",
                  opcoes=["Avião", "Ônibus", "Carro", "4x4", "Barco", "Trem", "Outro"],
                  largura=12),
            Campo("nome_empresa", "Empresa", largura=25),
            Campo("data_hora_partida", "Partida", "datahora", obrigatorio=True, largura=16),
            Campo("data_hora_chegada", "Chegada", "datahora", obrigatorio=True, largura=16),
            Campo("loc_origem", "Origem", largura=25),
            Campo("loc_destino", "Destino", largura=25),
        ])
        self.form_transporte.pack(anchor="w")

        self.caixa_hospedagem = ttk.LabelFrame(self, text="Hospedagem", padding=6)
        self.form_hospedagem = Formulario(self.caixa_hospedagem, [
            Campo("nome_local", "Nome do local", largura=25),
            Campo("tipo", "Tipo", "lista",
                  opcoes=["Hotel", "Pousada", "Hostel", "Apartamento", "Camping", "Outro"],
                  largura=12),
            Campo("data_entrada", "Entrada", "data", obrigatorio=True, largura=12),
            Campo("data_saida", "Saída", "data", obrigatorio=True, largura=12),
            Campo("id_destino", "Destino", "fk", obrigatorio=True,
                  sql_opcoes=SQL_OPCOES_DESTINO, largura=35),
        ])
        self.form_hospedagem.pack(anchor="w")

        # ---- botões ----
        self.botoes = ttk.Frame(self)
        self.botoes.pack(fill="x")
        ttk.Button(self.botoes, text="Novo", command=self.novo).pack(side="left")
        ttk.Button(self.botoes, text="Salvar", command=self.salvar).pack(side="left", padx=4)
        ttk.Button(self.botoes, text="Excluir", command=self.excluir).pack(side="left")
        self.modo = ttk.Label(self.botoes, text="Modo: inclusão", foreground="gray")
        self.modo.pack(side="left", padx=12)

        self.tabela = Tabela(self, altura=9)
        self.tabela.pack(fill="both", expand=True, pady=(8, 0))
        self.tabela.arvore.bind("<<TreeviewSelect>>", self._ao_selecionar)

    # --------------------------------------------------------------
    def atualizar(self):
        try:
            self.form_despesa.recarregar_opcoes()
            self.form_hospedagem.recarregar_opcoes()
            atual = self.filtro_viagem.get()
            self.filtro_viagem.configure(values=[TODAS] + carregar_opcoes(SQL_OPCOES_VIAGEM))
            self.filtro_viagem.set(atual or TODAS)
            self.listar()
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))

    def _viagem_filtrada(self):
        texto = self.filtro_viagem.get()
        return None if texto in ("", TODAS) else id_da_opcao(texto)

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

        if not orc:  # todas as viagens (ou viagem excluída em outra aba)
            total = sum((linha[4] for linha in linhas), Decimal(0))
            self.resumo.configure(text=f"Total geral: R$ {formatar(total)}",
                                  foreground="black")
            return
        orcamento, total, saldo, percentual, situacao = orc[0]
        if orcamento is None:
            texto = f"Gasto: R$ {formatar(total)}  |  {situacao}"
        else:
            texto = (f"Orçamento: R$ {formatar(orcamento)}  |  Gasto: R$ {formatar(total)}"
                     f" ({formatar(percentual)}%)  |  Saldo: R$ {formatar(saldo)}"
                     f"  |  {situacao}")
        self.resumo.configure(
            text=texto,
            foreground="firebrick" if situacao == "Orçamento excedido" else "darkgreen")

    def _mostrar_subformulario(self):
        self.caixa_transporte.pack_forget()
        self.caixa_hospedagem.pack_forget()
        if self.categoria.get() == "Transporte":
            self.caixa_transporte.pack(fill="x", pady=(0, 6), before=self.botoes)
        elif self.categoria.get() == "Hospedagem":
            self.caixa_hospedagem.pack(fill="x", pady=(0, 6), before=self.botoes)

    def novo(self):
        self.id_atual = None
        for form in (self.form_despesa, self.form_transporte, self.form_hospedagem):
            form.limpar()
        viagem = self._viagem_filtrada()
        if viagem is not None:
            self.form_despesa.preencher({"id_viagem": viagem})
        self.categoria.set("Outra")
        self._mostrar_subformulario()
        self.modo.configure(text="Modo: inclusão")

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
        self.modo.configure(text="Modo: alteração")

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

        messagebox.showinfo("Sucesso", "Despesa gravada.")
        self.novo()
        self.listar()

    def excluir(self):
        if self.id_atual is None:
            messagebox.showwarning("Atenção", "Selecione uma despesa na lista.")
            return
        if not messagebox.askyesno("Confirmar", "Excluir a despesa selecionada?"):
            return
        try:
            db.executar(SQL_EXCLUIR_DESPESA, {"id_despesas": self.id_atual})
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        self.novo()
        self.listar()
