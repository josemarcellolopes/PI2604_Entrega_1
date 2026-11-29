-- =============================================================================
-- 03 - Camada SILVER: dado limpo, tipado, padronizado, deduplicado e validado
-- =============================================================================
USE anp_silver;

CREATE TABLE IF NOT EXISTS precos_combustiveis (
    id_registro         BIGINT        NOT NULL,
    data_coleta         DATE          NOT NULL,
    regiao_sigla        CHAR(2)       NOT NULL,
    regiao_nome         VARCHAR(20)   NOT NULL,
    uf_sigla            CHAR(2)       NOT NULL,
    uf_nome             VARCHAR(40)   NOT NULL,
    municipio           VARCHAR(150)  NOT NULL,
    cnpj_revenda        CHAR(14)      NOT NULL,
    razao_social        VARCHAR(255)  NOT NULL,
    endereco            VARCHAR(400),
    bairro              VARCHAR(150),
    cep                 CHAR(8),
    produto             VARCHAR(40)   NOT NULL,
    categoria_produto   VARCHAR(20)   NOT NULL,
    unidade_medida      VARCHAR(5)    NOT NULL,
    bandeira            VARCHAR(100)  NOT NULL,
    tipo_bandeira       VARCHAR(20)   NOT NULL COMMENT 'BANDEIRADA | BANDEIRA BRANCA',
    valor_venda         DECIMAL(10,3) NOT NULL,
    valor_compra        DECIMAL(10,3) NULL,
    flag_outlier        TINYINT(1)    NOT NULL DEFAULT 0 COMMENT 'Preço fora da faixa IQR do produto/mês',
    _periodo            VARCHAR(7)    NOT NULL,
    _dt_processamento   DATETIME      NOT NULL,
    PRIMARY KEY (id_registro),
    UNIQUE KEY uk_silver_coleta (cnpj_revenda, produto, data_coleta),
    INDEX idx_silver_data (data_coleta),
    INDEX idx_silver_uf_prod (uf_sigla, produto)
) ENGINE=InnoDB;

-- Registros reprovados nas regras de qualidade (quarentena para auditoria)
CREATE TABLE IF NOT EXISTS registros_rejeitados (
    motivo_rejeicao     VARCHAR(100)  NOT NULL,
    _hash_linha         CHAR(64)      NOT NULL,
    _periodo            VARCHAR(7)    NOT NULL,
    cnpj_revenda        VARCHAR(30),
    produto             VARCHAR(60),
    data_coleta         VARCHAR(20),
    valor_venda         VARCHAR(20),
    _dt_processamento   DATETIME      NOT NULL,
    INDEX idx_rej_motivo (motivo_rejeicao)
) ENGINE=InnoDB;
