-- =============================================================================
-- 05 - Metadados de execução (auditoria do ETL) e visões analíticas (gold)
-- =============================================================================
USE anp_metadados;

CREATE TABLE IF NOT EXISTS execucao_etl (
    id_execucao         BIGINT       NOT NULL AUTO_INCREMENT,
    id_lote             VARCHAR(40)  NOT NULL COMMENT 'Identificador da execução do pipeline',
    etapa               VARCHAR(30)  NOT NULL COMMENT 'extract | bronze | silver | gold',
    tabela_destino      VARCHAR(120),
    status              VARCHAR(15)  NOT NULL COMMENT 'SUCESSO | FALHA',
    qtd_linhas_lidas    BIGINT,
    qtd_linhas_gravadas BIGINT,
    qtd_linhas_rejeitadas BIGINT,
    dt_inicio           DATETIME     NOT NULL,
    dt_fim              DATETIME     NOT NULL,
    duracao_seg         DECIMAL(10,2),
    mensagem            TEXT,
    PRIMARY KEY (id_execucao),
    INDEX idx_exec_lote (id_lote)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS verificacao_qualidade (
    id_verificacao      BIGINT       NOT NULL AUTO_INCREMENT,
    id_lote             VARCHAR(40)  NOT NULL,
    camada              VARCHAR(10)  NOT NULL,
    regra               VARCHAR(120) NOT NULL,
    resultado           VARCHAR(10)  NOT NULL COMMENT 'OK | ALERTA | ERRO',
    valor_obtido        VARCHAR(120),
    dt_verificacao      DATETIME     NOT NULL,
    PRIMARY KEY (id_verificacao),
    INDEX idx_qual_lote (id_lote)
) ENGINE=InnoDB;

GRANT SELECT ON anp_metadados.* TO 'bi_reader'@'%';

-- -----------------------------------------------------------------------------
-- Visões analíticas da camada gold (respondem às perguntas de negócio)
-- -----------------------------------------------------------------------------
USE anp_gold;

-- Visão "achatada" da fato para ferramentas de BI
CREATE OR REPLACE VIEW vw_precos_detalhado AS
SELECT t.data, t.ano, t.mes, t.ano_mes, t.nome_dia_semana,
       p.produto, p.categoria_produto, p.unidade_medida,
       l.regiao_sigla, l.regiao_nome, l.uf_sigla, l.uf_nome, l.municipio,
       r.cnpj_revenda, r.razao_social,
       b.bandeira, b.tipo_bandeira,
       f.valor_venda, f.valor_compra, f.margem_bruta, f.flag_outlier
FROM fato_preco_combustivel f
JOIN dim_tempo      t ON t.sk_tempo      = f.sk_tempo
JOIN dim_produto    p ON p.sk_produto    = f.sk_produto
JOIN dim_localidade l ON l.sk_localidade = f.sk_localidade
JOIN dim_revenda    r ON r.sk_revenda    = f.sk_revenda
JOIN dim_bandeira   b ON b.sk_bandeira   = f.sk_bandeira;

-- Q1: Ranking de municípios mais caros/baratos por produto no último mês disponível
CREATE OR REPLACE VIEW vw_ranking_municipios_ultimo_mes AS
WITH ultimo AS (SELECT MAX(ano_mes) AS ano_mes FROM dim_tempo)
SELECT p.produto, l.uf_sigla, l.municipio,
       ROUND(AVG(f.valor_venda), 3) AS preco_medio,
       COUNT(*) AS qtd_coletas,
       RANK() OVER (PARTITION BY p.produto ORDER BY AVG(f.valor_venda) DESC) AS posicao_mais_caro
FROM fato_preco_combustivel f
JOIN dim_tempo t      ON t.sk_tempo = f.sk_tempo
JOIN dim_produto p    ON p.sk_produto = f.sk_produto
JOIN dim_localidade l ON l.sk_localidade = f.sk_localidade
JOIN ultimo u         ON u.ano_mes = t.ano_mes
WHERE f.flag_outlier = 0
GROUP BY p.produto, l.uf_sigla, l.municipio
HAVING COUNT(*) >= 5;

-- Q2: Paridade etanol/gasolina por UF (etanol compensa quando < 70%)
CREATE OR REPLACE VIEW vw_paridade_etanol_gasolina AS
SELECT e.ano_mes, e.uf_sigla, e.regiao_sigla,
       e.preco_medio AS preco_etanol,
       g.preco_medio AS preco_gasolina,
       ROUND(e.preco_medio / g.preco_medio * 100, 2) AS paridade_pct,
       CASE WHEN e.preco_medio / g.preco_medio < 0.70 THEN 'ETANOL COMPENSA'
            ELSE 'GASOLINA COMPENSA' END AS recomendacao
FROM agg_preco_mensal_uf_produto e
JOIN agg_preco_mensal_uf_produto g
  ON g.ano_mes = e.ano_mes AND g.uf_sigla = e.uf_sigla AND g.produto = 'GASOLINA'
WHERE e.produto = 'ETANOL';

-- Q3: Diferença de preço entre postos bandeirados e bandeira branca
CREATE OR REPLACE VIEW vw_bandeirada_vs_branca AS
SELECT ano_mes, produto,
       ROUND(AVG(CASE WHEN tipo_bandeira = 'BANDEIRADA'      THEN preco_medio END), 3) AS preco_bandeirada,
       ROUND(AVG(CASE WHEN tipo_bandeira = 'BANDEIRA BRANCA' THEN preco_medio END), 3) AS preco_branca
FROM agg_preco_mensal_bandeira
GROUP BY ano_mes, produto;
