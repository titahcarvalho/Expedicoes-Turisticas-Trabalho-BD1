-- ==========================================
-- PROJETO: EXPEDIÇÕES TURÍSTICAS
-- ARQUIVO: 00_Reset.sql
-- Apaga todas as tabelas para recriar o banco do zero.
-- ATENÇÃO: todos os dados serão perdidos.
-- Ordem de execução dos scripts:
--   00_Reset -> 01_Tabelas -> 02_Triggers -> 03_Views -> 04_Dados -> 06_Usuarios
--   (05_Consultas é apenas para conferência)
-- ==========================================

DROP VIEW IF EXISTS vw_usuarios CASCADE;
DROP VIEW IF EXISTS vw_roteiro_diario CASCADE;
DROP VIEW IF EXISTS vw_despesas_detalhadas CASCADE;
DROP VIEW IF EXISTS vw_orcamento_viagem CASCADE;
DROP VIEW IF EXISTS vw_resumo_viagem CASCADE;

DROP TABLE IF EXISTS usuario CASCADE;
DROP TABLE IF EXISTS hospedagem CASCADE;
DROP TABLE IF EXISTS transporte CASCADE;
DROP TABLE IF EXISTS despesas CASCADE;
DROP TABLE IF EXISTS passeio_viaj CASCADE;
DROP TABLE IF EXISTS destino_via CASCADE;
DROP TABLE IF EXISTS passeios CASCADE;
DROP TABLE IF EXISTS destinos CASCADE;
DROP TABLE IF EXISTS reserva CASCADE;
DROP TABLE IF EXISTS viagem CASCADE;
DROP TABLE IF EXISTS viajante CASCADE;
