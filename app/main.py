"""
Expedições Turísticas - Sistema de planejamento de viagens
CSI602 - Banco de Dados I - UFOP

Execução:  python main.py   (dentro da pasta app/)
"""

import tkinter as tk
from tkinter import messagebox, ttk

import db
from telas.cadastros import (tela_agenda_passeios, tela_destinos, tela_destinos_viagem,
                             tela_passeios, tela_reservas, tela_viagens, tela_viajantes)
from telas.despesas import TelaDespesas
from telas.relatorios import TelaRelatorios
from telas.roteiro import TelaRoteiro


class Aplicacao(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Expedições Turísticas - Planejamento de Viagens")
        self.geometry("1150x720")
        self.minsize(950, 600)

        estilo = ttk.Style(self)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("Titulo.TLabel", font=("Segoe UI", 14, "bold"))
        estilo.configure("Destaque.TLabel", font=("Segoe UI", 10, "bold"))
        estilo.configure("Treeview", rowheight=24)

        self.abas = ttk.Notebook(self)
        self.abas.pack(fill="both", expand=True)

        telas = [
            ("Viagens", tela_viagens),
            ("Viajantes", tela_viajantes),
            ("Reservas", tela_reservas),
            ("Destinos", tela_destinos),
            ("Passeios", tela_passeios),
            ("Destinos da viagem", tela_destinos_viagem),
            ("Agenda de passeios", tela_agenda_passeios),
            ("Despesas", TelaDespesas),
            ("Roteiro diário", TelaRoteiro),
            ("Orçamento e relatórios", TelaRelatorios),
        ]
        for titulo, construtor in telas:
            self.abas.add(construtor(self.abas), text=titulo)

        # Recarrega listas e opções sempre que o usuário troca de aba
        self.abas.bind("<<NotebookTabChanged>>", self._ao_trocar_aba)
        self.after(50, lambda: self._ao_trocar_aba(None))  # carrega a 1ª aba

        config = db.ler_config()
        barra = ttk.Label(self, relief="sunken", anchor="w", padding=(6, 2),
                          text=f"Conectado a {config['dbname']} em "
                               f"{config['host']}:{config['port']} "
                               f"como {config['user']}")
        barra.pack(fill="x", side="bottom")

        self.protocol("WM_DELETE_WINDOW", self._fechar)

    def _ao_trocar_aba(self, _evento):
        tela = self.nametowidget(self.abas.select())
        tela.atualizar()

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
