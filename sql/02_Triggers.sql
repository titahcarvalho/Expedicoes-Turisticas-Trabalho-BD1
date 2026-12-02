-- ==========================================
-- PROJETO: EXPEDIÇÕES TURÍSTICAS
-- ARQUIVO: 02_Triggers.sql
-- Regras de negócio que não cabem em CHECK/UNIQUE/FK
-- (executar depois de 01_Tabelas.sql)
-- ==========================================


-- ==========================================
-- RN05: Hospedagem dentro do período da viagem
-- ==========================================

CREATE OR REPLACE FUNCTION validar_periodo_hospedagem()
RETURNS TRIGGER AS $$
DECLARE
    inicio_viagem DATE;
    fim_viagem    DATE;
BEGIN
    SELECT v.data_inicio, v.data_fim
      INTO inicio_viagem, fim_viagem
      FROM viagem v
      JOIN despesas d ON d.id_viagem = v.id_viagem
     WHERE d.id_despesas = NEW.id_despesas;

    IF NEW.data_entrada < inicio_viagem
       OR NEW.data_saida > fim_viagem THEN
        RAISE EXCEPTION
            'RN05: Hospedagem fora do período da viagem (% a %)',
            to_char(inicio_viagem, 'DD/MM/YYYY'),
            to_char(fim_viagem, 'DD/MM/YYYY');
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_periodo_hospedagem ON hospedagem;
CREATE TRIGGER trg_validar_periodo_hospedagem
BEFORE INSERT OR UPDATE ON hospedagem
FOR EACH ROW
EXECUTE FUNCTION validar_periodo_hospedagem();


-- ==========================================
-- RN05: Transporte dentro do período da viagem
-- ==========================================

CREATE OR REPLACE FUNCTION validar_periodo_transporte()
RETURNS TRIGGER AS $$
DECLARE
    inicio_viagem DATE;
    fim_viagem    DATE;
BEGIN
    SELECT v.data_inicio, v.data_fim
      INTO inicio_viagem, fim_viagem
      FROM viagem v
      JOIN despesas d ON d.id_viagem = v.id_viagem
     WHERE d.id_despesas = NEW.id_despesas;

    IF NEW.data_hora_partida::DATE < inicio_viagem
       OR NEW.data_hora_chegada::DATE > fim_viagem THEN
        RAISE EXCEPTION
            'RN05: Transporte fora do período da viagem (% a %)',
            to_char(inicio_viagem, 'DD/MM/YYYY'),
            to_char(fim_viagem, 'DD/MM/YYYY');
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_periodo_transporte ON transporte;
CREATE TRIGGER trg_validar_periodo_transporte
BEFORE INSERT OR UPDATE ON transporte
FOR EACH ROW
EXECUTE FUNCTION validar_periodo_transporte();


-- ==========================================
-- Especialização disjunta: uma despesa não pode
-- ser transporte e hospedagem ao mesmo tempo
-- ==========================================

CREATE OR REPLACE FUNCTION validar_especializacao_despesa()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_TABLE_NAME = 'transporte' AND EXISTS (
        SELECT 1 FROM hospedagem WHERE id_despesas = NEW.id_despesas
    ) THEN
        RAISE EXCEPTION
            'Despesa % já está cadastrada como hospedagem', NEW.id_despesas;
    END IF;

    IF TG_TABLE_NAME = 'hospedagem' AND EXISTS (
        SELECT 1 FROM transporte WHERE id_despesas = NEW.id_despesas
    ) THEN
        RAISE EXCEPTION
            'Despesa % já está cadastrada como transporte', NEW.id_despesas;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_especializacao_transporte ON transporte;
CREATE TRIGGER trg_especializacao_transporte
BEFORE INSERT OR UPDATE OF id_despesas ON transporte
FOR EACH ROW
EXECUTE FUNCTION validar_especializacao_despesa();

DROP TRIGGER IF EXISTS trg_especializacao_hospedagem ON hospedagem;
CREATE TRIGGER trg_especializacao_hospedagem
BEFORE INSERT OR UPDATE OF id_despesas ON hospedagem
FOR EACH ROW
EXECUTE FUNCTION validar_especializacao_despesa();


-- ==========================================
-- RN05: Destino da viagem dentro do período
-- ==========================================

CREATE OR REPLACE FUNCTION validar_periodo_destino_via()
RETURNS TRIGGER AS $$
DECLARE
    inicio_viagem DATE;
    fim_viagem    DATE;
BEGIN
    SELECT data_inicio, data_fim
      INTO inicio_viagem, fim_viagem
      FROM viagem
     WHERE id_viagem = NEW.id_viagem;

    IF NEW.data_inicio < inicio_viagem
       OR NEW.data_inicio > fim_viagem
       OR NEW.data_fim > fim_viagem
       OR NEW.data_fim < inicio_viagem THEN
        RAISE EXCEPTION
            'RN05: Período no destino fora do período da viagem (% a %)',
            to_char(inicio_viagem, 'DD/MM/YYYY'),
            to_char(fim_viagem, 'DD/MM/YYYY');
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_periodo_destino_via ON destino_via;
CREATE TRIGGER trg_validar_periodo_destino_via
BEFORE INSERT OR UPDATE ON destino_via
FOR EACH ROW
EXECUTE FUNCTION validar_periodo_destino_via();


-- ==========================================
-- RN07: Passeio dentro do período da viagem
-- ==========================================

CREATE OR REPLACE FUNCTION validar_periodo_passeio()
RETURNS TRIGGER AS $$
DECLARE
    inicio_viagem DATE;
    fim_viagem    DATE;
BEGIN
    SELECT data_inicio, data_fim
      INTO inicio_viagem, fim_viagem
      FROM viagem
     WHERE id_viagem = NEW.id_viagem;

    IF NEW.data_inicio < inicio_viagem
       OR NEW.data_inicio > fim_viagem
       OR (NEW.data_fim IS NOT NULL
           AND (NEW.data_fim < NEW.data_inicio
                OR NEW.data_fim > fim_viagem))
    THEN
        RAISE EXCEPTION
            'RN07: Passeio fora do período da viagem (% a %)',
            to_char(inicio_viagem, 'DD/MM/YYYY'),
            to_char(fim_viagem, 'DD/MM/YYYY');
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_periodo_passeio ON passeio_viaj;
CREATE TRIGGER trg_validar_periodo_passeio
BEFORE INSERT OR UPDATE ON passeio_viaj
FOR EACH ROW
EXECUTE FUNCTION validar_periodo_passeio();


-- ==========================================
-- RN05 e RN07: Ao alterar as datas da viagem,
-- nada pode ficar fora do novo período
-- ==========================================

CREATE OR REPLACE FUNCTION validar_alteracao_periodo_viagem()
RETURNS TRIGGER AS $$
BEGIN
    -- Hospedagens
    IF EXISTS (
        SELECT 1
          FROM despesas d
          JOIN hospedagem h ON h.id_despesas = d.id_despesas
         WHERE d.id_viagem = NEW.id_viagem
           AND (h.data_entrada < NEW.data_inicio
                OR h.data_saida > NEW.data_fim)
    ) THEN
        RAISE EXCEPTION
            'Alteração inválida: há hospedagem fora do novo período da viagem';
    END IF;

    -- Transportes
    IF EXISTS (
        SELECT 1
          FROM despesas d
          JOIN transporte t ON t.id_despesas = d.id_despesas
         WHERE d.id_viagem = NEW.id_viagem
           AND (t.data_hora_partida::DATE < NEW.data_inicio
                OR t.data_hora_chegada::DATE > NEW.data_fim)
    ) THEN
        RAISE EXCEPTION
            'Alteração inválida: há transporte fora do novo período da viagem';
    END IF;

    -- Passeios
    IF EXISTS (
        SELECT 1
          FROM passeio_viaj pv
         WHERE pv.id_viagem = NEW.id_viagem
           AND (pv.data_inicio < NEW.data_inicio
                OR pv.data_inicio > NEW.data_fim
                OR pv.data_fim > NEW.data_fim)
    ) THEN
        RAISE EXCEPTION
            'Alteração inválida: há passeio fora do novo período da viagem';
    END IF;

    -- Destinos
    IF EXISTS (
        SELECT 1
          FROM destino_via dv
         WHERE dv.id_viagem = NEW.id_viagem
           AND (dv.data_inicio < NEW.data_inicio
                OR dv.data_fim > NEW.data_fim)
    ) THEN
        RAISE EXCEPTION
            'Alteração inválida: há destino com datas fora do novo período da viagem';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_alteracao_periodo_viagem ON viagem;
CREATE TRIGGER trg_validar_alteracao_periodo_viagem
BEFORE UPDATE OF data_inicio, data_fim ON viagem
FOR EACH ROW
EXECUTE FUNCTION validar_alteracao_periodo_viagem();


-- ==========================================
-- RN05 e RN06: Transferência de uma despesa
-- para outra viagem
-- ==========================================

CREATE OR REPLACE FUNCTION validar_viagem_despesa()
RETURNS TRIGGER AS $$
DECLARE
    inicio_viagem DATE;
    fim_viagem    DATE;
BEGIN
    SELECT data_inicio, data_fim
      INTO inicio_viagem, fim_viagem
      FROM viagem
     WHERE id_viagem = NEW.id_viagem;

    -- RN05: período da hospedagem
    IF EXISTS (
        SELECT 1 FROM hospedagem h
         WHERE h.id_despesas = NEW.id_despesas
           AND (h.data_entrada < inicio_viagem
                OR h.data_saida > fim_viagem)
    ) THEN
        RAISE EXCEPTION
            'RN05: Hospedagem incompatível com o período da nova viagem';
    END IF;

    -- RN05: período do transporte
    IF EXISTS (
        SELECT 1 FROM transporte t
         WHERE t.id_despesas = NEW.id_despesas
           AND (t.data_hora_partida::DATE < inicio_viagem
                OR t.data_hora_chegada::DATE > fim_viagem)
    ) THEN
        RAISE EXCEPTION
            'RN05: Transporte incompatível com o período da nova viagem';
    END IF;

    -- RN06: destino da hospedagem precisa pertencer à nova viagem
    IF EXISTS (
        SELECT 1 FROM hospedagem h
         WHERE h.id_despesas = NEW.id_despesas
           AND NOT EXISTS (
               SELECT 1 FROM destino_via dv
                WHERE dv.id_viagem = NEW.id_viagem
                  AND dv.id_destino = h.id_destino
           )
    ) THEN
        RAISE EXCEPTION
            'RN06: Destino da hospedagem não pertence à nova viagem';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_viagem_despesa ON despesas;
CREATE TRIGGER trg_validar_viagem_despesa
BEFORE UPDATE OF id_viagem ON despesas
FOR EACH ROW
EXECUTE FUNCTION validar_viagem_despesa();


-- ==========================================
-- RN06: Destino da hospedagem deve fazer
-- parte da viagem
-- ==========================================

CREATE OR REPLACE FUNCTION validar_destino_hospedagem()
RETURNS TRIGGER AS $$
DECLARE
    viagem_hospedagem INTEGER;
BEGIN
    SELECT id_viagem
      INTO viagem_hospedagem
      FROM despesas
     WHERE id_despesas = NEW.id_despesas;

    IF NOT EXISTS (
        SELECT 1 FROM destino_via
         WHERE id_viagem = viagem_hospedagem
           AND id_destino = NEW.id_destino
    ) THEN
        RAISE EXCEPTION
            'RN06: O destino da hospedagem não pertence à viagem';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_destino_hospedagem ON hospedagem;
CREATE TRIGGER trg_validar_destino_hospedagem
BEFORE INSERT OR UPDATE ON hospedagem
FOR EACH ROW
EXECUTE FUNCTION validar_destino_hospedagem();


-- ==========================================
-- RN06: O destino do passeio deve fazer
-- parte da viagem
-- ==========================================

CREATE OR REPLACE FUNCTION validar_destino_passeio()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
          FROM passeios p
          JOIN destino_via dv ON dv.id_destino = p.id_destino
         WHERE p.id_passeio = NEW.id_passeio
           AND dv.id_viagem = NEW.id_viagem
    ) THEN
        RAISE EXCEPTION
            'RN06: O destino deste passeio não pertence à viagem';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validar_destino_passeio ON passeio_viaj;
CREATE TRIGGER trg_validar_destino_passeio
BEFORE INSERT OR UPDATE ON passeio_viaj
FOR EACH ROW
EXECUTE FUNCTION validar_destino_passeio();


-- ==========================================
-- RN06: Não remover da viagem um destino que
-- ainda é usado por hospedagem ou passeio
-- ==========================================

CREATE OR REPLACE FUNCTION proteger_destino_viagem()
RETURNS TRIGGER AS $$
BEGIN
    -- Alteração que não muda a chave: nada a verificar
    IF TG_OP = 'UPDATE'
       AND NEW.id_viagem = OLD.id_viagem
       AND NEW.id_destino = OLD.id_destino THEN
        RETURN NEW;
    END IF;

    -- A própria viagem está sendo excluída (ON DELETE CASCADE)
    IF NOT EXISTS (SELECT 1 FROM viagem WHERE id_viagem = OLD.id_viagem) THEN
        RETURN OLD;
    END IF;

    IF EXISTS (
        SELECT 1
          FROM hospedagem h
          JOIN despesas de ON de.id_despesas = h.id_despesas
         WHERE de.id_viagem = OLD.id_viagem
           AND h.id_destino = OLD.id_destino
    ) THEN
        RAISE EXCEPTION
            'RN06: Destino utilizado por uma hospedagem desta viagem';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM passeio_viaj pv
          JOIN passeios p ON p.id_passeio = pv.id_passeio
         WHERE pv.id_viagem = OLD.id_viagem
           AND p.id_destino = OLD.id_destino
    ) THEN
        RAISE EXCEPTION
            'RN06: Destino utilizado por um passeio agendado nesta viagem';
    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_proteger_destino_viagem ON destino_via;
CREATE TRIGGER trg_proteger_destino_viagem
BEFORE DELETE OR UPDATE OF id_viagem, id_destino ON destino_via
FOR EACH ROW
EXECUTE FUNCTION proteger_destino_viagem();


-- ==========================================
-- RN06: Não trocar o destino de um passeio já
-- agendado em viagem que não visita o novo destino
-- ==========================================

CREATE OR REPLACE FUNCTION proteger_passeio_destino()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.id_destino IS NOT DISTINCT FROM OLD.id_destino THEN
        RETURN NEW;
    END IF;

    IF EXISTS (
        SELECT 1
          FROM passeio_viaj pv
         WHERE pv.id_passeio = NEW.id_passeio
           AND NOT EXISTS (
               SELECT 1 FROM destino_via dv
                WHERE dv.id_viagem = pv.id_viagem
                  AND dv.id_destino = NEW.id_destino
           )
    ) THEN
        RAISE EXCEPTION
            'RN06: Passeio agendado em viagem que não inclui o novo destino';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_proteger_passeio_destino ON passeios;
CREATE TRIGGER trg_proteger_passeio_destino
BEFORE UPDATE OF id_destino ON passeios
FOR EACH ROW
EXECUTE FUNCTION proteger_passeio_destino();
