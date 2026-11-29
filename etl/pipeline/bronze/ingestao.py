"""BRONZE: ingestão do dado bruto no MySQL (anp_bronze.precos_combustiveis_raw).

Princípios da camada bronze:
  * fidelidade à origem — todas as colunas permanecem como texto, sem limpeza;
  * linhagem — cada linha recebe período, arquivo, URL, hash e data de ingestão;
  * idempotência — reprocessar um período substitui apenas as linhas daquele período.
"""
from __future__ import annotations

import logging

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from pipeline.common import mysql
from pipeline.common.auditoria import registrar_etapa, registrar_verificacao
from pipeline.common.spark import gravar_tabela
from pipeline.config import COLUNAS_BRONZE, CONFIG
from pipeline.extract.download_anp import carregar_manifesto

log = logging.getLogger(__name__)
TABELA = "precos_combustiveis_raw"

SCHEMA_ORIGEM = StructType([StructField(c, StringType(), True) for c in COLUNAS_BRONZE])


def ler_csv_periodo(spark: SparkSession, periodo: str) -> DataFrame:
    man = carregar_manifesto(periodo)
    caminho = CONFIG.dir_landing / f"periodo={periodo}" / man.arquivo_csv
    df = (
        spark.read.format("csv")
        .schema(SCHEMA_ORIGEM)              # nomes por posição: evita BOM/acentos no cabeçalho
        .option("header", "true")
        .option("sep", ";")
        .option("quote", '"')
        .option("escape", '"')
        .option("encoding", man.encoding)
        .option("mode", "PERMISSIVE")
        .load(str(caminho))
    )
    hash_linha = F.sha2(F.concat_ws("|", *[F.coalesce(F.col(c), F.lit("")) for c in COLUNAS_BRONZE]), 256)
    return (
        df.withColumn("_periodo", F.lit(periodo))
        .withColumn("_arquivo_origem", F.lit(man.arquivo_csv))
        .withColumn("_url_origem", F.lit(man.url))
        .withColumn("_hash_linha", hash_linha)
        .withColumn("_dt_ingestao", F.date_trunc("second", F.current_timestamp()))
    )


def executar(spark: SparkSession, id_lote: str, periodos: list[str]) -> None:
    for periodo in periodos:
        with registrar_etapa(id_lote, "bronze", f"{CONFIG.db_bronze}.{TABELA}[{periodo}]") as m:
            man = carregar_manifesto(periodo)
            df = ler_csv_periodo(spark, periodo).cache()
            qtd = df.count()
            m.lidas = man.qtd_linhas

            registrar_verificacao(id_lote, "bronze", f"[{periodo}] linhas Spark = linhas do arquivo",
                                  qtd == man.qtd_linhas, f"{qtd} / {man.qtd_linhas}")
            registrar_verificacao(id_lote, "bronze", f"[{periodo}] arquivo não vazio", qtd > 0, qtd)

            removidas = mysql.executar(f"DELETE FROM {TABELA} WHERE _periodo = %s", (periodo,),
                                       database=CONFIG.db_bronze)
            if removidas:
                log.info("Reprocessamento: %d linhas anteriores do período %s removidas.", removidas, periodo)

            gravar_tabela(df, CONFIG.db_bronze, TABELA)
            gravadas = mysql.consultar(f"SELECT COUNT(*) FROM {TABELA} WHERE _periodo = %s", (periodo,),
                                       database=CONFIG.db_bronze)[0][0]
            m.gravadas = gravadas
            registrar_verificacao(id_lote, "bronze", f"[{periodo}] linhas gravadas = linhas lidas",
                                  gravadas == qtd, f"{gravadas} / {qtd}")
            df.unpersist()
