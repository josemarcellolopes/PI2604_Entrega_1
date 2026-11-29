"""Criação da SparkSession e utilitários de leitura/escrita JDBC no MySQL."""
from __future__ import annotations

import logging

from pyspark.sql import DataFrame, SparkSession

from pipeline.config import CONFIG, Config

log = logging.getLogger(__name__)


def criar_spark(nome_app: str = "pi-anp-medalhao", cfg: Config = CONFIG) -> SparkSession:
    java_tz = f"-Duser.timezone={cfg.timezone}"
    spark = (
        SparkSession.builder.appName(nome_app)
        .master(cfg.spark_master)
        .config("spark.jars", cfg.spark_jars)
        .config("spark.driver.memory", cfg.spark_driver_memory)
        .config("spark.executor.memory", cfg.spark_executor_memory)
        .config("spark.driver.extraJavaOptions", java_tz)
        .config("spark.executor.extraJavaOptions", java_tz)
        .config("spark.sql.session.timeZone", cfg.timezone)
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.sql.legacy.timeParserPolicy", "CORRECTED")  # data inválida -> nulo
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    # Janelas sem partição são intencionais (chaves substitutas em dimensões pequenas)
    jvm = spark.sparkContext._jvm
    jvm.org.apache.logging.log4j.core.config.Configurator.setLevel(
        "org.apache.spark.sql.execution.window.WindowExec", jvm.org.apache.logging.log4j.Level.ERROR)
    log.info("SparkSession iniciada | master=%s | versão=%s", cfg.spark_master, spark.version)
    return spark


def _props(cfg: Config) -> dict[str, str]:
    return {
        "user": cfg.mysql_user,
        "password": cfg.mysql_password,
        "driver": "com.mysql.cj.jdbc.Driver",
    }


def ler_tabela(spark: SparkSession, database: str, tabela: str,
               predicados: list[str] | None = None, cfg: Config = CONFIG) -> DataFrame:
    """Lê uma tabela do MySQL. `predicados` paraleliza a leitura (1 partição por predicado)."""
    url = cfg.jdbc_url(database)
    if predicados:
        return spark.read.jdbc(url, tabela, predicates=predicados, properties=_props(cfg))
    return spark.read.jdbc(url, tabela, properties=_props(cfg))


def gravar_tabela(df: DataFrame, database: str, tabela: str, cfg: Config = CONFIG) -> None:
    """Grava em modo append (a tabela é criada pelo DDL e esvaziada antes, quando aplicável)."""
    (
        df.repartition(cfg.jdbc_particoes_escrita)
        .write.mode("append")
        .option("batchsize", cfg.jdbc_batch_size)
        .option("isolationLevel", "READ_COMMITTED")
        .jdbc(cfg.jdbc_url(database), tabela, properties=_props(cfg))
    )
