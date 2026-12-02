--
-- PostgreSQL database dump
--

\restrict gektKuXwnatvhagreZxRtEBzLW9fYQGiqJBz9iJVlNevuHuQVrAXsv6earbo8ng

-- Dumped from database version 17.10 (Debian 17.10-0+deb13u1)
-- Dumped by pg_dump version 17.10 (Debian 17.10-0+deb13u1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: proteger_destino_viagem(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.proteger_destino_viagem() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.proteger_destino_viagem() OWNER TO postgres;

--
-- Name: proteger_passeio_destino(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.proteger_passeio_destino() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.proteger_passeio_destino() OWNER TO postgres;

--
-- Name: validar_alteracao_periodo_viagem(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_alteracao_periodo_viagem() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_alteracao_periodo_viagem() OWNER TO postgres;

--
-- Name: validar_destino_hospedagem(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_destino_hospedagem() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_destino_hospedagem() OWNER TO postgres;

--
-- Name: validar_destino_passeio(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_destino_passeio() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_destino_passeio() OWNER TO postgres;

--
-- Name: validar_especializacao_despesa(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_especializacao_despesa() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_especializacao_despesa() OWNER TO postgres;

--
-- Name: validar_periodo_destino_via(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_periodo_destino_via() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_periodo_destino_via() OWNER TO postgres;

--
-- Name: validar_periodo_hospedagem(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_periodo_hospedagem() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_periodo_hospedagem() OWNER TO postgres;

--
-- Name: validar_periodo_passeio(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_periodo_passeio() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_periodo_passeio() OWNER TO postgres;

--
-- Name: validar_periodo_transporte(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_periodo_transporte() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_periodo_transporte() OWNER TO postgres;

--
-- Name: validar_viagem_despesa(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.validar_viagem_despesa() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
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
$$;


ALTER FUNCTION public.validar_viagem_despesa() OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: despesas; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.despesas (
    id_despesas integer NOT NULL,
    nome character varying(100) NOT NULL,
    valor numeric(10,2) NOT NULL,
    id_viagem integer NOT NULL,
    CONSTRAINT chk_valor_despesa CHECK ((valor >= (0)::numeric))
);


ALTER TABLE public.despesas OWNER TO postgres;

--
-- Name: despesas_id_despesas_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.despesas ALTER COLUMN id_despesas ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.despesas_id_despesas_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: destino_via; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.destino_via (
    id_viagem integer NOT NULL,
    id_destino integer NOT NULL,
    data_inicio date,
    data_fim date,
    CONSTRAINT chk_periodo_destino_via CHECK (((data_fim IS NULL) OR (data_inicio IS NULL) OR (data_fim >= data_inicio)))
);


ALTER TABLE public.destino_via OWNER TO postgres;

--
-- Name: destinos; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.destinos (
    id_destino integer NOT NULL,
    cidade character varying(100) NOT NULL,
    estado character varying(100),
    pais character varying(100) DEFAULT 'Brasil'::character varying NOT NULL
);


ALTER TABLE public.destinos OWNER TO postgres;

--
-- Name: destinos_id_destino_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.destinos ALTER COLUMN id_destino ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.destinos_id_destino_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: hospedagem; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.hospedagem (
    id_despesas integer NOT NULL,
    nome_local character varying(100),
    tipo character varying(50),
    data_entrada date NOT NULL,
    data_saida date NOT NULL,
    id_destino integer NOT NULL,
    CONSTRAINT chk_periodo_hospedagem CHECK ((data_saida > data_entrada))
);


ALTER TABLE public.hospedagem OWNER TO postgres;

--
-- Name: passeio_viaj; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.passeio_viaj (
    id_viagem integer NOT NULL,
    id_passeio integer NOT NULL,
    data_inicio date NOT NULL,
    data_fim date,
    turno character varying(10) NOT NULL,
    CONSTRAINT chk_periodo_passeio CHECK (((data_fim IS NULL) OR (data_fim >= data_inicio))),
    CONSTRAINT passeio_viaj_turno_check CHECK (((turno)::text = ANY ((ARRAY['Manhã'::character varying, 'Tarde'::character varying, 'Noite'::character varying])::text[])))
);


ALTER TABLE public.passeio_viaj OWNER TO postgres;

--
-- Name: passeios; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.passeios (
    id_passeio integer NOT NULL,
    nome character varying(100) NOT NULL,
    descricao text,
    id_destino integer NOT NULL
);


ALTER TABLE public.passeios OWNER TO postgres;

--
-- Name: passeios_id_passeio_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.passeios ALTER COLUMN id_passeio ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.passeios_id_passeio_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: reserva; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.reserva (
    id_viajante integer NOT NULL,
    id_viagem integer NOT NULL
);


ALTER TABLE public.reserva OWNER TO postgres;

--
-- Name: transporte; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.transporte (
    id_despesas integer NOT NULL,
    tipo character varying(50),
    data_hora_partida timestamp without time zone NOT NULL,
    data_hora_chegada timestamp without time zone NOT NULL,
    loc_origem character varying(100),
    loc_destino character varying(100),
    nome_empresa character varying(100),
    CONSTRAINT chk_periodo_transporte CHECK ((data_hora_chegada > data_hora_partida))
);


ALTER TABLE public.transporte OWNER TO postgres;

--
-- Name: viagem; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.viagem (
    id_viagem integer NOT NULL,
    nome character varying(100) NOT NULL,
    data_inicio date NOT NULL,
    data_fim date NOT NULL,
    orcamento numeric(10,2),
    CONSTRAINT chk_orcamento_viagem CHECK (((orcamento IS NULL) OR (orcamento >= (0)::numeric))),
    CONSTRAINT chk_periodo_viagem CHECK ((data_fim >= data_inicio))
);


ALTER TABLE public.viagem OWNER TO postgres;

--
-- Name: viagem_id_viagem_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.viagem ALTER COLUMN id_viagem ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.viagem_id_viagem_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: viajante; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.viajante (
    id_viajante integer NOT NULL,
    nome character varying(100) NOT NULL,
    tipo_documento character varying(30)
);


ALTER TABLE public.viajante OWNER TO postgres;

--
-- Name: viajante_id_viajante_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.viajante ALTER COLUMN id_viajante ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.viajante_id_viajante_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: vw_despesas_detalhadas; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.vw_despesas_detalhadas AS
 SELECT d.id_despesas,
    d.id_viagem,
    v.nome AS viagem,
    d.nome AS despesa,
    d.valor,
        CASE
            WHEN (t.id_despesas IS NOT NULL) THEN 'Transporte'::text
            WHEN (h.id_despesas IS NOT NULL) THEN 'Hospedagem'::text
            ELSE 'Outra'::text
        END AS categoria
   FROM (((public.despesas d
     JOIN public.viagem v ON ((v.id_viagem = d.id_viagem)))
     LEFT JOIN public.transporte t ON ((t.id_despesas = d.id_despesas)))
     LEFT JOIN public.hospedagem h ON ((h.id_despesas = d.id_despesas)));


ALTER VIEW public.vw_despesas_detalhadas OWNER TO postgres;

--
-- Name: vw_orcamento_viagem; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.vw_orcamento_viagem AS
 SELECT v.id_viagem,
    v.nome AS viagem,
    v.orcamento,
    COALESCE(sum(d.valor), (0)::numeric) AS total_despesas,
    (v.orcamento - COALESCE(sum(d.valor), (0)::numeric)) AS saldo,
        CASE
            WHEN ((v.orcamento IS NULL) OR (v.orcamento = (0)::numeric)) THEN NULL::numeric
            ELSE round(((COALESCE(sum(d.valor), (0)::numeric) * (100)::numeric) / v.orcamento), 1)
        END AS percentual_usado,
        CASE
            WHEN (v.orcamento IS NULL) THEN 'Sem orçamento'::text
            WHEN (COALESCE(sum(d.valor), (0)::numeric) > v.orcamento) THEN 'Orçamento excedido'::text
            ELSE 'Dentro do orçamento'::text
        END AS situacao
   FROM (public.viagem v
     LEFT JOIN public.despesas d ON ((d.id_viagem = v.id_viagem)))
  GROUP BY v.id_viagem, v.nome, v.orcamento;


ALTER VIEW public.vw_orcamento_viagem OWNER TO postgres;

--
-- Name: vw_resumo_viagem; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.vw_resumo_viagem AS
 SELECT id_viagem,
    nome AS viagem,
    data_inicio,
    data_fim,
    ((data_fim - data_inicio) + 1) AS dias,
    ( SELECT count(*) AS count
           FROM public.reserva r
          WHERE (r.id_viagem = v.id_viagem)) AS viajantes,
    ( SELECT count(*) AS count
           FROM public.destino_via dv
          WHERE (dv.id_viagem = v.id_viagem)) AS destinos,
    ( SELECT count(*) AS count
           FROM public.passeio_viaj pv
          WHERE (pv.id_viagem = v.id_viagem)) AS passeios
   FROM public.viagem v;


ALTER VIEW public.vw_resumo_viagem OWNER TO postgres;

--
-- Name: vw_roteiro_diario; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.vw_roteiro_diario AS
 SELECT pv.id_viagem,
    pv.data_inicio AS dia,
    pv.turno,
    NULL::time without time zone AS horario,
    'Passeio'::text AS tipo,
    (((p.nome)::text || ' - '::text) || (de.cidade)::text) AS descricao
   FROM ((public.passeio_viaj pv
     JOIN public.passeios p ON ((p.id_passeio = pv.id_passeio)))
     JOIN public.destinos de ON ((de.id_destino = p.id_destino)))
UNION ALL
 SELECT d.id_viagem,
    (t.data_hora_partida)::date AS dia,
        CASE
            WHEN (EXTRACT(hour FROM t.data_hora_partida) < (12)::numeric) THEN 'Manhã'::text
            WHEN (EXTRACT(hour FROM t.data_hora_partida) < (18)::numeric) THEN 'Tarde'::text
            ELSE 'Noite'::text
        END AS turno,
    (t.data_hora_partida)::time without time zone AS horario,
    'Transporte'::text AS tipo,
    (((((COALESCE(t.tipo, 'Transporte'::character varying))::text || ': '::text) || (COALESCE(t.loc_origem, '?'::character varying))::text) || ' -> '::text) || (COALESCE(t.loc_destino, '?'::character varying))::text) AS descricao
   FROM (public.transporte t
     JOIN public.despesas d ON ((d.id_despesas = t.id_despesas)))
UNION ALL
 SELECT d.id_viagem,
    h.data_entrada AS dia,
    'Tarde'::character varying AS turno,
    NULL::time without time zone AS horario,
    'Check-in'::text AS tipo,
    (((COALESCE(h.nome_local, 'Hospedagem'::character varying))::text || ' - '::text) || (de.cidade)::text) AS descricao
   FROM ((public.hospedagem h
     JOIN public.despesas d ON ((d.id_despesas = h.id_despesas)))
     JOIN public.destinos de ON ((de.id_destino = h.id_destino)))
UNION ALL
 SELECT d.id_viagem,
    h.data_saida AS dia,
    'Manhã'::character varying AS turno,
    NULL::time without time zone AS horario,
    'Check-out'::text AS tipo,
    (((COALESCE(h.nome_local, 'Hospedagem'::character varying))::text || ' - '::text) || (de.cidade)::text) AS descricao
   FROM ((public.hospedagem h
     JOIN public.despesas d ON ((d.id_despesas = h.id_despesas)))
     JOIN public.destinos de ON ((de.id_destino = h.id_destino)));


ALTER VIEW public.vw_roteiro_diario OWNER TO postgres;

--
-- Data for Name: despesas; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.despesas (id_despesas, nome, valor, id_viagem) FROM stdin;
401	Passagem aérea (ida)	1420.00	101
402	Hospedagem Manaus	1200.00	101
403	Transporte rodoviário	180.00	102
404	Hospedagem Ouro Preto	650.00	102
405	Passagem aérea	950.00	103
406	Hospedagem Rio	1100.00	103
407	Transporte 4x4	850.00	104
408	Pousada Jalapão	900.00	104
409	Passagem aérea (volta)	1380.00	101
410	Alimentação	600.00	101
411	Ônibus BH - Tiradentes	140.00	105
412	Pousada Tiradentes	560.00	105
413	Festival gastronômico	250.00	105
\.


--
-- Data for Name: destino_via; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.destino_via (id_viagem, id_destino, data_inicio, data_fim) FROM stdin;
101	301	2027-01-11	2027-01-19
102	302	2027-02-10	2027-02-13
102	306	2027-02-13	2027-02-15
103	303	2027-03-05	2027-03-10
104	304	2027-07-01	2027-07-08
105	305	2027-04-16	2027-04-18
\.


--
-- Data for Name: destinos; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.destinos (id_destino, cidade, estado, pais) FROM stdin;
301	Manaus	Amazonas	Brasil
302	Ouro Preto	Minas Gerais	Brasil
303	Rio de Janeiro	Rio de Janeiro	Brasil
304	Mateiros	Tocantins	Brasil
305	Tiradentes	Minas Gerais	Brasil
306	Mariana	Minas Gerais	Brasil
\.


--
-- Data for Name: hospedagem; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.hospedagem (id_despesas, nome_local, tipo, data_entrada, data_saida, id_destino) FROM stdin;
402	Hotel Saint Paul	Hotel	2027-01-11	2027-01-19	301
404	Pousada Imperial	Pousada	2027-02-10	2027-02-15	302
406	Hotel Atlântico	Hotel	2027-03-05	2027-03-10	303
408	Pousada Cerrado	Pousada	2027-07-01	2027-07-08	304
412	Pousada do Largo	Pousada	2027-04-16	2027-04-18	305
\.


--
-- Data for Name: passeio_viaj; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.passeio_viaj (id_viagem, id_passeio, data_inicio, data_fim, turno) FROM stdin;
101	201	2027-01-12	2027-01-12	Manhã
101	202	2027-01-14	2027-01-14	Manhã
102	203	2027-02-11	2027-02-11	Tarde
102	208	2027-02-14	2027-02-14	Manhã
103	204	2027-03-06	2027-03-06	Manhã
103	209	2027-03-06	2027-03-06	Tarde
104	205	2027-07-03	2027-07-03	Tarde
104	206	2027-07-04	2027-07-04	Manhã
105	207	2027-04-17	2027-04-17	Manhã
\.


--
-- Data for Name: passeios; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.passeios (id_passeio, nome, descricao, id_destino) FROM stdin;
201	Teatro Amazonas	Visita guiada ao teatro	301
202	Encontro das Águas	Passeio de barco	301
203	Museu da Inconfidência	Visita histórica	302
204	Cristo Redentor	Visita ao monumento	303
205	Dunas do Jalapão	Caminhada e contemplação	304
206	Fervedouro	Banho em nascente de água	304
207	Maria Fumaça	Passeio de trem até São João	305
208	Mina da Passagem	Descida à mina de ouro	306
209	Pão de Açúcar	Bondinho e mirante	303
\.


--
-- Data for Name: reserva; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.reserva (id_viajante, id_viagem) FROM stdin;
1	101
2	101
3	102
4	103
5	104
1	104
6	105
7	105
3	105
\.


--
-- Data for Name: transporte; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.transporte (id_despesas, tipo, data_hora_partida, data_hora_chegada, loc_origem, loc_destino, nome_empresa) FROM stdin;
401	Avião	2027-01-11 08:00:00	2027-01-11 11:00:00	Belo Horizonte	Manaus	Azul
403	Ônibus	2027-02-10 07:00:00	2027-02-10 09:30:00	Belo Horizonte	Ouro Preto	Viação Pássaro Verde
405	Avião	2027-03-05 09:00:00	2027-03-05 10:10:00	Belo Horizonte	Rio de Janeiro	GOL
407	4x4	2027-07-01 08:00:00	2027-07-01 14:00:00	Palmas	Mateiros	Jalapão Turismo
409	Avião	2027-01-19 15:00:00	2027-01-19 19:30:00	Manaus	Belo Horizonte	Azul
411	Ônibus	2027-04-16 06:30:00	2027-04-16 10:00:00	Belo Horizonte	Tiradentes	Sandra
\.


--
-- Data for Name: viagem; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.viagem (id_viagem, nome, data_inicio, data_fim, orcamento) FROM stdin;
102	Cidades Históricas	2027-02-10	2027-02-15	2500.00
103	Carnaval no Rio	2027-03-05	2027-03-10	3500.00
104	Jalapão	2027-07-01	2027-07-08	6000.00
105	Fim de semana em Tiradentes	2027-04-16	2027-04-18	800.00
101	Férias em Manaus	2027-01-11	2027-01-19	5000.00
\.


--
-- Data for Name: viajante; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.viajante (id_viajante, nome, tipo_documento) FROM stdin;
1	Angélica	Passaporte
2	Caique	CNH
3	Eduardo	Passaporte
4	Bruno	CNH
5	Cristiano	Passaporte
6	Larissa	RG
7	Marcos	RG
\.


--
-- Name: despesas_id_despesas_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.despesas_id_despesas_seq', 413, true);


--
-- Name: destinos_id_destino_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.destinos_id_destino_seq', 306, true);


--
-- Name: passeios_id_passeio_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.passeios_id_passeio_seq', 209, true);


--
-- Name: viagem_id_viagem_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.viagem_id_viagem_seq', 105, true);


--
-- Name: viajante_id_viajante_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.viajante_id_viajante_seq', 7, true);


--
-- Name: despesas despesas_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.despesas
    ADD CONSTRAINT despesas_pkey PRIMARY KEY (id_despesas);


--
-- Name: destino_via destino_via_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.destino_via
    ADD CONSTRAINT destino_via_pkey PRIMARY KEY (id_viagem, id_destino);


--
-- Name: destinos destinos_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.destinos
    ADD CONSTRAINT destinos_pkey PRIMARY KEY (id_destino);


--
-- Name: hospedagem hospedagem_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hospedagem
    ADD CONSTRAINT hospedagem_pkey PRIMARY KEY (id_despesas);


--
-- Name: passeio_viaj passeio_viaj_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.passeio_viaj
    ADD CONSTRAINT passeio_viaj_pkey PRIMARY KEY (id_viagem, id_passeio);


--
-- Name: passeios passeios_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.passeios
    ADD CONSTRAINT passeios_pkey PRIMARY KEY (id_passeio);


--
-- Name: reserva reserva_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.reserva
    ADD CONSTRAINT reserva_pkey PRIMARY KEY (id_viajante, id_viagem);


--
-- Name: transporte transporte_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transporte
    ADD CONSTRAINT transporte_pkey PRIMARY KEY (id_despesas);


--
-- Name: passeio_viaj uq_passeio_data_turno; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.passeio_viaj
    ADD CONSTRAINT uq_passeio_data_turno UNIQUE (id_viagem, data_inicio, turno);


--
-- Name: viagem viagem_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.viagem
    ADD CONSTRAINT viagem_pkey PRIMARY KEY (id_viagem);


--
-- Name: viajante viajante_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.viajante
    ADD CONSTRAINT viajante_pkey PRIMARY KEY (id_viajante);


--
-- Name: hospedagem trg_especializacao_hospedagem; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_especializacao_hospedagem BEFORE INSERT OR UPDATE OF id_despesas ON public.hospedagem FOR EACH ROW EXECUTE FUNCTION public.validar_especializacao_despesa();


--
-- Name: transporte trg_especializacao_transporte; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_especializacao_transporte BEFORE INSERT OR UPDATE OF id_despesas ON public.transporte FOR EACH ROW EXECUTE FUNCTION public.validar_especializacao_despesa();


--
-- Name: destino_via trg_proteger_destino_viagem; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_proteger_destino_viagem BEFORE DELETE OR UPDATE OF id_viagem, id_destino ON public.destino_via FOR EACH ROW EXECUTE FUNCTION public.proteger_destino_viagem();


--
-- Name: passeios trg_proteger_passeio_destino; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_proteger_passeio_destino BEFORE UPDATE OF id_destino ON public.passeios FOR EACH ROW EXECUTE FUNCTION public.proteger_passeio_destino();


--
-- Name: viagem trg_validar_alteracao_periodo_viagem; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_alteracao_periodo_viagem BEFORE UPDATE OF data_inicio, data_fim ON public.viagem FOR EACH ROW EXECUTE FUNCTION public.validar_alteracao_periodo_viagem();


--
-- Name: hospedagem trg_validar_destino_hospedagem; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_destino_hospedagem BEFORE INSERT OR UPDATE ON public.hospedagem FOR EACH ROW EXECUTE FUNCTION public.validar_destino_hospedagem();


--
-- Name: passeio_viaj trg_validar_destino_passeio; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_destino_passeio BEFORE INSERT OR UPDATE ON public.passeio_viaj FOR EACH ROW EXECUTE FUNCTION public.validar_destino_passeio();


--
-- Name: destino_via trg_validar_periodo_destino_via; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_periodo_destino_via BEFORE INSERT OR UPDATE ON public.destino_via FOR EACH ROW EXECUTE FUNCTION public.validar_periodo_destino_via();


--
-- Name: hospedagem trg_validar_periodo_hospedagem; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_periodo_hospedagem BEFORE INSERT OR UPDATE ON public.hospedagem FOR EACH ROW EXECUTE FUNCTION public.validar_periodo_hospedagem();


--
-- Name: passeio_viaj trg_validar_periodo_passeio; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_periodo_passeio BEFORE INSERT OR UPDATE ON public.passeio_viaj FOR EACH ROW EXECUTE FUNCTION public.validar_periodo_passeio();


--
-- Name: transporte trg_validar_periodo_transporte; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_periodo_transporte BEFORE INSERT OR UPDATE ON public.transporte FOR EACH ROW EXECUTE FUNCTION public.validar_periodo_transporte();


--
-- Name: despesas trg_validar_viagem_despesa; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_validar_viagem_despesa BEFORE UPDATE OF id_viagem ON public.despesas FOR EACH ROW EXECUTE FUNCTION public.validar_viagem_despesa();


--
-- Name: despesas despesas_id_viagem_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.despesas
    ADD CONSTRAINT despesas_id_viagem_fkey FOREIGN KEY (id_viagem) REFERENCES public.viagem(id_viagem) ON DELETE CASCADE;


--
-- Name: destino_via destino_via_id_destino_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.destino_via
    ADD CONSTRAINT destino_via_id_destino_fkey FOREIGN KEY (id_destino) REFERENCES public.destinos(id_destino);


--
-- Name: destino_via destino_via_id_viagem_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.destino_via
    ADD CONSTRAINT destino_via_id_viagem_fkey FOREIGN KEY (id_viagem) REFERENCES public.viagem(id_viagem) ON DELETE CASCADE;


--
-- Name: hospedagem hospedagem_id_despesas_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hospedagem
    ADD CONSTRAINT hospedagem_id_despesas_fkey FOREIGN KEY (id_despesas) REFERENCES public.despesas(id_despesas) ON DELETE CASCADE;


--
-- Name: hospedagem hospedagem_id_destino_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hospedagem
    ADD CONSTRAINT hospedagem_id_destino_fkey FOREIGN KEY (id_destino) REFERENCES public.destinos(id_destino);


--
-- Name: passeio_viaj passeio_viaj_id_passeio_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.passeio_viaj
    ADD CONSTRAINT passeio_viaj_id_passeio_fkey FOREIGN KEY (id_passeio) REFERENCES public.passeios(id_passeio);


--
-- Name: passeio_viaj passeio_viaj_id_viagem_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.passeio_viaj
    ADD CONSTRAINT passeio_viaj_id_viagem_fkey FOREIGN KEY (id_viagem) REFERENCES public.viagem(id_viagem) ON DELETE CASCADE;


--
-- Name: passeios passeios_id_destino_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.passeios
    ADD CONSTRAINT passeios_id_destino_fkey FOREIGN KEY (id_destino) REFERENCES public.destinos(id_destino);


--
-- Name: reserva reserva_id_viagem_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.reserva
    ADD CONSTRAINT reserva_id_viagem_fkey FOREIGN KEY (id_viagem) REFERENCES public.viagem(id_viagem) ON DELETE CASCADE;


--
-- Name: reserva reserva_id_viajante_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.reserva
    ADD CONSTRAINT reserva_id_viajante_fkey FOREIGN KEY (id_viajante) REFERENCES public.viajante(id_viajante) ON DELETE CASCADE;


--
-- Name: transporte transporte_id_despesas_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transporte
    ADD CONSTRAINT transporte_id_despesas_fkey FOREIGN KEY (id_despesas) REFERENCES public.despesas(id_despesas) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict gektKuXwnatvhagreZxRtEBzLW9fYQGiqJBz9iJVlNevuHuQVrAXsv6earbo8ng

