"""
Componentes reutilizáveis da interface (Tkinter).

- Campo / Formulario: monta rótulos e caixas de entrada e converte os valores.
- Tabela: Treeview com barras de rolagem.
- TelaCadastro: tela padrão de cadastro (listar, inserir, alterar, excluir).
  Ela NÃO gera SQL: recebe os comandos SQL prontos de cada tela.
"""

import tkinter as tk
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from tkinter import messagebox, ttk

import db

# ------------------------------------------------------------------
# Conversão de valores (texto da tela <-> Python)
# ------------------------------------------------------------------


def texto_para_data(texto):
    texto = texto.strip()
    if not texto:
        return None
    try:
        return datetime.strptime(texto, "%d/%m/%Y").date()
    except ValueError:
        raise ValueError(f"Data inválida: '{texto}'. Use o formato DD/MM/AAAA.")


def texto_para_datahora(texto):
    texto = texto.strip()
    if not texto:
        return None
    try:
        return datetime.strptime(texto, "%d/%m/%Y %H:%M")
    except ValueError:
        raise ValueError(f"Data/hora inválida: '{texto}'. Use DD/MM/AAAA HH:MM.")


def texto_para_numero(texto):
    texto = texto.strip()
    if not texto:
        return None
    if "," in texto:  # aceita 1.234,56
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return Decimal(texto)
    except InvalidOperation:
        raise ValueError(f"Número inválido: '{texto}'.")


def formatar(valor):
    """Converte um valor vindo do banco em texto para exibir."""
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, Decimal):
        texto = f"{valor:,.2f}"
        return texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return str(valor)


def id_da_opcao(texto):
    """'101 - Férias em Manaus' -> 101"""
    texto = texto.strip()
    if not texto:
        return None
    return int(texto.split(" - ", 1)[0])


def carregar_opcoes(sql):
    """Executa um SELECT (id, descrição) e devolve ['id - descrição', ...]."""
    _, linhas = db.consultar(sql)
    return [f"{linha[0]} - {linha[1]}" for linha in linhas]


# ------------------------------------------------------------------
# Campos e formulário
# ------------------------------------------------------------------


class Campo:
    """
    tipo: 'texto', 'texto_longo', 'inteiro', 'numero', 'data', 'datahora',
          'lista'  (opções fixas) ou 'fk' (opções vindas de um SELECT id, descricao)
    """

    def __init__(self, nome, rotulo, tipo="texto", obrigatorio=False,
                 somente_leitura=False, opcoes=None, sql_opcoes=None, largura=30):
        self.nome = nome
        self.rotulo = rotulo
        self.tipo = tipo
        self.obrigatorio = obrigatorio
        self.somente_leitura = somente_leitura
        self.opcoes = opcoes or []
        self.sql_opcoes = sql_opcoes
        self.largura = largura
        self.widget = None


class Formulario(ttk.Frame):
    def __init__(self, master, campos, colunas=2):
        super().__init__(master)
        self.campos = campos
        dicas = {"data": "DD/MM/AAAA", "datahora": "DD/MM/AAAA HH:MM"}

        for i, campo in enumerate(campos):
            linha, col = divmod(i, colunas)
            rotulo = campo.rotulo + (" *" if campo.obrigatorio else "")
            if campo.tipo in dicas:
                rotulo += f" ({dicas[campo.tipo]})"
            ttk.Label(self, text=rotulo).grid(
                row=linha, column=col * 2, sticky="e", padx=(8, 4), pady=3)

            if campo.tipo in ("lista", "fk"):
                widget = ttk.Combobox(self, width=campo.largura, state="readonly",
                                      values=campo.opcoes)
            else:
                widget = ttk.Entry(self, width=campo.largura)
            if campo.somente_leitura:
                widget.configure(state="disabled")
            widget.grid(row=linha, column=col * 2 + 1, sticky="w", padx=(0, 8), pady=3)
            campo.widget = widget

    # -- opções das listas de chave estrangeira --
    def recarregar_opcoes(self):
        for campo in self.campos:
            if campo.tipo == "fk" and campo.sql_opcoes:
                campo.widget.configure(values=carregar_opcoes(campo.sql_opcoes))

    # -- leitura e escrita dos valores --
    def _definir_texto(self, campo, texto):
        estado = "readonly" if campo.tipo in ("lista", "fk") else "normal"
        campo.widget.configure(state=estado if not campo.somente_leitura else "normal")
        if isinstance(campo.widget, ttk.Combobox):
            campo.widget.set(texto)
        else:
            campo.widget.delete(0, tk.END)
            campo.widget.insert(0, texto)
        if campo.somente_leitura:
            campo.widget.configure(state="disabled")
        else:
            campo.widget.configure(state=estado)

    def limpar(self):
        for campo in self.campos:
            self._definir_texto(campo, "")

    def preencher(self, valores):
        """valores: dicionário {nome_do_campo: valor_do_banco}"""
        for campo in self.campos:
            if campo.nome not in valores:
                continue
            valor = valores[campo.nome]
            if campo.tipo == "fk" and valor is not None:
                opcoes = campo.widget.cget("values") or ()
                texto = next((o for o in opcoes if id_da_opcao(o) == valor),
                             str(valor))
            else:
                texto = formatar(valor)
                if campo.tipo == "numero" and valor is not None:
                    texto = str(valor).replace(".", ",")
            self._definir_texto(campo, texto)

    def valores(self):
        """Lê a tela e devolve {nome: valor_convertido}. Lança ValueError."""
        resultado = {}
        for campo in self.campos:
            texto = campo.widget.get()
            if campo.tipo == "data":
                valor = texto_para_data(texto)
            elif campo.tipo == "datahora":
                valor = texto_para_datahora(texto)
            elif campo.tipo == "numero":
                valor = texto_para_numero(texto)
            elif campo.tipo == "inteiro":
                valor = int(texto) if texto.strip() else None
            elif campo.tipo == "fk":
                valor = id_da_opcao(texto)
            else:
                valor = texto.strip() or None

            if campo.obrigatorio and valor is None and not campo.somente_leitura:
                raise ValueError(f"Preencha o campo '{campo.rotulo}'.")
            resultado[campo.nome] = valor
        return resultado


# ------------------------------------------------------------------
# Tabela (lista de resultados)
# ------------------------------------------------------------------


class Tabela(ttk.Frame):
    def __init__(self, master, altura=12):
        super().__init__(master)
        self.arvore = ttk.Treeview(self, show="headings", height=altura,
                                   selectmode="browse")
        rolagem_y = ttk.Scrollbar(self, orient="vertical", command=self.arvore.yview)
        rolagem_x = ttk.Scrollbar(self, orient="horizontal", command=self.arvore.xview)
        self.arvore.configure(yscrollcommand=rolagem_y.set,
                              xscrollcommand=rolagem_x.set)
        self.arvore.grid(row=0, column=0, sticky="nsew")
        rolagem_y.grid(row=0, column=1, sticky="ns")
        rolagem_x.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.linhas = []

    def mostrar(self, colunas, linhas):
        self.arvore.delete(*self.arvore.get_children())
        self.arvore.configure(columns=colunas)
        for col in colunas:
            titulo = col.replace("_", " ").capitalize()
            self.arvore.heading(col, text=titulo)
            self.arvore.column(col, width=max(80, len(titulo) * 9), anchor="w")
        self.linhas = list(linhas)
        for i, linha in enumerate(self.linhas):
            self.arvore.insert("", tk.END, iid=str(i),
                               values=[formatar(v) for v in linha])

    def linha_selecionada(self):
        selecao = self.arvore.selection()
        if not selecao:
            return None
        return self.linhas[int(selecao[0])]


# ------------------------------------------------------------------
# Tela de cadastro padrão
# ------------------------------------------------------------------


class TelaCadastro(ttk.Frame):
    """
    Tela genérica de cadastro. Cada tela concreta informa:
      campos        -> lista de Campo
      chave         -> nomes dos campos da chave primária
      sql_listar    -> SELECT com o parâmetro %(busca)s; as primeiras
                       colunas devem ser a chave, na ordem de 'chave'
      sql_buscar    -> SELECT de um registro pela chave; os nomes das
                       colunas devem ser iguais aos nomes dos campos
      sql_inserir   -> INSERT usando %(nome_do_campo)s
      sql_atualizar -> UPDATE usando %(nome_do_campo)s e %(antigo_<chave>)s
      sql_excluir   -> DELETE usando %(nome_da_chave)s
    """

    def __init__(self, master, titulo, campos, chave, sql_listar, sql_buscar,
                 sql_inserir, sql_atualizar, sql_excluir,
                 aviso_exclusao="Deseja excluir o registro selecionado?"):
        super().__init__(master, padding=10)
        self.chave = chave
        self.sql_listar = sql_listar
        self.sql_buscar = sql_buscar
        self.sql_inserir = sql_inserir
        self.sql_atualizar = sql_atualizar
        self.sql_excluir = sql_excluir
        self.aviso_exclusao = aviso_exclusao
        self.chave_atual = None  # None = modo de inclusão

        ttk.Label(self, text=titulo, style="Titulo.TLabel").pack(anchor="w")

        caixa = ttk.LabelFrame(self, text="Dados", padding=6)
        caixa.pack(fill="x", pady=6)
        self.formulario = Formulario(caixa, campos)
        self.formulario.pack(anchor="w")

        botoes = ttk.Frame(self)
        botoes.pack(fill="x")
        ttk.Button(botoes, text="Novo", command=self.novo).pack(side="left")
        ttk.Button(botoes, text="Salvar", command=self.salvar).pack(side="left", padx=4)
        ttk.Button(botoes, text="Excluir", command=self.excluir).pack(side="left")
        self.modo = ttk.Label(botoes, text="Modo: inclusão", foreground="gray")
        self.modo.pack(side="left", padx=12)

        ttk.Label(botoes, text="Buscar:").pack(side="left", padx=(20, 4))
        self.busca = ttk.Entry(botoes, width=25)
        self.busca.pack(side="left")
        self.busca.bind("<Return>", lambda _e: self.listar())
        ttk.Button(botoes, text="Filtrar", command=self.listar).pack(side="left", padx=4)

        self.tabela = Tabela(self)
        self.tabela.pack(fill="both", expand=True, pady=(8, 0))
        self.tabela.arvore.bind("<<TreeviewSelect>>", self._ao_selecionar)

    # Chamado sempre que a aba é aberta
    def atualizar(self):
        try:
            self.formulario.recarregar_opcoes()
            self.listar()
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))

    def listar(self):
        termo = f"%{self.busca.get().strip()}%"
        try:
            colunas, linhas = db.consultar(self.sql_listar, {"busca": termo})
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.tabela.mostrar(colunas, linhas)

    def novo(self):
        self.chave_atual = None
        self.formulario.limpar()
        self.tabela.arvore.selection_remove(self.tabela.arvore.selection())
        self.modo.configure(text="Modo: inclusão")

    def _ao_selecionar(self, _evento):
        linha = self.tabela.linha_selecionada()
        if linha is None:
            return
        self.chave_atual = dict(zip(self.chave, linha[:len(self.chave)]))
        try:
            colunas, linhas = db.consultar(self.sql_buscar, self.chave_atual)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        if linhas:
            self.formulario.preencher(dict(zip(colunas, linhas[0])))
            self.modo.configure(text="Modo: alteração")

    def salvar(self):
        try:
            valores = self.formulario.valores()
        except ValueError as erro:
            messagebox.showwarning("Atenção", str(erro))
            return
        try:
            if self.chave_atual is None:
                db.executar(self.sql_inserir, valores)
                messagebox.showinfo("Sucesso", "Registro incluído.")
            else:
                for nome, valor in self.chave_atual.items():
                    valores[f"antigo_{nome}"] = valor
                db.executar(self.sql_atualizar, valores)
                messagebox.showinfo("Sucesso", "Registro alterado.")
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        self.novo()
        self.listar()

    def excluir(self):
        if self.chave_atual is None:
            messagebox.showwarning("Atenção", "Selecione um registro na lista.")
            return
        if not messagebox.askyesno("Confirmar", self.aviso_exclusao):
            return
        try:
            db.executar(self.sql_excluir, self.chave_atual)
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        self.novo()
        self.listar()
