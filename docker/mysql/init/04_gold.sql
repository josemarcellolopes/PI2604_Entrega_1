-- =============================================================================
-- 04 - Camada GOLD: Modelo Dimensional (esquema estrela - Kimball)
--      Grão da fato: 1 coleta de preço de 1 produto, em 1 revenda, em 1 dia.
-- =============================================================================
USE anp_gold;

CREATE TABLE IF NOT EXISTS dim_tempo (
    sk_tempo            INT          NOT NULL COMMENT 'AAAAMMDD',
    data                DATE         NOT NULL,
    dia                 TINYINT      NOT NULL,
    mes                 TINYINT      NOT NULL,
    nome_mes            VARCHAR(12)  NOT NULL,
    ano_mes             CHAR(7)      NOT NULL COMMENT 'AAAA-MM',
    trimestre           TINYINT      NOT NULL,
    semestre            TINYINT      NOT NULL,
    ano                 SMALLINT     NOT NULL,
    semana_ano          TINYINT      NOT NULL,
    dia_semana          TINYINT      NOT NULL COMMENT '1=domingo ... 7=sábado',
    nome_dia_semana     VARCHAR(15)  NOT NULL,
    fim_de_semana       TINYINT(1)   NOT NULL,
    PRIMARY KEY (sk_tempo),
    UNIQUE KEY uk_dim_tempo_data (data)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_produto (
    sk_produto          INT          NOT NULL,
    produto             VARCHAR(40)  NOT NULL,
    categoria_produto   VARCHAR(20)  NOT NULL,
    unidade_medida      VARCHAR(5)   NOT NULL,
    PRIMARY KEY (sk_produto),
    UNIQUE KEY uk_dim_produto (produto)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_localidade (
    sk_localidade       INT          NOT NULL,
    municipio           VARCHAR(150) NOT NULL,
    uf_sigla            CHAR(2)      NOT NULL,
    uf_nome             VARCHAR(40)  NOT NULL,
    regiao_sigla        CHAR(2)      NOT NULL,
    regiao_nome         VARCHAR(20)  NOT NULL,
    PRIMARY KEY (sk_localidade),
    UNIQUE KEY uk_dim_localidade (uf_sigla, municipio)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_bandeira (
    sk_bandeira         INT          NOT NULL,
    bandeira            VARCHAR(100) NOT NULL,
    tipo_bandeira       VARCHAR(20)  NOT NULL,
    PRIMARY KEY (sk_bandeira),
    UNIQUE KEY uk_dim_bandeira (bandeira)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_revenda (
    sk_revenda          INT          NOT NULL,
    cnpj_revenda        CHAR(14)     NOT NULL,
    cnpj_raiz           CHAR(8)      NOT NULL COMMENT 'Identifica o grupo econômico',
    razao_social        VARCHAR(255) NOT NULL,
    endereco            VARCHAR(400),
    bairro              VARCHAR(150),
    cep                 CHAR(8),
    sk_localidade       INT          NOT NULL,
    PRIMARY KEY (sk_revenda),
    UNIQUE KEY uk_dim_revenda (cnpj_revenda),
    CONSTRAINT fk_revenda_localidade FOREIGN KEY (sk_localidade) REFERENCES dim_localidade (sk_localidade)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fato_preco_combustivel (
    sk_tempo            INT           NOT NULL,
    sk_produto          INT           NOT NULL,
    sk_localidade       INT           NOT NULL,
    sk_revenda          INT           NOT NULL,
    sk_bandeira         INT           NOT NULL,
    valor_venda         DECIMAL(10,3) NOT NULL,
    valor_compra        DECIMAL(10,3) NULL,
    margem_bruta        DECIMAL(10,3) NULL COMMENT 'valor_venda - valor_compra',
    qtd_coleta          TINYINT       NOT NULL DEFAULT 1,
    flag_outlier        TINYINT(1)    NOT NULL DEFAULT 0,
    PRIMARY KEY (sk_tempo, sk_produto, sk_revenda),
    INDEX idx_fato_produto_tempo (sk_produto, sk_tempo),
    INDEX idx_fato_localidade (sk_localidade),
    INDEX idx_fato_bandeira (sk_bandeira),
    CONSTRAINT fk_fato_tempo      FOREIGN KEY (sk_tempo)      REFERENCES dim_tempo (sk_tempo),
    CONSTRAINT fk_fato_produto    FOREIGN KEY (sk_produto)    REFERENCES dim_produto (sk_produto),
    CONSTRAINT fk_fato_localidade FOREIGN KEY (sk_localidade) REFERENCES dim_localidade (sk_localidade),
    CONSTRAINT fk_fato_revenda    FOREIGN KEY (sk_revenda)    REFERENCES dim_revenda (sk_revenda),
    CONSTRAINT fk_fato_bandeira   FOREIGN KEY (sk_bandeira)   REFERENCES dim_bandeira (sk_bandeira)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabelas agregadas (data marts) para consumo rápido pelo BI
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS agg_preco_mensal_uf_produto (
    ano_mes             CHAR(7)       NOT NULL,
    uf_sigla            CHAR(2)       NOT NULL,
    regiao_sigla        CHAR(2)       NOT NULL,
    produto             VARCHAR(40)   NOT NULL,
    preco_medio         DECIMAL(10,3) NOT NULL,
    preco_mediano       DECIMAL(10,3) NOT NULL,
    preco_minimo        DECIMAL(10,3) NOT NULL,
    preco_maximo        DECIMAL(10,3) NOT NULL,
    desvio_padrao       DECIMAL(10,4) NULL,
    coef_variacao_pct   DECIMAL(8,2)  NULL,
    qtd_coletas         INT           NOT NULL,
    qtd_revendas        INT           NOT NULL,
    variacao_mensal_pct DECIMAL(8,2)  NULL COMMENT 'Variação do preço médio vs. mês anterior',
    PRIMARY KEY (ano_mes, uf_sigla, produto)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS agg_preco_mensal_bandeira (
    ano_mes             CHAR(7)       NOT NULL,
    bandeira            VARCHAR(100)  NOT NULL,
    tipo_bandeira       VARCHAR(20)   NOT NULL,
    produto             VARCHAR(40)   NOT NULL,
    preco_medio         DECIMAL(10,3) NOT NULL,
    margem_media        DECIMAL(10,3) NULL,
    qtd_coletas         INT           NOT NULL,
    qtd_revendas        INT           NOT NULL,
    PRIMARY KEY (ano_mes, bandeira, produto)
) ENGINE=InnoDB;
