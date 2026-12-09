"""
Tela de login e de criação de conta.

A senha é conferida pelo próprio PostgreSQL (crypt/pgcrypto) em sessao.py.
Quem cria a conta vira um VIAJANTE novo e já entra no sistema.
"""

import tkinter as tk
from tkinter import ttk
from pathlib import Path
from PIL import Image, ImageTk, ImageOps

import db
import sessao
from componentes import card
from estilo import COR

DOCUMENTOS = ["Passaporte", "RG", "CNH", "Outro"]


class TelaLogin(ttk.Frame):
    def __init__(self, master, ao_entrar):
        super().__init__(master, style="Login.TFrame")
        self.ao_entrar = ao_entrar
        # Carrega a imagem de fundo
        caminho_imagem = (
            Path(__file__).resolve().parent.parent
            / "assets" / "login_background.png"
        )

        self.imagem_original = Image.open(caminho_imagem)
        self.imagem_fundo = None

        self.fundo = tk.Label(self, borderwidth=0, highlightthickness=0)
        self.fundo.place(x=0, y=0, relwidth=1, relheight=1)
        self.fundo.lower()

        centro = ttk.Frame(self, style="Login.TFrame")
        centro.place(relx=0.28, rely=0.5, anchor="center")

        marca = ttk.Frame(centro, style="Login.TFrame")
        marca.pack(anchor="w", pady=(0, 4))
        tk.Frame(marca, width=12, height=30, background=COR["primaria"]).pack(
            side="left", padx=(0, 12))
        ttk.Label(marca, text="Expedições Turísticas", style="LoginMarca.TLabel").pack(
            side="left")
        ttk.Label(centro, text="Planejamento de viagens e roteiros turísticos",
                  style="LoginSub.TLabel").pack(anchor="w", pady=(0, 18))

        cartao, self.conteudo = card(centro, padding=(28, 24))
        cartao.pack(fill="x")

        ttk.Label(centro, text="Contas de exemplo:  admin / admin123   ·   "
                               "eduardo / 123456",
                  style="LoginSub.TLabel").pack(anchor="w", pady=(14, 0))
        self.mostrar_entrar()
        self.bind("<Configure>", self.redimensionar_fundo)
            
    def redimensionar_fundo(self, event):
        largura = event.width
        altura = event.height

        if largura <= 1 or altura <= 1:
            return

        imagem = ImageOps.fit(
            self.imagem_original,
            (largura, altura),
            method=Image.Resampling.LANCZOS
        )

        self.imagem_fundo = ImageTk.PhotoImage(imagem)
        self.fundo.configure(image=self.imagem_fundo)

    # --------------------------------------------------------------
    def _limpar(self):
        for filho in self.conteudo.winfo_children():
            filho.destroy()

    def _campo(self, rotulo, secreto=False, opcoes=None):
        ttk.Label(self.conteudo, text=rotulo, style="Campo.TLabel").pack(
            anchor="w", pady=(8, 2))
        if opcoes is not None:
            widget = ttk.Combobox(self.conteudo, values=opcoes, state="readonly", width=38)
        else:
            widget = ttk.Entry(self.conteudo, width=40, show="*" if secreto else "")
        widget.pack(fill="x")
        return widget

    def _rodape(self, texto_principal, acao_principal, texto_link, acao_link):
        self.erro = ttk.Label(self.conteudo, text="", style="Erro.TLabel",
                              wraplength=340, justify="left")
        self.erro.pack(anchor="w", pady=(10, 0))
        botoes = ttk.Frame(self.conteudo, style="Interno.TFrame")
        botoes.pack(fill="x", pady=(10, 0))
        ttk.Button(botoes, text=texto_principal, style="Primario.TButton",
                   command=acao_principal).pack(side="left")
        ttk.Button(botoes, text=texto_link, style="Link.TButton",
                   command=acao_link).pack(side="right")

    def mostrar_entrar(self):
        self._limpar()
        ttk.Label(self.conteudo, text="Entrar", style="LoginTitulo.TLabel").pack(anchor="w")
        ttk.Label(self.conteudo, text="Use o seu login para ver as suas viagens.",
                  style="CardSuave.TLabel").pack(anchor="w", pady=(0, 6))
        self.login = self._campo("Login")
        self.senha = self._campo("Senha", secreto=True)
        self._rodape("Entrar", self.entrar, "Criar conta", self.mostrar_cadastro)
        for widget in (self.login, self.senha):
            widget.bind("<Return>", lambda _e: self.entrar())
        self.login.focus_set()

    def mostrar_cadastro(self):
        self._limpar()
        ttk.Label(self.conteudo, text="Criar conta", style="LoginTitulo.TLabel").pack(
            anchor="w")
        ttk.Label(self.conteudo, text="Você será cadastrado como viajante.",
                  style="CardSuave.TLabel").pack(anchor="w", pady=(0, 6))
        self.nome = self._campo("Nome completo")
        self.documento = self._campo("Tipo de documento", opcoes=DOCUMENTOS)
        self.novo_login = self._campo("Login (letras minúsculas, números, . ou _)")
        self.nova_senha = self._campo("Senha (mínimo de 6 caracteres)", secreto=True)
        self.confirmacao = self._campo("Confirme a senha", secreto=True)
        self._rodape("Criar conta e entrar", self.criar_conta, "Voltar", self.mostrar_entrar)
        self.confirmacao.bind("<Return>", lambda _e: self.criar_conta())
        self.nome.focus_set()

    # --------------------------------------------------------------
    def entrar(self):
        try:
            erro = sessao.entrar(self.login.get(), self.senha.get())
        except db.ErroBanco as e:
            erro = str(e)
        if erro:
            self.erro.configure(text=erro)
            self.senha.delete(0, tk.END)
            return
        self.ao_entrar()

    def criar_conta(self):
        try:
            erro = sessao.criar_conta(self.nome.get(), self.documento.get(),
                                      self.novo_login.get(), self.nova_senha.get(),
                                      self.confirmacao.get())
        except db.ErroBanco as e:
            erro = str(e)
        if erro:
            self.erro.configure(text=erro)
            return
        self.ao_entrar()
