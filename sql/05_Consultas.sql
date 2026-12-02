-- ==========================================
-- PROJETO: EXPEDIÇÕES TURÍSTICAS
-- ARQUIVO: 05_Consultas.sql
-- Consultas de conferência das regras de negócio
-- e consultas usadas na tela de Relatórios
-- ==========================================


-- ==========================================
-- 1. CONTAGEM DE REGISTROS DAS TABELAS
-- ==========================================

SELECT 'viajante' AS tabela, COUNT(*) AS registros FROM viajante
UNION ALL SELECT 'viagem',       COUNT(*) FROM viagem
UNION ALL SELECT 'reserva',      COUNT(*) FROM reserva
UNION ALL SELECT 'destinos',     COUNT(*) FROM destinos
UNION ALL SELECT 'passeios',     COUNT(*) FROM passeios
UNION ALL SELECT 'destino_via',  COUNT(*) FROM destino_via
UNION ALL SELECT 'passeio_viaj', COUNT(*) FROM passeio_viaj
UNION ALL SELECT 'despesas',     COUNT(*) FROM despesas
UNION ALL SELECT 'transporte',   COUNT(*) FROM transporte
UNION ALL SELECT 'hospedagem',   COUNT(*) FROM hospedagem;


-- ==========================================
-- RN01: Períodos inválidos de viagens (deve vir vazio)
-- ==========================================

SELECT id_viagem, nome, data_inicio, data_fim
FROM viagem
WHERE data_fim < data_inicio;


-- ==========================================
-- RN02: Destinos de cada viagem
-- ==========================================

SELECT v.id_viagem, v.nome AS viagem, d.cidade, d.estado, d.pais,
       dv.data_inicio, dv.data_fim
FROM viagem v
JOIN destino_via dv ON v.id_viagem = dv.id_viagem
JOIN destinos d     ON dv.id_destino = d.id_destino
ORDER BY v.id_viagem, dv.data_inicio;

-- RN02: Viagens sem destino cadastrado
SELECT v.id_viagem, v.nome AS viagem
FROM viagem v
LEFT JOIN destino_via dv ON v.id_viagem = dv.id_viagem
WHERE dv.id_destino IS NULL;


-- ==========================================
-- RN03: Passeios agendados
-- ==========================================

SELECT pv.id_viagem, p.nome AS passeio, d.cidade,
       pv.data_inicio, pv.data_fim, pv.turno
FROM passeio_viaj pv
JOIN passeios p ON pv.id_passeio = p.id_passeio
JOIN destinos d ON d.id_destino = p.id_destino
ORDER BY pv.id_viagem, pv.data_inicio;

-- RN03: Conflitos de dia/turno (deve vir vazio)
SELECT id_viagem, data_inicio, turno, COUNT(*) AS quantidade_passeios
FROM passeio_viaj
GROUP BY id_viagem, data_inicio, turno
HAVING COUNT(*) > 1;


-- ==========================================
-- RN04: Controle de orçamento (view)
-- ==========================================

SELECT * FROM vw_orcamento_viagem ORDER BY id_viagem;


-- ==========================================
-- RN05: Hospedagens e transportes fora do período
-- (deve vir vazio graças às triggers)
-- ==========================================

SELECT v.nome AS viagem, h.nome_local, v.data_inicio, v.data_fim,
       h.data_entrada, h.data_saida
FROM hospedagem h
JOIN despesas d ON h.id_despesas = d.id_despesas
JOIN viagem v   ON d.id_viagem = v.id_viagem
WHERE h.data_entrada < v.data_inicio
   OR h.data_saida > v.data_fim;

SELECT v.nome AS viagem, t.tipo, t.nome_empresa, v.data_inicio, v.data_fim,
       t.data_hora_partida, t.data_hora_chegada
FROM transporte t
JOIN despesas d ON t.id_despesas = d.id_despesas
JOIN viagem v   ON d.id_viagem = v.id_viagem
WHERE t.data_hora_partida::DATE < v.data_inicio
   OR t.data_hora_chegada::DATE > v.data_fim;


-- ==========================================
-- RF07: Roteiro diário de uma viagem (view)
-- ==========================================

SELECT dia, turno, horario, tipo, descricao
FROM vw_roteiro_diario
WHERE id_viagem = 101
ORDER BY dia,
         CASE turno WHEN 'Manhã' THEN 1 WHEN 'Tarde' THEN 2 ELSE 3 END,
         horario NULLS LAST;


-- ==========================================
-- CONSULTAS DA TELA DE RELATÓRIOS
-- ==========================================

-- Total gasto por categoria de despesa
SELECT categoria, COUNT(*) AS quantidade, SUM(valor) AS total
FROM vw_despesas_detalhadas
GROUP BY categoria
ORDER BY total DESC;

-- Viajantes com mais de uma viagem
SELECT vj.id_viajante, vj.nome, COUNT(*) AS viagens
FROM viajante vj
JOIN reserva r ON r.id_viajante = vj.id_viajante
GROUP BY vj.id_viajante, vj.nome
HAVING COUNT(*) > 1;

-- Custo por viajante em cada viagem
SELECT o.id_viagem, o.viagem, o.total_despesas, rv.viajantes,
       ROUND(o.total_despesas / NULLIF(rv.viajantes, 0), 2) AS custo_por_viajante
FROM vw_orcamento_viagem o
JOIN vw_resumo_viagem rv ON rv.id_viagem = o.id_viagem
ORDER BY custo_por_viajante DESC NULLS LAST;

-- Passeios que nunca foram agendados (NOT EXISTS)
SELECT p.id_passeio, p.nome, d.cidade
FROM passeios p
JOIN destinos d ON d.id_destino = p.id_destino
WHERE NOT EXISTS (
    SELECT 1 FROM passeio_viaj pv WHERE pv.id_passeio = p.id_passeio
);

-- Destinos mais visitados
SELECT d.cidade, d.estado, COUNT(dv.id_viagem) AS viagens
FROM destinos d
LEFT JOIN destino_via dv ON dv.id_destino = d.id_destino
GROUP BY d.id_destino, d.cidade, d.estado
ORDER BY viagens DESC, d.cidade;

-- Viagens com gasto acima da média das viagens (subconsulta)
SELECT id_viagem, viagem, total_despesas
FROM vw_orcamento_viagem
WHERE total_despesas > (SELECT AVG(total_despesas) FROM vw_orcamento_viagem);
