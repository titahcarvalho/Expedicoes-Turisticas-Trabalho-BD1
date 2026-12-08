"""
Painel inicial. O ADMIN vê todas as viagens; o VIAJANTE vê só as dele,
porque todas as consultas filtram com pode_acessar_viagem(id_viagem).
"""

import tkinter as tk
from tkinter import messagebox, ttk

import db
import sessao
from componentes import Tabela, cabecalho, card, moeda
from estilo import COR, estilo_barra

SQL_INDICADORES = """
    SELECT (SELECT COUNT(*) FROM viagem
             WHERE pode_acessar_viagem(id_viagem))            AS viagens,
           (SELECT COUNT(*) FROM viajante vj
             WHERE usuario_atual_viajante() IS NULL
                OR EXISTS (SELECT 1 FROM reserva r
                            WHERE r.id_viajante = vj.id_viajante
                              AND pode_acessar_viagem(r.id_viagem))) AS viajantes,
           (SELECT COUNT(*) FROM destinos)                     AS destinos,
           (SELECT COUNT(*) FROM passeio_viaj
             WHERE pode_acessar_viagem(id_viagem))            AS passeios,
           (SELECT COALESCE(SUM(valor), 0) FROM despesas
             WHERE pode_acessar_viagem(id_viagem))            AS total_despesas,
           (SELECT COALESCE(SUM(orcamento), 0) FROM viagem
             WHERE pode_acessar_viagem(id_viagem))            AS total_orcamento
"""

SQL_ORCAMENTOS = """
    SELECT viagem, orcamento, total_despesas, percentual_usado, situacao
    FROM vw_orcamento_viagem
    WHERE pode_acessar_viagem(id_viagem)
    ORDER BY percentual_usado DESC NULLS LAST
"""

SQL_PENDENCIAS = """
    SELECT 'Orçamento excedido' AS alerta, viagem
    FROM vw_orcamento_viagem
    WHERE situacao = 'Orçamento excedido'
      AND pode_acessar_viagem(id_viagem)
    UNION ALL
    SELECT 'Sem destino cadastrado', v.nome
    FROM viagem v
    WHERE NOT EXISTS (SELECT 1 FROM destino_via dv WHERE dv.id_viagem = v.id_viagem)
      AND pode_acessar_viagem(v.id_viagem)
    UNION ALL
    SELECT 'Sem viajantes', v.nome
    FROM viagem v
    WHERE NOT EXISTS (SELECT 1 FROM reserva r WHERE r.id_viagem = v.id_viagem)
      AND pode_acessar_viagem(v.id_viagem)
    UNION ALL
    SELECT 'Sem hospedagem', v.nome
    FROM viagem v
    WHERE v.data_fim > v.data_inicio
      AND pode_acessar_viagem(v.id_viagem)
      AND NOT EXISTS (SELECT 1
                      FROM despesas d
                      JOIN hospedagem h ON h.id_despesas = d.id_despesas
                      WHERE d.id_viagem = v.id_viagem)
"""

SQL_PROXIMAS = """
    SELECT viagem, data_inicio AS inicio, data_fim AS fim, dias,
           viajantes, destinos, passeios
    FROM vw_resumo_viagem
    WHERE data_fim >= CURRENT_DATE
      AND pode_acessar_viagem(id_viagem)
    ORDER BY data_inicio
    LIMIT 6
"""

MAX_BARRAS = 5


class TelaInicio(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=(28, 22))
        self.admin = sessao.eh_admin()
        if self.admin:
            cabecalho(self, "Visão geral", "Resumo do planejamento de todas as viagens.")
        else:
            primeiro_nome = sessao.nome().split()[0] if sessao.nome() else ""
            cabecalho(self, f"Olá, {primeiro_nome}",
                      "Resumo das suas viagens: orçamento, pendências e próximas saídas.")

        corpo = ttk.Frame(self)
        corpo.pack(fill="both", expand=True)
        for col in range(4):
            corpo.columnconfigure(col, weight=1, uniform="kpi")
        corpo.rowconfigure(2, weight=1)

        # ---- indicadores ----
        self.indicadores = {}
        definicoes = [
            ("viagens", "VIAGENS PLANEJADAS" if self.admin else "MINHAS VIAGENS",
             COR["primaria"]),
            ("viajantes", "VIAJANTES" if self.admin else "COMPANHEIROS DE VIAGEM",
             "#2563EB"),
            ("destinos", "DESTINOS", "#7C3AED"),
            ("total_despesas", "TOTAL EM DESPESAS", COR["alerta"]),
        ]
        for col, (chave, titulo, cor) in enumerate(definicoes):
            cartao, conteudo = card(corpo, padding=(18, 14))
            cartao.grid(row=0, column=col, sticky="nsew",
                        padx=(0 if col == 0 else 7, 0 if col == 3 else 7))
            tk.Frame(conteudo, height=3, width=40, background=cor).pack(anchor="w")
            ttk.Label(conteudo, text=titulo, style="CardSuave.TLabel").pack(
                anchor="w", pady=(8, 0))
            valor = ttk.Label(conteudo, text="-", style="Valor.TLabel")
            valor.pack(anchor="w")
            detalhe = ttk.Label(conteudo, text="", style="CardSuave.TLabel")
            detalhe.pack(anchor="w")
            self.indicadores[chave] = (valor, detalhe)

        # ---- orçamento por viagem ----
        cartao, self.area_orcamento = card(corpo, "Orçamento por viagem")
        cartao.grid(row=1, column=0, columnspan=2, sticky="nsew",
                    pady=14, padx=(0, 7))
        self.lista_orcamento = ttk.Frame(self.area_orcamento, style="Interno.TFrame")
        self.lista_orcamento.pack(fill="both", expand=True)

        # ---- pendências ----
        cartao, self.area_pendencias = card(corpo, "Pendências do planejamento")
        cartao.grid(row=1, column=2, columnspan=2, sticky="nsew",
                    pady=14, padx=(7, 0))
        self.lista_pendencias = ttk.Frame(self.area_pendencias, style="Interno.TFrame")
        self.lista_pendencias.pack(fill="both", expand=True)

        # ---- próximas viagens ----
        cartao, conteudo = card(corpo, "Próximas viagens")
        cartao.grid(row=2, column=0, columnspan=4, sticky="nsew")
        self.tabela = Tabela(conteudo, altura=4)
        self.tabela.pack(fill="both", expand=True)

    # --------------------------------------------------------------
    def atualizar(self):
        try:
            colunas, linhas = db.consultar(SQL_INDICADORES)
            _, orcamentos = db.consultar(SQL_ORCAMENTOS)
            _, pendencias = db.consultar(SQL_PENDENCIAS)
            col_prox, proximas = db.consultar(SQL_PROXIMAS)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return

        dados = dict(zip(colunas, linhas[0]))
        self._indicador("viagens", dados["viagens"], f"{dados['passeios']} passeios agendados")
        if self.admin:
            self._indicador("viajantes", dados["viajantes"], "cadastrados")
        else:  # não conta a própria pessoa
            self._indicador("viajantes", max(dados["viajantes"] - 1, 0),
                            "nas suas viagens")
        self._indicador("destinos", dados["destinos"], "no catálogo")
        self._indicador("total_despesas", moeda(dados["total_despesas"]),
                        f"de {moeda(dados['total_orcamento'])} orçados")

        self._mostrar_orcamentos(orcamentos)
        self._mostrar_pendencias(pendencias)
        self.tabela.mostrar(col_prox, proximas)

    def _indicador(self, chave, valor, detalhe):
        rotulo_valor, rotulo_detalhe = self.indicadores[chave]
        rotulo_valor.configure(text=str(valor))
        rotulo_detalhe.configure(text=detalhe)

    def _mostrar_orcamentos(self, linhas):
        for filho in self.lista_orcamento.winfo_children():
            filho.destroy()
        if not linhas:
            ttk.Label(self.lista_orcamento, text="Nenhuma viagem cadastrada.",
                      style="CardSuave.TLabel").pack(anchor="w")
            return

        for viagem, orcamento, total, percentual, situacao in linhas[:MAX_BARRAS]:
            linha = ttk.Frame(self.lista_orcamento, style="Interno.TFrame")
            linha.pack(fill="x", pady=(0, 10))
            ttk.Label(linha, text=viagem, style="CardNegrito.TLabel").grid(
                row=0, column=0, sticky="w")

            if orcamento is None or percentual is None:
                texto = f"{moeda(total)}  ·  sem orçamento"
            else:
                texto = (f"{float(percentual):.0f}%  ·  {moeda(total)} "
                         f"de {moeda(orcamento)}")
            info = ttk.Label(linha, text=texto, style="CardSuave.TLabel")
            if situacao == "Orçamento excedido":
                info.configure(foreground=COR["perigo"])
            info.grid(row=0, column=1, sticky="e")

            barra = ttk.Progressbar(linha, maximum=100,
                                    value=min(float(percentual or 0), 100),
                                    style=estilo_barra(percentual))
            barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
            linha.columnconfigure(0, weight=1)

        restantes = len(linhas) - MAX_BARRAS
        if restantes > 0:
            ttk.Label(self.lista_orcamento,
                      text=(f"+ {restantes} viagem(ns) em Orçamento e relatórios"
                            if self.admin else f"+ {restantes} viagem(ns) em Despesas"),
                      style="CardSuave.TLabel").pack(anchor="w")

    def _mostrar_pendencias(self, linhas):
        for filho in self.lista_pendencias.winfo_children():
            filho.destroy()
        if not linhas:
            ttk.Label(self.lista_pendencias, text="Nenhuma pendência. Tudo planejado!",
                      style="Card.TLabel", foreground=COR["sucesso"]).pack(anchor="w")
            return

        for alerta, viagem in linhas:
            cor = COR["perigo"] if alerta == "Orçamento excedido" else COR["alerta"]
            linha = ttk.Frame(self.lista_pendencias, style="Interno.TFrame")
            linha.pack(fill="x", pady=3)
            tk.Frame(linha, width=8, height=8, background=cor).pack(side="left")
            ttk.Label(linha, text=viagem, style="CardNegrito.TLabel").pack(
                side="left", padx=(6, 6))
            ttk.Label(linha, text=alerta, style="CardSuave.TLabel").pack(side="left")
