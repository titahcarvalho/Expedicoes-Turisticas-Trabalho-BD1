"""
Expedições Turísticas - Sistema de planejamento de viagens
CSI602 - Banco de Dados I - UFOP

Execução:  python3 main.py   (dentro da pasta app/)
"""

import tkinter as tk
from tkinter import messagebox, ttk

import componentes
import db
import estilo
from estilo import COR
from telas.cadastros import (tela_agenda_passeios, tela_destinos, tela_destinos_viagem,
                             tela_passeios, tela_reservas, tela_viagens, tela_viajantes)
from telas.despesas import TelaDespesas
from telas.inicio import TelaInicio
from telas.relatorios import TelaRelatorios
from telas.roteiro import TelaRoteiro

# Menu lateral: (grupo, [(nome do item, construtor da tela), ...])
MENU = [
    ("VISÃO GERAL", [("Início", TelaInicio)]),
    ("PLANEJAMENTO", [("Viagens", tela_viagens),
                      ("Destinos da viagem", tela_destinos_viagem),
                      ("Agenda de passeios", tela_agenda_passeios),
                      ("Roteiro diário", TelaRoteiro)]),
    ("CADASTROS", [("Viajantes", tela_viajantes),
                   ("Reservas", tela_reservas),
                   ("Destinos", tela_destinos),
                   ("Passeios", tela_passeios)]),
    ("FINANCEIRO", [("Despesas", TelaDespesas),
                    ("Orçamento e relatórios", TelaRelatorios)]),
]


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
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._montar_menu()

        # ---- área das telas ----
        area = ttk.Frame(self)
        area.grid(row=0, column=1, sticky="nsew")
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)

        self.telas = {}
        for _grupo, itens in MENU:
            for nome, construtor in itens:
                tela = construtor(area)
                tela.grid(row=0, column=0, sticky="nsew")
                self.telas[nome] = tela

        # ---- barra de status ----
        status = ttk.Frame(self, style="Status.TFrame")
        status.grid(row=1, column=1, sticky="ew")
        tk.Frame(status, height=1, background=COR["borda"]).pack(fill="x", side="top")
        self.mensagem = ttk.Label(status, text="Pronto.", style="Status.TLabel")
        self.mensagem.pack(side="left")
        config = db.ler_config()
        ttk.Label(status, style="Status.TLabel",
                  text=f"PostgreSQL  ·  {config['dbname']} em "
                       f"{config['host']}:{config['port']}").pack(side="right")
        self._limpar_status = None
        componentes.registrar_status(self.mostrar_status)

        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.after(50, lambda: self.abrir("Início"))

    def _montar_menu(self):
        lateral = ttk.Frame(self, style="Lateral.TFrame", width=230)
        lateral.grid(row=0, column=0, rowspan=2, sticky="ns")
        lateral.pack_propagate(False)

        marca = ttk.Frame(lateral, style="Lateral.TFrame")
        marca.pack(anchor="w", padx=22, pady=(24, 0))
        tk.Frame(marca, width=10, height=26, background=COR["primaria"]).pack(
            side="left", padx=(0, 10))
        ttk.Label(marca, text="Expedições", style="Logo.TLabel").pack(side="left")
        ttk.Label(lateral, text="Turísticas  ·  planejamento de viagens",
                  style="LogoSub.TLabel").pack(anchor="w", padx=22, pady=(0, 18))

        self.botoes_menu = {}
        for grupo, itens in MENU:
            ttk.Label(lateral, text=grupo, style="Grupo.TLabel").pack(
                anchor="w", padx=22, pady=(14, 4))
            for nome, _construtor in itens:
                botao = ttk.Button(lateral, text=nome, style="Lateral.TButton",
                                   command=lambda n=nome: self.abrir(n))
                botao.pack(fill="x")
                self.botoes_menu[nome] = botao

        ttk.Label(lateral, text="CSI602 · Banco de Dados I · UFOP",
                  style="LogoSub.TLabel").pack(side="bottom", anchor="w",
                                               padx=22, pady=16)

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
