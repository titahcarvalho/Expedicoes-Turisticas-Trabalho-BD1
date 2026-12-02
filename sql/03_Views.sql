-- ==========================================
-- PROJETO: EXPEDIÇÕES TURÍSTICAS
-- ARQUIVO: 03_Views.sql
-- Visões usadas pela aplicação
-- ==========================================


-- ==========================================
-- RN04: Controle de orçamento por viagem
-- ==========================================

CREATE OR REPLACE VIEW vw_orcamento_viagem AS
SELECT
    v.id_viagem,
    v.nome                                  AS viagem,
    v.orcamento,
    COALESCE(SUM(d.valor), 0)               AS total_despesas,
    v.orcamento - COALESCE(SUM(d.valor), 0) AS saldo,
    CASE
        WHEN v.orcamento IS NULL OR v.orcamento = 0 THEN NULL
        ELSE ROUND(COALESCE(SUM(d.valor), 0) * 100 / v.orcamento, 1)
    END                                     AS percentual_usado,
    CASE
        WHEN v.orcamento IS NULL THEN 'Sem orçamento'
        WHEN COALESCE(SUM(d.valor), 0) > v.orcamento THEN 'Orçamento excedido'
        ELSE 'Dentro do orçamento'
    END                                     AS situacao
FROM viagem v
LEFT JOIN despesas d ON d.id_viagem = v.id_viagem
GROUP BY v.id_viagem, v.nome, v.orcamento;


-- ==========================================
-- Despesas com a categoria da especialização
-- ==========================================

CREATE OR REPLACE VIEW vw_despesas_detalhadas AS
SELECT
    d.id_despesas,
    d.id_viagem,
    v.nome AS viagem,
    d.nome AS despesa,
    d.valor,
    CASE
        WHEN t.id_despesas IS NOT NULL THEN 'Transporte'
        WHEN h.id_despesas IS NOT NULL THEN 'Hospedagem'
        ELSE 'Outra'
    END AS categoria
FROM despesas d
JOIN viagem v          ON v.id_viagem = d.id_viagem
LEFT JOIN transporte t ON t.id_despesas = d.id_despesas
LEFT JOIN hospedagem h ON h.id_despesas = d.id_despesas;


-- ==========================================
-- Resumo de cada viagem
-- ==========================================

CREATE OR REPLACE VIEW vw_resumo_viagem AS
SELECT
    v.id_viagem,
    v.nome AS viagem,
    v.data_inicio,
    v.data_fim,
    (v.data_fim - v.data_inicio + 1) AS dias,
    (SELECT COUNT(*) FROM reserva r      WHERE r.id_viagem = v.id_viagem)  AS viajantes,
    (SELECT COUNT(*) FROM destino_via dv WHERE dv.id_viagem = v.id_viagem) AS destinos,
    (SELECT COUNT(*) FROM passeio_viaj pv WHERE pv.id_viagem = v.id_viagem) AS passeios
FROM viagem v;


-- ==========================================
-- RF07: Roteiro diário
-- Junta passeios, transportes e hospedagens
-- de cada viagem em ordem cronológica
-- ==========================================

CREATE OR REPLACE VIEW vw_roteiro_diario AS
-- Passeios agendados
SELECT
    pv.id_viagem,
    pv.data_inicio AS dia,
    pv.turno,
    NULL::TIME     AS horario,
    'Passeio'      AS tipo,
    p.nome || ' - ' || de.cidade AS descricao
FROM passeio_viaj pv
JOIN passeios p  ON p.id_passeio  = pv.id_passeio
JOIN destinos de ON de.id_destino = p.id_destino

UNION ALL

-- Saída dos transportes
SELECT
    d.id_viagem,
    t.data_hora_partida::DATE,
    CASE
        WHEN EXTRACT(HOUR FROM t.data_hora_partida) < 12 THEN 'Manhã'
        WHEN EXTRACT(HOUR FROM t.data_hora_partida) < 18 THEN 'Tarde'
        ELSE 'Noite'
    END,
    t.data_hora_partida::TIME,
    'Transporte',
    COALESCE(t.tipo, 'Transporte') || ': ' ||
    COALESCE(t.loc_origem, '?') || ' -> ' || COALESCE(t.loc_destino, '?')
FROM transporte t
JOIN despesas d ON d.id_despesas = t.id_despesas

UNION ALL

-- Entrada na hospedagem
SELECT
    d.id_viagem,
    h.data_entrada,
    'Tarde',
    NULL::TIME,
    'Check-in',
    COALESCE(h.nome_local, 'Hospedagem') || ' - ' || de.cidade
FROM hospedagem h
JOIN despesas d  ON d.id_despesas = h.id_despesas
JOIN destinos de ON de.id_destino = h.id_destino

UNION ALL

-- Saída da hospedagem
SELECT
    d.id_viagem,
    h.data_saida,
    'Manhã',
    NULL::TIME,
    'Check-out',
    COALESCE(h.nome_local, 'Hospedagem') || ' - ' || de.cidade
FROM hospedagem h
JOIN despesas d  ON d.id_despesas = h.id_despesas
JOIN destinos de ON de.id_destino = h.id_destino;
