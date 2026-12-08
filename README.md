# Expedições Turísticas – Sistema de Planejamento e Gerenciamento de Viagens e Roteiros Turísticos

## Sobre o projeto

Este projeto está sendo desenvolvido para a disciplina de Banco de Dados I (CSI602), da Universidade Federal de Ouro Preto (UFOP).

O objetivo é desenvolver um sistema que permita aos viajantes planejar e gerenciar suas viagens de maneira organizada, reunindo informações sobre destinos turísticos, passeios, hospedagens, transportes, despesas e roteiros diários.

O sistema busca facilitar o acompanhamento do planejamento turístico, permitindo cadastrar e consultar informações relacionadas às viagens, além de acompanhar os gastos em relação ao orçamento planejado.

O desenvolvimento contempla a modelagem conceitual por meio do Diagrama Entidade-Relacionamento (DER), o mapeamento para o modelo relacional, a implementação do banco de dados e a construção de uma aplicação com interface gráfica.

**Desenvolvimento:** _(nomes completos e matrículas dos integrantes)_

## Funcionalidades (RF01 a RF07)

- **Gerenciamento de viagens:** cadastrar e consultar viagens, incluindo datas de início e término.
- **Gerenciamento de destinos:** cadastrar os destinos associados a cada viagem.
- **Gerenciamento de passeios:** registrar atividades turísticas, suas datas e horários.
- **Gerenciamento de hospedagens:** armazenar informações sobre hotéis, pousadas e outras acomodações.
- **Gerenciamento de transportes:** registrar deslocamentos, incluindo origem, destino, datas e horários.
- **Controle de despesas:** registrar gastos e acompanhar o orçamento planejado.
- **Organização de roteiros diários:** planejar as atividades previstas para cada dia da viagem.
- **Login de usuários (RF08):** cada pessoa entra com a própria conta. O **ADMIN** vê o sistema inteiro; o **VIAJANTE** vê e altera só as viagens de que participa.

## Tecnologias utilizadas

- **PostgreSQL:** sistema gerenciador de banco de dados relacional.
- **Python 3:** linguagem de programação utilizada no desenvolvimento da aplicação.
- **Tkinter:** biblioteca para construção da interface gráfica (já vem com o Python).
- **Psycopg2:** driver usado **apenas** para a conexão com o PostgreSQL. Não há ORM: todos os comandos SQL estão escritos à mão no código.
- **DBeaver:** ferramenta para administração e consulta ao banco de dados durante o desenvolvimento.
- **Visual Studio Code:** ambiente de desenvolvimento.
- **brModelo:** elaboração do DER (notação de Peter Chen) e do modelo lógico.
- **Git e GitHub:** controle de versões e hospedagem do código-fonte.

## Estrutura do repositório

```
expedicoes-turisticas/
├── app/                      Aplicação Python/Tkinter
│   ├── main.py               Login e janela principal (menu de cada perfil)
│   ├── db.py                 Conexão, execução de SQL e tradução de erros
│   ├── sessao.py             Login, criação de conta e usuário conectado
│   ├── componentes.py        Formulário, tabela e tela de cadastro reutilizáveis
│   ├── config.exemplo.ini    Modelo do arquivo de conexão
│   └── telas/
│       ├── cadastros.py      Viagens, viajantes, reservas, destinos, passeios, agenda
│       ├── despesas.py       Despesas + especializações (transporte/hospedagem)
│       ├── roteiro.py        Roteiro diário da viagem
│       ├── relatorios.py     Orçamento e consultas gerenciais
│       ├── login.py          Tela de login e de criação de conta
│       └── contas.py         Usuários (ADMIN) e Minha conta
├── sql/
│   ├── 00_Reset.sql          Apaga tudo (para recriar do zero)
│   ├── 01_Tabelas.sql        CREATE TABLE
│   ├── 02_Triggers.sql       Regras de negócio (RN05, RN06, RN07...)
│   ├── 03_Views.sql          Views de orçamento, resumo e roteiro
│   ├── 04_Dados.sql          Povoamento inicial
│   ├── 05_Consultas.sql      Consultas de conferência
│   └── 06_Usuarios.sql       Login, perfis e controle de acesso (RN08 a RN11)
├── modelagem/                DER (Chen) e modelo lógico (brModelo)
├── documentacao/             Requisitos, modelo conceitual e relacional
├── requirements.txt
└── README.md
```

## Como executar

### 1. Criar o banco

No DBeaver (ou no `psql`), crie um banco chamado `expedicoes` e execute os scripts **nesta ordem**:

```
sql/01_Tabelas.sql
sql/02_Triggers.sql
sql/03_Views.sql
sql/04_Dados.sql
sql/06_Usuarios.sql
```

O `06_Usuarios.sql` usa a extensão `pgcrypto`, que já vem com o PostgreSQL no Debian/Ubuntu e no instalador do Windows.

Para recomeçar do zero, execute antes o `sql/00_Reset.sql`.

Pelo terminal:

```bash
createdb -U postgres expedicoes
for f in 01_Tabelas 02_Triggers 03_Views 04_Dados 06_Usuarios; do psql -U postgres -d expedicoes -f sql/$f.sql; done
```

### 2. Configurar a conexão

Copie `app/config.exemplo.ini` para `app/config.ini` e coloque a sua senha do PostgreSQL.

### 3. Instalar o driver e abrir a aplicação

```bash
pip install -r requirements.txt
cd app
python main.py
```

> No Linux pode ser necessário instalar o Tkinter: `sudo apt install python3-tk`.

### 4. Entrar no sistema

| Login | Senha | Perfil | O que vê |
|---|---|---|---|
| `admin` | `admin123` | ADMIN | Todas as viagens, cadastros, usuários e relatórios |
| `eduardo` | `123456` | VIAJANTE | Só Cidades Históricas e Tiradentes |
| `angelica` | `123456` | VIAJANTE | Só Manaus e Jalapão |

Todos os viajantes de exemplo têm login (nome em minúsculas, sem acento) e senha `123456`. Na tela de login, **Criar conta** cadastra um viajante novo.

## Telas da aplicação

O ADMIN vê todas as telas abaixo. O VIAJANTE vê Início, Viagens, Participantes, Destinos da viagem, Agenda de passeios, Roteiro diário, Despesas e o catálogo de Destinos e Passeios, sempre limitados às viagens dele.

| Aba | O que faz |
|---|---|
| Login / Criar conta | Entrada no sistema; a senha é conferida pelo banco (`crypt`/pgcrypto) |
| Usuários (ADMIN) | Cria logins, muda perfil, desativa contas e redefine senhas |
| Minha conta | Dados da conta, edição do próprio nome e troca de senha |
| Viagens | Cadastro de viagens, com total gasto e situação do orçamento |
| Viajantes / Reservas | Cadastro de viajantes e vínculo com as viagens |
| Destinos / Passeios | Catálogo de destinos e dos passeios de cada destino |
| Destinos da viagem | Quais destinos cada viagem visita e em quais datas |
| Agenda de passeios | Passeios marcados por dia e turno |
| Despesas | Despesas gerais, transportes e hospedagens, com resumo do orçamento |
| Roteiro diário | Linha do tempo dia a dia (view `vw_roteiro_diario`) |
| Orçamento e relatórios | Consultas prontas, exibindo o SQL executado e o resultado |

Quando uma operação viola uma regra de negócio, a mensagem da trigger ou da restrição do banco é exibida ao usuário (ex.: "RN05: Hospedagem fora do período da viagem").

## Etapas do desenvolvimento

- [x] Definição do tema e escopo do projeto.
- [x] Levantamento dos requisitos funcionais.
- [x] Definição das regras de negócio.
- [x] Elaboração da primeira versão do DER (desenho manual).
- [x] Finalização da versão digital do DER.
- [x] Mapeamento do modelo conceitual para o modelo relacional.
- [x] Criação das tabelas no PostgreSQL.
- [x] Inserção de dados para testes.
- [x] Desenvolvimento da interface gráfica com Python e Tkinter.
- [x] Integração da aplicação com o banco de dados.
- [ ] Testes e validação das funcionalidades.
- [ ] Preparação da apresentação final (vídeo de até 10 minutos).

## Documentação

- [Requisitos funcionais e regras de negócio](documentacao/requisitos.md)
- [Modelo conceitual do banco de dados](documentacao/modelo_conceitual.md)
- [Modelo relacional e mapeamento](documentacao/modelo_relacional.md)
