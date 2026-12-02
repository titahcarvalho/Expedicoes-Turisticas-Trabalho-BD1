"""
RF07 - Roteiro diário da viagem (consulta à view vw_roteiro_diario).
"""

import tkinter as tk
from datetime import timedelta
from tkinter import messagebox, ttk

import db
from componentes import carregar_opcoes, formatar, id_da_opcao
from telas.cadastros import SQL_OPCOES_VIAGEM

DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

SQL_VIAGEM = """
    SELECT r.data_inicio, r.data_fim, r.dias, r.viajantes, r.destinos, r.passeios,
           o.orcamento, o.total_despesas, o.situacao
    FROM vw_resumo_viagem r
    JOIN vw_orcamento_viagem o ON o.id_viagem = r.id_viagem
    WHERE r.id_viagem = %(id_viagem)s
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


class TelaRoteiro(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=10)
        ttk.Label(self, text="Roteiro diário", style="Titulo.TLabel").pack(anchor="w")

        topo = ttk.Frame(self)
        topo.pack(fill="x", pady=6)
        ttk.Label(topo, text="Viagem:").pack(side="left")
        self.viagem = ttk.Combobox(topo, state="readonly", width=50)
        self.viagem.pack(side="left", padx=4)
        self.viagem.bind("<<ComboboxSelected>>", lambda _e: self.mostrar())

        self.resumo = ttk.Label(self, text="Selecione uma viagem.", justify="left")
        self.resumo.pack(anchor="w", pady=(0, 6))

        colunas = ("turno", "horario", "tipo", "descricao")
        self.arvore = ttk.Treeview(self, columns=colunas, show="tree headings")
        self.arvore.heading("#0", text="Dia")
        self.arvore.column("#0", width=230)
        for col, titulo, largura in (("turno", "Turno", 80), ("horario", "Horário", 80),
                                     ("tipo", "Tipo", 100), ("descricao", "Descrição", 420)):
            self.arvore.heading(col, text=titulo)
            self.arvore.column(col, width=largura, anchor="w")
        self.arvore.tag_configure("dia", font=("Segoe UI", 10, "bold"))
        self.arvore.tag_configure("vazio", foreground="gray")
        self.arvore.pack(fill="both", expand=True)

    def atualizar(self):
        try:
            atual = self.viagem.get()
            self.viagem.configure(values=carregar_opcoes(SQL_OPCOES_VIAGEM))
            if atual:
                self.viagem.set(atual)
                self.mostrar()
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))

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
        if not dados:  # a viagem pode ter sido excluída em outra aba
            self.viagem.set("")
            self.arvore.delete(*self.arvore.get_children())
            self.resumo.configure(text="Selecione uma viagem.")
            return

        (inicio, fim, dias, n_viajantes, n_destinos, n_passeios,
         orcamento, total, situacao) = dados[0]
        nomes = ", ".join(v[0] for v in viajantes) or "nenhum viajante"
        self.resumo.configure(text=(
            f"{formatar(inicio)} a {formatar(fim)}  ({dias} dias)   |   "
            f"{n_destinos} destino(s), {n_passeios} passeio(s)\n"
            f"Viajantes ({n_viajantes}): {nomes}\n"
            f"Orçamento: R$ {formatar(orcamento)}   Gasto: R$ {formatar(total)}"
            f"   ->  {situacao}"
        ))

        # Agrupa os eventos por dia
        por_dia = {}
        for dia, turno, horario, tipo, descricao in eventos:
            por_dia.setdefault(dia, []).append((turno, horario, tipo, descricao))

        self.arvore.delete(*self.arvore.get_children())
        dia = inicio
        numero = 1
        while dia <= fim:
            texto = f"Dia {numero} - {formatar(dia)} ({DIAS_SEMANA[dia.weekday()]})"
            no = self.arvore.insert("", tk.END, text=texto, open=True, tags=("dia",))
            itens = por_dia.get(dia, [])
            if not itens:
                self.arvore.insert(no, tk.END, values=("", "", "", "Dia livre"),
                                   tags=("vazio",))
            for turno, horario, tipo, descricao in itens:
                hora = horario.strftime("%H:%M") if horario else ""
                self.arvore.insert(no, tk.END, values=(turno, hora, tipo, descricao))
            dia += timedelta(days=1)
            numero += 1
