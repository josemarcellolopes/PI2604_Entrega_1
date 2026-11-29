-- =============================================================================
-- PI - Apoio Decisório aos Negócios | Arquitetura Medalhão (Bronze/Silver/Gold)
-- 01 - Criação dos schemas (databases) e permissões
-- =============================================================================
CREATE DATABASE IF NOT EXISTS anp_bronze    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE IF NOT EXISTS anp_silver    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE IF NOT EXISTS anp_gold      CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE IF NOT EXISTS anp_metadados CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

-- Usuário do ETL (criado pelo entrypoint via MYSQL_USER) recebe acesso às camadas
GRANT ALL PRIVILEGES ON anp_bronze.*    TO 'etl_user'@'%';
GRANT ALL PRIVILEGES ON anp_silver.*    TO 'etl_user'@'%';
GRANT ALL PRIVILEGES ON anp_gold.*      TO 'etl_user'@'%';
GRANT ALL PRIVILEGES ON anp_metadados.* TO 'etl_user'@'%';

-- Usuário somente leitura para a ferramenta de BI (consome apenas a camada gold)
CREATE USER IF NOT EXISTS 'bi_reader'@'%' IDENTIFIED BY 'bi_pi2604';
GRANT SELECT ON anp_gold.* TO 'bi_reader'@'%';

FLUSH PRIVILEGES;
