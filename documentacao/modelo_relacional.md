# Modelo relacional (Etapa 3 – mapeamento ER → Relacional)

Notação: `PK` = chave primária, `FK → TABELA` = chave estrangeira.

```
VIAJANTE     (id_viajante PK, nome, tipo_documento)

VIAGEM       (id_viagem PK, nome, data_inicio, data_fim, orcamento)

RESERVA      (id_viajante PK FK → VIAJANTE,
              id_viagem   PK FK → VIAGEM)

DESTINOS     (id_destino PK, cidade, estado, pais)

PASSEIOS     (id_passeio PK, nome, descricao,
              id_destino FK → DESTINOS)

DESTINO_VIA  (id_viagem  PK FK → VIAGEM,
              id_destino PK FK → DESTINOS,
              data_inicio, data_fim)

PASSEIO_VIAJ (id_viagem  PK FK → VIAGEM,
              id_passeio PK FK → PASSEIOS,
              data_inicio, data_fim, turno)
              UNIQUE (id_viagem, data_inicio, turno)

DESPESAS     (id_despesas PK, nome, valor,
              id_viagem FK → VIAGEM)

TRANSPORTE   (id_despesas PK FK → DESPESAS,
              tipo, data_hora_partida, data_hora_chegada,
              loc_origem, loc_destino, nome_empresa)

HOSPEDAGEM   (id_despesas PK FK → DESPESAS,
              nome_local, tipo, data_entrada, data_saida,
              id_destino FK → DESTINOS)
```

## Regras de mapeamento aplicadas

| Elemento do DER | Regra | Resultado |
|---|---|---|
| Entidades fortes (Viajante, Viagem, Destinos, Passeios, Despesas) | Cada entidade vira uma tabela; o identificador vira PK | 5 tabelas |
| RESERVA (Viajante N:N Viagem) | Relacionamento N:N vira tabela com as duas PKs | `reserva` com PK composta |
| DESTINO_VIAJ (Viagem N:N Destinos) com atributos | Tabela própria; atributos do relacionamento ficam nela | `destino_via` (data_inicio, data_fim) |
| PASSEIO_VIAJ (Viagem N:N Passeios) com atributos | Tabela própria com atributos | `passeio_viaj` (datas e turno) |
| POSSUI (Destinos 1:N Passeios) | FK do lado N | `passeios.id_destino` |
| POSSUI (Viagem 1:N Despesas) | FK do lado N | `despesas.id_viagem` |
| POSSUI (Destinos 1:N Hospedagem) | FK do lado N | `hospedagem.id_destino` |
| Especialização parcial de Despesas (Transporte, Hospedagem) | Uma tabela por subclasse com a PK da superclasse (opção 8A do Elmasri) | `transporte` e `hospedagem` com `id_despesas` como PK e FK |

## Onde cada regra de negócio é garantida

| Regra | Implementação |
|---|---|
| RN01 – término ≥ início da viagem | `CHECK chk_periodo_viagem` |
| RN02 – viagens e seus destinos | tabela `destino_via` + relatório "Viagens sem destino" |
| RN03 – um passeio por dia/turno na viagem | `UNIQUE uq_passeio_data_turno` |
| RN04 – controle do orçamento | view `vw_orcamento_viagem` |
| RN05 – hospedagem, transporte e destinos dentro do período da viagem | triggers `trg_validar_periodo_*`, `trg_validar_alteracao_periodo_viagem`, `trg_validar_viagem_despesa` |
| RN06 – hospedagem e passeio só em destinos da viagem | triggers `trg_validar_destino_*`, `trg_proteger_destino_viagem`, `trg_proteger_passeio_destino` |
| RN07 – passeios dentro do período da viagem | trigger `trg_validar_periodo_passeio` |
| Especialização disjunta (despesa não é transporte e hospedagem ao mesmo tempo) | trigger `trg_especializacao_*` |
| Datas de transporte/hospedagem coerentes | `CHECK chk_periodo_transporte`, `chk_periodo_hospedagem` |

## Normalização

Todas as tabelas estão na **3FN/BCNF**: todos os atributos são atômicos (1FN), nas
tabelas com chave composta (`reserva`, `destino_via`, `passeio_viaj`) os atributos
dependem da chave inteira (2FN), e não há dependência transitiva entre atributos
não-chave (3FN). Em `passeio_viaj` existe a chave candidata
`(id_viagem, data_inicio, turno)`, garantida por `UNIQUE`; como ela também é chave,
a tabela continua em BCNF.
