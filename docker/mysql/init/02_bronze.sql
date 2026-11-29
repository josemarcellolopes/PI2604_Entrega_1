-- =============================================================================
-- 02 - Camada BRONZE: dado bruto, fiel à origem (todas as colunas como texto)
--      + metadados de linhagem (arquivo de origem, período, data de ingestão)
-- =============================================================================
USE anp_bronze;

CREATE TABLE IF NOT EXISTS precos_combustiveis_raw (
    regiao_sigla        VARCHAR(10),
    estado_sigla        VARCHAR(10),
    municipio           VARCHAR(150),
    revenda             VARCHAR(255),
    cnpj_revenda        VARCHAR(30),
    nome_rua            VARCHAR(255),
    numero_rua          VARCHAR(50),
    complemento         VARCHAR(255),
    bairro              VARCHAR(150),
    cep                 VARCHAR(20),
    produto             VARCHAR(60),
    data_coleta         VARCHAR(20),
    valor_venda         VARCHAR(20),
    valor_compra        VARCHAR(20),
    unidade_medida      VARCHAR(30),
    bandeira            VARCHAR(100),
    -- metadados de linhagem
    _periodo            VARCHAR(7)   NOT NULL COMMENT 'Semestre de referência (AAAA-SS)',
    _arquivo_origem     VARCHAR(255) NOT NULL,
    _url_origem         VARCHAR(500),
    _hash_linha         CHAR(64)     NOT NULL COMMENT 'SHA-256 da linha original',
    _dt_ingestao        DATETIME     NOT NULL,
    INDEX idx_bronze_periodo (_periodo)
) ENGINE=InnoDB COMMENT='Série histórica de preços de combustíveis automotivos - ANP (bruto)';
