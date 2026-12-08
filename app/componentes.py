"""
Componentes reutilizáveis da interface (Tkinter).

- Campo / Formulario: monta rótulos e caixas de entrada e converte os valores.
- Tabela: Treeview listrada com barras de rolagem.
- TelaCadastro: tela padrão de cadastro (listar, inserir, alterar, excluir).
  Ela NÃO gera SQL: recebe os comandos SQL prontos de cada tela.
"""

import tkinter as tk
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from tkinter import messagebox, ttk

import db
from estilo import COR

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


def moeda(valor):
    return "R$ " + formatar(Decimal(0) if valor is None else Decimal(valor))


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
# Barra de status (mensagens de sucesso sem janela pop-up)
# ------------------------------------------------------------------

_funcao_status = None


def registrar_status(funcao):
    global _funcao_status
    _funcao_status = funcao


def avisar(texto, tipo="sucesso"):
    if _funcao_status is not None:
        _funcao_status(texto, tipo)


# ------------------------------------------------------------------
# Blocos de layout
# ------------------------------------------------------------------


def cabecalho(master, titulo, descricao=""):
    """Título grande da tela com uma linha de descrição."""
    quadro = ttk.Frame(master)
    quadro.pack(fill="x", pady=(0, 14))
    ttk.Label(quadro, text=titulo, style="Titulo.TLabel").pack(anchor="w")
    if descricao:
        ttk.Label(quadro, text=descricao, style="Subtitulo.TLabel").pack(anchor="w")
    return quadro


def card(master, titulo=None, padding=16):
    """
    Cartão branco com borda. Devolve (cartao, conteudo):
    use 'cartao' para posicioná-lo e 'conteudo' para colocar widgets dentro.
    """
    cartao = ttk.Frame(master, style="Card.TFrame", padding=1)
    conteudo = ttk.Frame(cartao, style="Interno.TFrame", padding=padding)
    conteudo.pack(fill="both", expand=True)
    if titulo:
        ttk.Label(conteudo, text=titulo.upper(), style="Secao.TLabel").pack(
            anchor="w", pady=(0, 10))
    return cartao, conteudo


# ------------------------------------------------------------------
# Campos e formulário
# ------------------------------------------------------------------


class Campo:
    """
    tipo: 'texto', 'inteiro', 'numero', 'data', 'datahora',
          'lista'  (opções fixas) ou 'fk' (opções vindas de um SELECT id, descricao)
    """

    def __init__(self, nome, rotulo, tipo="texto", obrigatorio=False,
                 somente_leitura=False, opcoes=None, sql_opcoes=None, largura=30,
                 secreto=False):
        self.nome = nome
        self.rotulo = rotulo
        self.tipo = tipo
        self.obrigatorio = obrigatorio
        self.somente_leitura = somente_leitura
        self.opcoes = opcoes or []
        self.sql_opcoes = sql_opcoes
        self.largura = largura
        self.secreto = secreto  # senha: mostra * no lugar das letras
        self.widget = None


class Formulario(ttk.Frame):
    """Campos com o rótulo em cima, distribuídos em colunas."""

    DICAS = {"data": "DD/MM/AAAA", "datahora": "DD/MM/AAAA HH:MM"}

    def __init__(self, master, campos, colunas=3):
        super().__init__(master, style="Interno.TFrame")
        self.campos = campos

        for i, campo in enumerate(campos):
            linha, col = divmod(i, colunas)
            rotulo = campo.rotulo + (" *" if campo.obrigatorio else "")
            if campo.tipo in self.DICAS:
                rotulo += f"  ({self.DICAS[campo.tipo]})"
            ttk.Label(self, text=rotulo, style="Campo.TLabel").grid(
                row=linha * 2, column=col, sticky="w", padx=(0, 16), pady=(4, 2))

            if campo.tipo in ("lista", "fk"):
                widget = ttk.Combobox(self, width=campo.largura, state="readonly",
                                      values=campo.opcoes)
            else:
                widget = ttk.Entry(self, width=campo.largura,
                                   show="*" if campo.secreto else "")
            if campo.somente_leitura:
                widget.configure(state="disabled")
            widget.grid(row=linha * 2 + 1, column=col, sticky="ew",
                        padx=(0, 16), pady=(0, 6))
            campo.widget = widget

        for col in range(colunas):
            self.columnconfigure(col, weight=1, uniform="campos")

    # -- opções das listas de chave estrangeira --
    def recarregar_opcoes(self):
        for campo in self.campos:
            if campo.tipo == "fk" and campo.sql_opcoes:
                campo.widget.configure(values=carregar_opcoes(campo.sql_opcoes))

    # -- leitura e escrita dos valores --
    def _definir_texto(self, campo, texto):
        estado = "readonly" if campo.tipo in ("lista", "fk") else "normal"
        campo.widget.configure(state="normal" if campo.somente_leitura else estado)
        if isinstance(campo.widget, ttk.Combobox):
            campo.widget.set(texto)
        else:
            campo.widget.delete(0, tk.END)
            campo.widget.insert(0, texto)
        campo.widget.configure(state="disabled" if campo.somente_leitura else estado)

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
    def __init__(self, master, altura=10):
        super().__init__(master, style="Interno.TFrame")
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
        self.arvore.tag_configure("par", background=COR["zebra"])
        self.linhas = []

    def mostrar(self, colunas, linhas):
        self.arvore.delete(*self.arvore.get_children())
        self.arvore.configure(columns=colunas)
        self.linhas = list(linhas)
        textos = [[formatar(v) for v in linha] for linha in self.linhas]

        for i, col in enumerate(colunas):
            titulo = col.replace("_", " ").upper()
            maior = max([len(titulo)] + [len(t[i]) for t in textos[:60]])
            largura = min(max(70, maior * 8 + 24), 380)
            numerica = bool(self.linhas) and isinstance(
                self.linhas[0][i], (int, float, Decimal)) and not col.startswith("id_")
            self.arvore.heading(col, text=titulo, anchor="e" if numerica else "w")
            self.arvore.column(col, width=largura, minwidth=60,
                               anchor="e" if numerica else "w", stretch=True)

        for i, valores in enumerate(textos):
            self.arvore.insert("", tk.END, iid=str(i), values=valores,
                               tags=("par",) if i % 2 else ())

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
                 sql_inserir, sql_atualizar, sql_excluir, descricao="",
                 aviso_exclusao="Deseja excluir o registro selecionado?",
                 permite_excluir=True):
        super().__init__(master, padding=(28, 22))
        self.chave = chave
        self.sql_listar = sql_listar
        self.sql_buscar = sql_buscar
        self.sql_inserir = sql_inserir
        self.sql_atualizar = sql_atualizar
        self.sql_excluir = sql_excluir
        self.aviso_exclusao = aviso_exclusao
        self.chave_atual = None  # None = modo de inclusão

        cabecalho(self, titulo, descricao)

        # ---- cartão do formulário ----
        cartao, conteudo = card(self)
        cartao.pack(fill="x")
        topo = ttk.Frame(conteudo, style="Interno.TFrame")
        topo.pack(fill="x", pady=(0, 8))
        ttk.Label(topo, text="DADOS DO REGISTRO", style="Secao.TLabel").pack(side="left")
        self.modo = ttk.Label(topo, text="NOVO", style="Modo.TLabel")
        self.modo.pack(side="right")

        self.formulario = Formulario(conteudo, campos)
        self.formulario.pack(fill="x")

        botoes = ttk.Frame(conteudo, style="Interno.TFrame")
        botoes.pack(fill="x", pady=(10, 0))
        ttk.Button(botoes, text="Salvar", style="Primario.TButton",
                   command=self.salvar).pack(side="left")
        ttk.Button(botoes, text="Limpar / Novo", command=self.novo).pack(
            side="left", padx=8)
        if permite_excluir:
            ttk.Button(botoes, text="Excluir", style="Perigo.TButton",
                       command=self.excluir).pack(side="right")

        # ---- cartão da lista ----
        cartao, conteudo = card(self)
        cartao.pack(fill="both", expand=True, pady=(14, 0))
        barra = ttk.Frame(conteudo, style="Interno.TFrame")
        barra.pack(fill="x", pady=(0, 10))
        ttk.Label(barra, text="REGISTROS", style="Secao.TLabel").pack(side="left")
        self.contador = ttk.Label(barra, text="", style="CardSuave.TLabel")
        self.contador.pack(side="left", padx=10)
        ttk.Button(barra, text="Buscar", command=self.listar).pack(side="right")
        self.busca = ttk.Entry(barra, width=28)
        self.busca.pack(side="right", padx=6)
        self.busca.bind("<Return>", lambda _e: self.listar())
        ttk.Label(barra, text="Pesquisar:", style="CardSuave.TLabel").pack(side="right")

        self.tabela = Tabela(conteudo)
        self.tabela.pack(fill="both", expand=True)
        self.tabela.arvore.bind("<<TreeviewSelect>>", self._ao_selecionar)

    # Chamado sempre que a tela é aberta
    def atualizar(self):
        try:
            self.formulario.recarregar_opcoes()
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.listar()

    def listar(self):
        termo = f"%{self.busca.get().strip()}%"
        try:
            colunas, linhas = db.consultar(self.sql_listar, {"busca": termo})
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        self.tabela.mostrar(colunas, linhas)
        total = len(linhas)
        self.contador.configure(text=f"{total} registro{'s' if total != 1 else ''}")

    def novo(self):
        self.chave_atual = None
        self.formulario.limpar()
        self.tabela.arvore.selection_remove(self.tabela.arvore.selection())
        self.modo.configure(text="NOVO")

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
            self.modo.configure(text="EDITANDO")

    def salvar(self):
        try:
            valores = self.formulario.valores()
        except ValueError as erro:
            messagebox.showwarning("Atenção", str(erro))
            return
        try:
            if self.chave_atual is None:
                db.executar(self.sql_inserir, valores)
                mensagem = "Registro incluído com sucesso."
            else:
                for nome, valor in self.chave_atual.items():
                    valores[f"antigo_{nome}"] = valor
                db.executar(self.sql_atualizar, valores)
                mensagem = "Alterações salvas."
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        self.novo()
        self.listar()
        avisar(mensagem)

    def excluir(self):
        if self.chave_atual is None:
            messagebox.showwarning("Atenção", "Selecione um registro na lista.")
            return
        if not messagebox.askyesno("Confirmar exclusão", self.aviso_exclusao):
            return
        try:
            db.executar(self.sql_excluir, self.chave_atual)
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        self.novo()
        self.listar()
        avisar("Registro excluído.")
