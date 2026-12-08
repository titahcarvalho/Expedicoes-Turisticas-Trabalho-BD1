"""
Tema visual da aplicação (cores, fontes e estilos do ttk).
Tudo é feito com o próprio Tkinter/ttk, sem bibliotecas extras.
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

COR = {
    "fundo": "#F3F5F9",
    "card": "#FFFFFF",
    "borda": "#DDE3EC",
    "texto": "#1F2937",
    "suave": "#6B7280",
    "primaria": "#0F766E",
    "primaria_hover": "#115E59",
    "primaria_clara": "#E6F4F2",
    "lateral": "#12343B",
    "lateral_hover": "#1C4A52",
    "lateral_texto": "#CFE3E1",
    "lateral_grupo": "#7FA8A4",
    "perigo": "#DC2626",
    "perigo_claro": "#FEF2F2",
    "sucesso": "#16A34A",
    "alerta": "#D97706",
    "zebra": "#F8FAFC",
    "selecao": "#CCEDE8",
    "cabecalho_tabela": "#EEF2F6",
    "codigo_fundo": "#0F172A",
    "codigo_texto": "#E2E8F0",
}

# Preenchido por aplicar(), pois depende das fontes instaladas no sistema
FONTE = {}


def _escolher_familia(raiz, opcoes):
    disponiveis = set(tkfont.families(raiz))
    for nome in opcoes:
        if nome in disponiveis:
            return nome
    return opcoes[-1]


def aplicar(raiz):
    familia = _escolher_familia(
        raiz, ["Inter", "Segoe UI", "Ubuntu", "Cantarell", "Noto Sans",
               "DejaVu Sans", "Helvetica"])
    mono = _escolher_familia(
        raiz, ["JetBrains Mono", "Cascadia Mono", "Consolas", "Ubuntu Mono",
               "DejaVu Sans Mono", "Courier"])

    FONTE.update({
        "normal": (familia, 10),
        "negrito": (familia, 10, "bold"),
        "pequena": (familia, 9),
        "secao": (familia, 9, "bold"),
        "titulo": (familia, 18, "bold"),
        "subtitulo": (familia, 10),
        "valor": (familia, 22, "bold"),
        "logo": (familia, 15, "bold"),
        "mono": (mono, 10),
    })

    for nome in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(nome).configure(family=familia, size=10)

    raiz.configure(background=COR["fundo"])
    raiz.option_add("*TCombobox*Listbox.font", FONTE["normal"])
    raiz.option_add("*TCombobox*Listbox.selectBackground", COR["selecao"])
    raiz.option_add("*TCombobox*Listbox.selectForeground", COR["texto"])

    s = ttk.Style(raiz)
    s.theme_use("clam")

    # ---------- base ----------
    s.configure(".", background=COR["fundo"], foreground=COR["texto"],
                font=FONTE["normal"], bordercolor=COR["borda"],
                lightcolor=COR["card"], darkcolor=COR["borda"],
                troughcolor=COR["fundo"], focuscolor=COR["primaria"])

    # ---------- molduras ----------
    s.configure("TFrame", background=COR["fundo"])
    s.configure("Card.TFrame", background=COR["card"], relief="solid",
                borderwidth=1, bordercolor=COR["borda"],
                lightcolor=COR["borda"], darkcolor=COR["borda"])
    s.configure("Interno.TFrame", background=COR["card"])
    s.configure("Lateral.TFrame", background=COR["lateral"])
    s.configure("Status.TFrame", background=COR["card"])

    # ---------- textos ----------
    s.configure("TLabel", background=COR["fundo"])
    s.configure("Titulo.TLabel", background=COR["fundo"], font=FONTE["titulo"])
    s.configure("Subtitulo.TLabel", background=COR["fundo"],
                foreground=COR["suave"], font=FONTE["subtitulo"])
    s.configure("Card.TLabel", background=COR["card"])
    s.configure("CardSuave.TLabel", background=COR["card"],
                foreground=COR["suave"], font=FONTE["pequena"])
    s.configure("CardNegrito.TLabel", background=COR["card"], font=FONTE["negrito"])
    s.configure("Secao.TLabel", background=COR["card"],
                foreground=COR["primaria"], font=FONTE["secao"])
    s.configure("Campo.TLabel", background=COR["card"],
                foreground=COR["suave"], font=FONTE["pequena"])
    s.configure("Valor.TLabel", background=COR["card"], font=FONTE["valor"])
    s.configure("Modo.TLabel", background=COR["primaria_clara"],
                foreground=COR["primaria"], font=FONTE["secao"], padding=(8, 3))
    s.configure("Logo.TLabel", background=COR["lateral"], foreground="white",
                font=FONTE["logo"])
    s.configure("LogoSub.TLabel", background=COR["lateral"],
                foreground=COR["lateral_grupo"], font=FONTE["pequena"])
    s.configure("Grupo.TLabel", background=COR["lateral"],
                foreground=COR["lateral_grupo"], font=FONTE["secao"])
    s.configure("Status.TLabel", background=COR["card"],
                foreground=COR["suave"], font=FONTE["pequena"], padding=(12, 5))

    # ---------- botões ----------
    s.configure("TButton", background=COR["card"], foreground=COR["texto"],
                bordercolor=COR["borda"], lightcolor=COR["card"],
                darkcolor=COR["card"], padding=(14, 6), focuscolor=COR["card"])
    s.map("TButton",
          background=[("pressed", COR["borda"]), ("active", COR["cabecalho_tabela"])])

    s.configure("Primario.TButton", background=COR["primaria"], foreground="white",
                bordercolor=COR["primaria"], lightcolor=COR["primaria"],
                darkcolor=COR["primaria"], font=FONTE["negrito"],
                focuscolor=COR["primaria"])
    s.map("Primario.TButton",
          background=[("pressed", COR["primaria_hover"]),
                      ("active", COR["primaria_hover"])],
          lightcolor=[("active", COR["primaria_hover"])],
          darkcolor=[("active", COR["primaria_hover"])])

    s.configure("Perigo.TButton", background=COR["card"], foreground=COR["perigo"],
                bordercolor=COR["perigo"], lightcolor=COR["card"],
                darkcolor=COR["card"], focuscolor=COR["card"])
    s.map("Perigo.TButton",
          background=[("pressed", COR["perigo_claro"]), ("active", COR["perigo_claro"])])

    for nome, fundo, texto in (("Lateral.TButton", COR["lateral"], COR["lateral_texto"]),
                               ("LateralAtivo.TButton", COR["primaria"], "white")):
        s.configure(nome, background=fundo, foreground=texto, bordercolor=fundo,
                    lightcolor=fundo, darkcolor=fundo, focuscolor=fundo,
                    borderwidth=0, anchor="w", padding=(22, 8), font=FONTE["normal"])
    s.map("Lateral.TButton",
          background=[("active", COR["lateral_hover"])],
          lightcolor=[("active", COR["lateral_hover"])],
          darkcolor=[("active", COR["lateral_hover"])],
          bordercolor=[("active", COR["lateral_hover"])],
          foreground=[("active", "white")])
    s.map("LateralAtivo.TButton",
          background=[("active", COR["primaria"])],
          lightcolor=[("active", COR["primaria"])],
          darkcolor=[("active", COR["primaria"])],
          bordercolor=[("active", COR["primaria"])])

    # ---------- login e usuário conectado ----------
    s.configure("Login.TFrame", background=COR["lateral"])
    s.configure("LoginMarca.TLabel", background=COR["lateral"], foreground="white",
                font=FONTE["titulo"])
    s.configure("LoginSub.TLabel", background=COR["lateral"],
                foreground=COR["lateral_texto"], font=FONTE["subtitulo"])
    s.configure("LoginTitulo.TLabel", background=COR["card"], font=FONTE["logo"])
    s.configure("Erro.TLabel", background=COR["card"], foreground=COR["perigo"],
                font=FONTE["negrito"])
    s.configure("Link.TButton", background=COR["card"], foreground=COR["primaria"],
                bordercolor=COR["card"], lightcolor=COR["card"], darkcolor=COR["card"],
                focuscolor=COR["card"], padding=(4, 4), font=FONTE["negrito"])
    s.map("Link.TButton", background=[("active", COR["primaria_clara"])])
    s.configure("LateralNome.TLabel", background=COR["lateral"], foreground="white",
                font=FONTE["negrito"])
    s.configure("LateralPerfil.TLabel", background=COR["lateral"],
                foreground=COR["lateral_grupo"], font=FONTE["secao"])
    s.configure("LateralConta.TButton", background=COR["lateral_hover"],
                foreground=COR["lateral_texto"], bordercolor=COR["lateral_hover"],
                lightcolor=COR["lateral_hover"], darkcolor=COR["lateral_hover"],
                focuscolor=COR["lateral_hover"], padding=(10, 4), font=FONTE["pequena"])
    s.map("LateralConta.TButton",
          background=[("active", COR["primaria"])],
          lightcolor=[("active", COR["primaria"])],
          darkcolor=[("active", COR["primaria"])],
          foreground=[("active", "white")])

    # ---------- campos ----------
    s.configure("TEntry", fieldbackground=COR["card"], bordercolor=COR["borda"],
                lightcolor=COR["card"], darkcolor=COR["card"], padding=5,
                insertcolor=COR["texto"])
    s.map("TEntry",
          bordercolor=[("focus", COR["primaria"])],
          lightcolor=[("focus", COR["primaria"])],
          fieldbackground=[("disabled", COR["cabecalho_tabela"])],
          foreground=[("disabled", COR["suave"])])

    s.configure("TCombobox", fieldbackground=COR["card"], background=COR["card"],
                bordercolor=COR["borda"], lightcolor=COR["card"],
                darkcolor=COR["card"], arrowcolor=COR["primaria"], padding=4)
    s.map("TCombobox",
          fieldbackground=[("readonly", COR["card"]),
                           ("disabled", COR["cabecalho_tabela"])],
          selectbackground=[("readonly", COR["card"])],
          selectforeground=[("readonly", COR["texto"])],
          bordercolor=[("focus", COR["primaria"])],
          background=[("active", COR["card"])])

    s.configure("Card.TRadiobutton", background=COR["card"],
                indicatorbackground=COR["card"],
                indicatorforeground=COR["primaria"])
    s.map("Card.TRadiobutton", background=[("active", COR["card"])])

    # ---------- tabelas ----------
    s.configure("Treeview", background=COR["card"], fieldbackground=COR["card"],
                foreground=COR["texto"], rowheight=30, bordercolor=COR["borda"],
                lightcolor=COR["card"], darkcolor=COR["card"])
    s.map("Treeview",
          background=[("selected", COR["selecao"])],
          foreground=[("selected", COR["texto"])])
    s.configure("Treeview.Heading", background=COR["cabecalho_tabela"],
                foreground=COR["suave"], font=FONTE["secao"], relief="flat",
                padding=(8, 6), bordercolor=COR["borda"],
                lightcolor=COR["cabecalho_tabela"], darkcolor=COR["borda"])
    s.map("Treeview.Heading", background=[("active", COR["borda"])])

    for orientacao in ("Vertical", "Horizontal"):
        s.configure(f"{orientacao}.TScrollbar", background=COR["borda"],
                    troughcolor=COR["card"], bordercolor=COR["card"],
                    lightcolor=COR["borda"], darkcolor=COR["borda"],
                    arrowcolor=COR["suave"])

    # ---------- barras de orçamento ----------
    for nome, cor in (("Verde", COR["sucesso"]), ("Amarelo", COR["alerta"]),
                      ("Vermelho", COR["perigo"])):
        s.configure(f"{nome}.Horizontal.TProgressbar", background=cor,
                    troughcolor=COR["cabecalho_tabela"], bordercolor=COR["card"],
                    lightcolor=cor, darkcolor=cor, thickness=10)


def estilo_barra(percentual):
    """Escolhe a cor da barra de orçamento pelo percentual já gasto."""
    if percentual is None:
        return "Verde.Horizontal.TProgressbar"
    if percentual > 100:
        return "Vermelho.Horizontal.TProgressbar"
    if percentual >= 80:
        return "Amarelo.Horizontal.TProgressbar"
    return "Verde.Horizontal.TProgressbar"


def caixa_codigo(master, altura=8):
    """Caixa de texto escura para exibir comandos SQL."""
    return tk.Text(master, height=altura, font=FONTE["mono"], relief="flat",
                   background=COR["codigo_fundo"], foreground=COR["codigo_texto"],
                   insertbackground=COR["codigo_texto"], padx=12, pady=10,
                   borderwidth=0, highlightthickness=0, wrap="none")
