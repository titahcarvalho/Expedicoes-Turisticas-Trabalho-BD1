-- ==========================================
-- PROJETO: EXPEDIÇÕES TURÍSTICAS
-- ARQUIVO: 04_Dados.sql
-- Povoamento inicial (executar depois das triggers,
-- assim os próprios dados de teste passam pelas regras)
-- ==========================================


-- ==========================================
-- 1. VIAJANTE
-- ==========================================

INSERT INTO viajante (id_viajante, nome, tipo_documento)
VALUES
    (1, 'Angélica',  'Passaporte'),
    (2, 'Caique',    'CNH'),
    (3, 'Eduardo',   'Passaporte'),
    (4, 'Bruno',     'CNH'),
    (5, 'Cristiano', 'Passaporte'),
    (6, 'Larissa',   'RG'),
    (7, 'Marcos',    'RG');


-- ==========================================
-- 2. VIAGEM
-- ==========================================

INSERT INTO viagem (id_viagem, nome, data_inicio, data_fim, orcamento)
VALUES
    (101, 'Férias em Manaus',          '2027-01-11', '2027-01-19', 5000.00),
    (102, 'Cidades Históricas',        '2027-02-10', '2027-02-15', 2500.00),
    (103, 'Carnaval no Rio',           '2027-03-05', '2027-03-10', 3500.00),
    (104, 'Jalapão',                   '2027-07-01', '2027-07-08', 6000.00),
    (105, 'Fim de semana em Tiradentes','2027-04-16', '2027-04-18',  800.00);


-- ==========================================
-- 3. RESERVA (VIAJANTE x VIAGEM)
-- ==========================================

INSERT INTO reserva (id_viajante, id_viagem)
VALUES
    (1, 101),  -- Angélica: Manaus
    (2, 101),  -- Caique: Manaus
    (3, 102),  -- Eduardo: Cidades Históricas
    (4, 103),  -- Bruno: Rio de Janeiro
    (5, 104),  -- Cristiano: Jalapão
    (1, 104),  -- Angélica: Jalapão
    (6, 105),  -- Larissa: Tiradentes
    (7, 105),  -- Marcos: Tiradentes
    (3, 105);  -- Eduardo: Tiradentes


-- ==========================================
-- 4. DESTINOS
-- ==========================================

INSERT INTO destinos (id_destino, cidade, estado, pais)
VALUES
    (301, 'Manaus',         'Amazonas',       'Brasil'),
    (302, 'Ouro Preto',     'Minas Gerais',   'Brasil'),
    (303, 'Rio de Janeiro', 'Rio de Janeiro', 'Brasil'),
    (304, 'Mateiros',       'Tocantins',      'Brasil'),
    (305, 'Tiradentes',     'Minas Gerais',   'Brasil'),
    (306, 'Mariana',        'Minas Gerais',   'Brasil');


-- ==========================================
-- 5. PASSEIOS (cada um pertence a um destino)
-- ==========================================

INSERT INTO passeios (id_passeio, nome, descricao, id_destino)
VALUES
    (201, 'Teatro Amazonas',        'Visita guiada ao teatro',        301),
    (202, 'Encontro das Águas',     'Passeio de barco',               301),
    (203, 'Museu da Inconfidência', 'Visita histórica',               302),
    (204, 'Cristo Redentor',        'Visita ao monumento',            303),
    (205, 'Dunas do Jalapão',       'Caminhada e contemplação',       304),
    (206, 'Fervedouro',             'Banho em nascente de água',      304),
    (207, 'Maria Fumaça',           'Passeio de trem até São João',   305),
    (208, 'Mina da Passagem',       'Descida à mina de ouro',         306),
    (209, 'Pão de Açúcar',          'Bondinho e mirante',             303);


-- ==========================================
-- 6. DESTINO_VIA (VIAGEM x DESTINOS)
-- ==========================================

INSERT INTO destino_via (id_viagem, id_destino, data_inicio, data_fim)
VALUES
    (101, 301, '2027-01-11', '2027-01-19'),
    (102, 302, '2027-02-10', '2027-02-13'),
    (102, 306, '2027-02-13', '2027-02-15'),
    (103, 303, '2027-03-05', '2027-03-10'),
    (104, 304, '2027-07-01', '2027-07-08'),
    (105, 305, '2027-04-16', '2027-04-18');


-- ==========================================
-- 7. PASSEIO_VIAJ (VIAGEM x PASSEIOS)
-- ==========================================

INSERT INTO passeio_viaj (id_viagem, id_passeio, data_inicio, data_fim, turno)
VALUES
    (101, 201, '2027-01-12', '2027-01-12', 'Manhã'),
    (101, 202, '2027-01-14', '2027-01-14', 'Manhã'),
    (102, 203, '2027-02-11', '2027-02-11', 'Tarde'),
    (102, 208, '2027-02-14', '2027-02-14', 'Manhã'),
    (103, 204, '2027-03-06', '2027-03-06', 'Manhã'),
    (103, 209, '2027-03-06', '2027-03-06', 'Tarde'),
    (104, 205, '2027-07-03', '2027-07-03', 'Tarde'),
    (104, 206, '2027-07-04', '2027-07-04', 'Manhã'),
    (105, 207, '2027-04-17', '2027-04-17', 'Manhã');


-- ==========================================
-- 8. DESPESAS (superclasse)
-- ==========================================

INSERT INTO despesas (id_despesas, nome, valor, id_viagem)
VALUES
    (401, 'Passagem aérea (ida)',   1420.00, 101),
    (402, 'Hospedagem Manaus',      1200.00, 101),
    (403, 'Transporte rodoviário',   180.00, 102),
    (404, 'Hospedagem Ouro Preto',   650.00, 102),
    (405, 'Passagem aérea',          950.00, 103),
    (406, 'Hospedagem Rio',         1100.00, 103),
    (407, 'Transporte 4x4',          850.00, 104),
    (408, 'Pousada Jalapão',         900.00, 104),
    (409, 'Passagem aérea (volta)', 1380.00, 101),
    (410, 'Alimentação',             600.00, 101),
    (411, 'Ônibus BH - Tiradentes',  140.00, 105),
    (412, 'Pousada Tiradentes',      560.00, 105),
    (413, 'Festival gastronômico',   250.00, 105);


-- ==========================================
-- 9. TRANSPORTE (especialização de DESPESAS)
-- ==========================================

INSERT INTO transporte
    (id_despesas, tipo, data_hora_partida, data_hora_chegada,
     loc_origem, loc_destino, nome_empresa)
VALUES
    (401, 'Avião',  '2027-01-11 08:00', '2027-01-11 11:00',
     'Belo Horizonte', 'Manaus', 'Azul'),
    (403, 'Ônibus', '2027-02-10 07:00', '2027-02-10 09:30',
     'Belo Horizonte', 'Ouro Preto', 'Viação Pássaro Verde'),
    (405, 'Avião',  '2027-03-05 09:00', '2027-03-05 10:10',
     'Belo Horizonte', 'Rio de Janeiro', 'GOL'),
    (407, '4x4',    '2027-07-01 08:00', '2027-07-01 14:00',
     'Palmas', 'Mateiros', 'Jalapão Turismo'),
    (409, 'Avião',  '2027-01-19 15:00', '2027-01-19 19:30',
     'Manaus', 'Belo Horizonte', 'Azul'),
    (411, 'Ônibus', '2027-04-16 06:30', '2027-04-16 10:00',
     'Belo Horizonte', 'Tiradentes', 'Sandra');


-- ==========================================
-- 10. HOSPEDAGEM (especialização de DESPESAS)
-- ==========================================

INSERT INTO hospedagem
    (id_despesas, nome_local, tipo, data_entrada, data_saida, id_destino)
VALUES
    (402, 'Hotel Saint Paul',    'Hotel',   '2027-01-11', '2027-01-19', 301),
    (404, 'Pousada Imperial',    'Pousada', '2027-02-10', '2027-02-15', 302),  -- base em Ouro Preto, bate-volta a Mariana
    (406, 'Hotel Atlântico',     'Hotel',   '2027-03-05', '2027-03-10', 303),
    (408, 'Pousada Cerrado',     'Pousada', '2027-07-01', '2027-07-08', 304),
    (412, 'Pousada do Largo',    'Pousada', '2027-04-16', '2027-04-18', 305);


-- ==========================================
-- Ajuste das sequências de IDENTITY
-- Como os IDs acima foram informados manualmente,
-- a sequência precisa continuar a partir do maior ID.
-- ==========================================

SELECT setval(pg_get_serial_sequence('viajante', 'id_viajante'),
              (SELECT MAX(id_viajante) FROM viajante));
SELECT setval(pg_get_serial_sequence('viagem', 'id_viagem'),
              (SELECT MAX(id_viagem) FROM viagem));
SELECT setval(pg_get_serial_sequence('destinos', 'id_destino'),
              (SELECT MAX(id_destino) FROM destinos));
SELECT setval(pg_get_serial_sequence('passeios', 'id_passeio'),
              (SELECT MAX(id_passeio) FROM passeios));
SELECT setval(pg_get_serial_sequence('despesas', 'id_despesas'),
              (SELECT MAX(id_despesas) FROM despesas));
