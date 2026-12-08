"""
Contas de usuário.

- tela_usuarios: o ADMIN cria logins, muda perfil, desativa e redefine senhas.
- TelaMinhaConta: cada pessoa vê os dados da conta, edita o próprio nome e
  troca a senha (a senha atual é conferida pelo banco com crypt).
"""

from tkinter import messagebox, ttk

import db
import sessao
from componentes import Campo, Formulario, TelaCadastro, avisar, cabecalho, card, formatar
from telas.cadastros import SQL_OPCOES_VIAJANTE

# ------------------------------------------------------------------
# Usuários (somente ADMIN)
# ------------------------------------------------------------------


def tela_usuarios(master):
    campos = [
        Campo("id_usuario", "Código", "inteiro", somente_leitura=True, largura=10),
        Campo("login", "Login", obrigatorio=True, largura=20),
        Campo("perfil", "Perfil", "lista", obrigatorio=True,
              opcoes=["VIAJANTE", "ADMIN"], largura=12),
        Campo("id_viajante", "Viajante", "fk", sql_opcoes=SQL_OPCOES_VIAJANTE, largura=30),
        Campo("ativo", "Ativo", "lista", obrigatorio=True, opcoes=["Sim", "Não"], largura=8),
        Campo("senha", "Senha (vazio = manter)", secreto=True, largura=20),
    ]
    return TelaCadastro(
        master, "Usuários", campos,
        descricao=("Logins do sistema. O ADMIN vê tudo; o VIAJANTE só as viagens em "
                   "que tem reserva. As senhas ficam guardadas como hash (bcrypt)."),
        chave=["id_usuario"],
        sql_listar="""
            SELECT id_usuario, login, perfil, viajante, ativo, ultimo_acesso, viagens
            FROM vw_usuarios
            WHERE login ILIKE %(busca)s OR viajante ILIKE %(busca)s
            ORDER BY perfil, login
        """,
        sql_buscar="""
            SELECT id_usuario, login, perfil, id_viajante,
                   CASE WHEN ativo THEN 'Sim' ELSE 'Não' END AS ativo,
                   NULL AS senha
            FROM usuario
            WHERE id_usuario = %(id_usuario)s
        """,
        sql_inserir="""
            INSERT INTO usuario (login, senha_hash, perfil, id_viajante, ativo)
            VALUES (lower(%(login)s), crypt(%(senha)s, gen_salt('bf')),
                    %(perfil)s, %(id_viajante)s, %(ativo)s = 'Sim')
        """,
        # crypt(NULL, ...) é NULL, então COALESCE mantém a senha atual
        sql_atualizar="""
            UPDATE usuario
               SET login = lower(%(login)s),
                   perfil = %(perfil)s,
                   id_viajante = %(id_viajante)s,
                   ativo = (%(ativo)s = 'Sim'),
                   senha_hash = COALESCE(crypt(%(senha)s, gen_salt('bf')), senha_hash)
             WHERE id_usuario = %(antigo_id_usuario)s
        """,
        sql_excluir="DELETE FROM usuario WHERE id_usuario = %(id_usuario)s",
        aviso_exclusao=("Excluir o login não apaga o viajante nem as viagens dele. "
                        "Continuar?"),
    )


# ------------------------------------------------------------------
# Minha conta (todos)
# ------------------------------------------------------------------

SQL_CONTA = """
    SELECT u.login, u.perfil, u.criado_em, u.ultimo_acesso,
           vj.nome, vj.tipo_documento,
           (SELECT COUNT(*) FROM reserva r WHERE r.id_viajante = u.id_viajante) AS viagens
    FROM usuario u
    LEFT JOIN viajante vj ON vj.id_viajante = u.id_viajante
    WHERE u.id_usuario = %(id_usuario)s
"""

SQL_ATUALIZAR_DADOS = """
    UPDATE viajante
       SET nome = %(nome)s, tipo_documento = %(tipo_documento)s
     WHERE id_viajante = %(id_viajante)s
"""

# Só troca se a senha atual conferir; RETURNING diz se alguma linha mudou
SQL_TROCAR_SENHA = """
    UPDATE usuario
       SET senha_hash = crypt(%(nova)s, gen_salt('bf'))
     WHERE id_usuario = %(id_usuario)s
       AND senha_hash = crypt(%(atual)s, senha_hash)
    RETURNING id_usuario
"""


class TelaMinhaConta(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=(28, 22))
        cabecalho(self, "Minha conta", "Seus dados de acesso e troca de senha.")

        cartao, conteudo = card(self, "Conta")
        cartao.pack(fill="x")
        self.info = ttk.Label(conteudo, text="", style="Card.TLabel", justify="left")
        self.info.pack(anchor="w")

        self.tem_viajante = sessao.usuario and sessao.usuario["id_viajante"] is not None
        if self.tem_viajante:
            cartao, conteudo = card(self, "Meus dados")
            cartao.pack(fill="x", pady=(14, 0))
            self.form_dados = Formulario(conteudo, [
                Campo("nome", "Nome", obrigatorio=True, largura=35),
                Campo("tipo_documento", "Tipo de documento", "lista",
                      opcoes=["Passaporte", "RG", "CNH", "Outro"], largura=15),
            ])
            self.form_dados.pack(fill="x")
            ttk.Button(conteudo, text="Salvar meus dados", style="Primario.TButton",
                       command=self.salvar_dados).pack(anchor="w", pady=(10, 0))

        cartao, conteudo = card(self, "Trocar senha")
        cartao.pack(fill="x", pady=(14, 0))
        self.form_senha = Formulario(conteudo, [
            Campo("atual", "Senha atual", obrigatorio=True, secreto=True, largura=20),
            Campo("nova", "Nova senha", obrigatorio=True, secreto=True, largura=20),
            Campo("confirmacao", "Confirme a nova senha", obrigatorio=True,
                  secreto=True, largura=20),
        ])
        self.form_senha.pack(fill="x")
        ttk.Button(conteudo, text="Trocar senha", style="Primario.TButton",
                   command=self.trocar_senha).pack(anchor="w", pady=(10, 0))

    def atualizar(self):
        try:
            colunas, linhas = db.consultar(SQL_CONTA, sessao.usuario)
        except db.ErroBanco as erro:
            messagebox.showerror("Erro", str(erro))
            return
        if not linhas:
            return
        d = dict(zip(colunas, linhas[0]))
        texto = (f"Login: {d['login']}     Perfil: {d['perfil']}\n"
                 f"Conta criada em {formatar(d['criado_em'])}     "
                 f"Último acesso: {formatar(d['ultimo_acesso']) or '-'}")
        if self.tem_viajante:
            texto += f"\nViagens em que você participa: {d['viagens']}"
            self.form_dados.preencher(d)
        self.info.configure(text=texto)
        self.form_senha.limpar()

    def salvar_dados(self):
        try:
            dados = self.form_dados.valores()
            dados["id_viajante"] = sessao.usuario["id_viajante"]
            db.executar(SQL_ATUALIZAR_DADOS, dados)
        except ValueError as erro:
            messagebox.showwarning("Atenção", str(erro))
            return
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        sessao.usuario["nome"] = dados["nome"]
        avisar("Seus dados foram salvos.")

    def trocar_senha(self):
        try:
            v = self.form_senha.valores()
        except ValueError as erro:
            messagebox.showwarning("Atenção", str(erro))
            return
        if len(v["nova"]) < sessao.SENHA_MINIMA:
            messagebox.showwarning(
                "Atenção", f"A nova senha precisa ter pelo menos {sessao.SENHA_MINIMA} caracteres.")
            return
        if v["nova"] != v["confirmacao"]:
            messagebox.showwarning("Atenção", "A confirmação não é igual à nova senha.")
            return
        try:
            alterou = db.executar(SQL_TROCAR_SENHA, {
                "id_usuario": sessao.usuario["id_usuario"],
                "atual": v["atual"], "nova": v["nova"]})
        except db.ErroBanco as erro:
            messagebox.showerror("Operação não permitida", str(erro))
            return
        if alterou is None:
            messagebox.showwarning("Atenção", "A senha atual está incorreta.")
            return
        self.form_senha.limpar()
        avisar("Senha alterada com sucesso.")
