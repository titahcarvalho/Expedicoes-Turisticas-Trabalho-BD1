"""
Expedições Turísticas - Sistema de planejamento de viagens
CSI602 - Banco de Dados I - UFOP

Execução:  python3 main.py   (dentro da pasta app/)

Fluxo: tela de login -> janela principal com o menu do perfil.
  ADMIN    vê e altera tudo (é o sistema completo).
  VIAJANTE vê e altera só as viagens em que tem reserva.
"""

import tkinter as tk
from tkinter import messagebox, ttk

import componentes
import db
import estilo
import sessao
from estilo import COR
from telas.cadastros import (tela_agenda_passeios, tela_destinos, tela_destinos_viagem,
                             tela_passeios, tela_reservas, tela_viagens, tela_viajantes)
from telas.contas import TelaMinhaConta, tela_usuarios
from telas.despesas import TelaDespesas
from telas.inicio import TelaInicio
from telas.login import TelaLogin
from telas.relatorios import TelaRelatorios
from telas.roteiro import TelaRoteiro

# Menu lateral: (grupo, [(nome do item, construtor da tela), ...])
MENU_ADMIN = [
    ("VISÃO GERAL", [("Início", TelaInicio)]),
    ("PLANEJAMENTO", [("Viagens", tela_viagens),
                      ("Destinos da viagem", tela_destinos_viagem),
                      ("Agenda de passeios", tela_agenda_passeios),
                      ("Roteiro diário", TelaRoteiro)]),
    ("CADASTROS", [("Viajantes", tela_viajantes),
                   ("Reservas", tela_reservas),
                   ("Destinos", tela_destinos),
                   ("Passeios", tela_passeios),
                   ("Usuários", tela_usuarios)]),
    ("FINANCEIRO", [("Despesas", TelaDespesas),
                    ("Orçamento e relatórios", TelaRelatorios)]),
]

MENU_VIAJANTE = [
    ("MINHA ÁREA", [("Início", TelaInicio)]),
    ("MINHAS VIAGENS", [("Viagens", tela_viagens),
                        ("Participantes", tela_reservas),
                        ("Destinos da viagem", tela_destinos_viagem),
                        ("Agenda de passeios", tela_agenda_passeios),
                        ("Roteiro diário", TelaRoteiro)]),
    ("FINANCEIRO", [("Despesas", TelaDespesas)]),
    ("CATÁLOGO", [("Destinos", tela_destinos),
                  ("Passeios", tela_passeios)]),
]

# Fica fora do menu: aberta pelo botão "Minha conta" no rodapé da lateral
TELAS_EXTRAS = [("Minha conta", TelaMinhaConta)]


class Aplicacao(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Expedições Turísticas - Planejamento de Viagens")
        self.geometry("1280x800")
        self.minsize(1100, 680)
        try:
            self.attributes("-zoomed", True)  # abre maximizada (Linux)
        except tk.TclError:
            try:
                self.state("zoomed")  # Windows
            except tk.TclError:
                pass

        estilo.aplicar(self)
        self.quadro = None
        self._limpar_status = None
        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.mostrar_login()

    # --------------------------------------------------------------
    def _novo_quadro(self, estilo_quadro="TFrame"):
        if self._limpar_status is not None:
            self.after_cancel(self._limpar_status)
            self._limpar_status = None
        if self.quadro is not None:
            self.quadro.destroy()
        self.quadro = ttk.Frame(self, style=estilo_quadro)
        self.quadro.pack(fill="both", expand=True)
        return self.quadro

    def mostrar_login(self):
        quadro = self._novo_quadro("Login.TFrame")
        TelaLogin(quadro, ao_entrar=self.mostrar_principal).pack(fill="both", expand=True)

    def mostrar_principal(self):
        quadro = self._novo_quadro()
        quadro.columnconfigure(1, weight=1)
        quadro.rowconfigure(0, weight=1)
        menu = MENU_ADMIN if sessao.eh_admin() else MENU_VIAJANTE

        self._montar_menu(quadro, menu)

        # ---- área das telas ----
        area = ttk.Frame(quadro)
        area.grid(row=0, column=1, sticky="nsew")
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)

        self.telas = {}
        for _grupo, itens in menu + [("", TELAS_EXTRAS)]:
            for nome, construtor in itens:
                tela = construtor(area)
                tela.grid(row=0, column=0, sticky="nsew")
                self.telas[nome] = tela

        # ---- barra de status ----
        status = ttk.Frame(quadro, style="Status.TFrame")
        status.grid(row=1, column=1, sticky="ew")
        tk.Frame(status, height=1, background=COR["borda"]).pack(fill="x", side="top")
        self.mensagem = ttk.Label(status, text="Pronto.", style="Status.TLabel")
        self.mensagem.pack(side="left")
        config = db.ler_config()
        ttk.Label(status, style="Status.TLabel",
                  text=f"{sessao.usuario['login']} ({sessao.usuario['perfil']})  ·  "
                       f"PostgreSQL  ·  {config['dbname']} em "
                       f"{config['host']}:{config['port']}").pack(side="right")
        componentes.registrar_status(self.mostrar_status)

        self.after(50, lambda: self.abrir("Início"))

    def _montar_menu(self, quadro, menu):
        lateral = ttk.Frame(quadro, style="Lateral.TFrame", width=230)
        lateral.grid(row=0, column=0, rowspan=2, sticky="ns")
        lateral.pack_propagate(False)

        marca = ttk.Frame(lateral, style="Lateral.TFrame")
        marca.pack(anchor="w", padx=22, pady=(24, 0))
        tk.Frame(marca, width=10, height=26, background=COR["primaria"]).pack(
            side="left", padx=(0, 10))
        ttk.Label(marca, text="Expedições", style="Logo.TLabel").pack(side="left")
        ttk.Label(lateral, text="Turísticas  ·  planejamento de viagens",
                  style="LogoSub.TLabel").pack(anchor="w", padx=22, pady=(0, 10))

        # ---- usuário conectado (rodapé da lateral) ----
        # empacotado antes dos itens do menu para nunca ser cortado em telas baixas
        rodape = ttk.Frame(lateral, style="Lateral.TFrame")
        rodape.pack(side="bottom", fill="x", padx=22, pady=16)
        tk.Frame(rodape, height=1, background=COR["lateral_hover"]).pack(
            fill="x", pady=(0, 10))
        ttk.Label(rodape, text=sessao.nome(), style="LateralNome.TLabel").pack(anchor="w")
        ttk.Label(rodape, text=sessao.usuario["perfil"],
                  style="LateralPerfil.TLabel").pack(anchor="w", pady=(0, 8))
        botoes = ttk.Frame(rodape, style="Lateral.TFrame")
        botoes.pack(fill="x")
        ttk.Button(botoes, text="Minha conta", style="LateralConta.TButton",
                   command=lambda: self.abrir("Minha conta")).pack(side="left")
        ttk.Button(botoes, text="Sair", style="LateralConta.TButton",
                   command=self.sair).pack(side="left", padx=(6, 0))

        self.botoes_menu = {}
        for grupo, itens in menu:
            ttk.Label(lateral, text=grupo, style="Grupo.TLabel").pack(
                anchor="w", padx=22, pady=(10, 2))
            for nome, _construtor in itens:
                botao = ttk.Button(lateral, text=nome, style="Lateral.TButton",
                                   command=lambda n=nome: self.abrir(n))
                botao.pack(fill="x")
                self.botoes_menu[nome] = botao

    def abrir(self, nome):
        for item, botao in self.botoes_menu.items():
            botao.configure(style="LateralAtivo.TButton" if item == nome
                            else "Lateral.TButton")
        tela = self.telas[nome]
        tela.tkraise()
        tela.atualizar()

    def mostrar_status(self, texto, tipo="sucesso"):
        cores = {"sucesso": COR["sucesso"], "erro": COR["perigo"], "info": COR["suave"]}
        self.mensagem.configure(text=texto,
                                foreground=cores.get(tipo, COR["suave"]))
        if self._limpar_status is not None:
            self.after_cancel(self._limpar_status)
        self._limpar_status = self.after(
            6000, lambda: self.mensagem.configure(text="Pronto.",
                                                  foreground=COR["suave"]))

    def sair(self):
        if not messagebox.askyesno("Sair", "Deseja sair da sua conta?"):
            return
        try:
            sessao.sair()
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
        self.mostrar_login()

    def _fechar(self):
        db.fechar()
        self.destroy()


def main():
    try:
        db.conexao()  # testa a conexão antes de abrir a janela
    except db.ErroBanco as erro:
        raiz = tk.Tk()
        raiz.withdraw()
        messagebox.showerror("Expedições Turísticas", str(erro))
        raiz.destroy()
        return
    Aplicacao().mainloop()


if __name__ == "__main__":
    main()
