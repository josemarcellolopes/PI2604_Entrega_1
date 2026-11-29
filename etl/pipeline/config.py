"""Configurações centrais do pipeline (lidas de variáveis de ambiente)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_list(nome: str, padrao: str) -> list[str]:
    return [p.strip() for p in os.getenv(nome, padrao).split(",") if p.strip()]


# -----------------------------------------------------------------------------
# Fonte de dados: ANP - Série Histórica de Preços de Combustíveis (automotivos)
# https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis
# -----------------------------------------------------------------------------
ANP_PAGINA_DATASET = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
    "serie-historica-de-precos-de-combustiveis"
)
ANP_URL_SEMESTRAL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
    "arquivos/shpc/dsas/ca/ca-{periodo}.zip"
)

# Layout oficial do arquivo (16 colunas, separador ';', decimal ',')
COLUNAS_ORIGEM = [
    "Regiao - Sigla", "Estado - Sigla", "Municipio", "Revenda", "CNPJ da Revenda",
    "Nome da Rua", "Numero Rua", "Complemento", "Bairro", "Cep", "Produto",
    "Data da Coleta", "Valor de Venda", "Valor de Compra", "Unidade de Medida", "Bandeira",
]
COLUNAS_BRONZE = [
    "regiao_sigla", "estado_sigla", "municipio", "revenda", "cnpj_revenda",
    "nome_rua", "numero_rua", "complemento", "bairro", "cep", "produto",
    "data_coleta", "valor_venda", "valor_compra", "unidade_medida", "bandeira",
]


@dataclass(frozen=True)
class Config:
    periodos: list[str] = field(default_factory=lambda: _env_list("ANP_PERIODOS", "2025-01,2025-02"))
    dir_dados: Path = Path(os.getenv("DIR_DADOS", "/opt/pi/data"))

    spark_master: str = os.getenv("SPARK_MASTER_URL", "local[*]")
    spark_driver_memory: str = os.getenv("SPARK_DRIVER_MEMORY", "1g")
    spark_executor_memory: str = os.getenv("SPARK_EXECUTOR_MEMORY", "1g")
    spark_jars: str = os.getenv("SPARK_JARS", "/opt/jars/mysql-connector-j.jar")
    timezone: str = os.getenv("TZ", "America/Sao_Paulo")

    mysql_host: str = os.getenv("MYSQL_HOST", "localhost")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_user: str = os.getenv("MYSQL_USER", "etl_user")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "etl_pi2604")

    db_bronze: str = "anp_bronze"
    db_silver: str = "anp_silver"
    db_gold: str = "anp_gold"
    db_metadados: str = "anp_metadados"

    jdbc_batch_size: int = int(os.getenv("JDBC_BATCH_SIZE", "10000"))
    jdbc_particoes_escrita: int = int(os.getenv("JDBC_PARTICOES_ESCRITA", "4"))

    @property
    def dir_landing(self) -> Path:
        return self.dir_dados / "landing" / "anp_precos_combustiveis"

    def jdbc_url(self, database: str) -> str:
        params = (
            "useSSL=false&allowPublicKeyRetrieval=true&rewriteBatchedStatements=true"
            f"&useUnicode=true&characterEncoding=UTF-8&connectionTimeZone={self.timezone}"
        )
        return f"jdbc:mysql://{self.mysql_host}:{self.mysql_port}/{database}?{params}"


CONFIG = Config()
