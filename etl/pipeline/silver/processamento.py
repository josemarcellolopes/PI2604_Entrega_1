"""SILVER: lê a bronze, aplica limpeza/tipagem/validação/deduplicação e grava em anp_silver."""
from __future__ import annotations

import logging

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from pipeline.common import mysql
from pipeline.common.auditoria import registrar_etapa, registrar_verificacao
from pipeline.common.spark import gravar_tabela, ler_tabela
from pipeline.config import CONFIG
from pipeline.silver import transformacoes as T

log = logging.getLogger(__name__)
TABELA = "precos_combustiveis"
TABELA_REJ = "registros_rejeitados"
TAXA_REJEICAO_MAX = 0.05  # acima de 5% dispara alerta de qualidade

COLUNAS_SILVER = [
    "id_registro", "data_coleta", "regiao_sigla", "regiao_nome", "uf_sigla", "uf_nome", "municipio",
    "cnpj_revenda", "razao_social", "endereco", "bairro", "cep", "produto", "categoria_produto",
    "unidade_medida", "bandeira", "tipo_bandeira", "valor_venda", "valor_compra", "flag_outlier",
    "_periodo", "_dt_processamento",
]


def executar(spark: SparkSession, id_lote: str) -> None:
    with registrar_etapa(id_lote, "silver", f"{CONFIG.db_silver}.{TABELA}") as m:
        periodos = [r[0] for r in mysql.consultar(
            "SELECT DISTINCT _periodo FROM precos_combustiveis_raw ORDER BY 1", database=CONFIG.db_bronze)]
        if not periodos:
            raise RuntimeError("Camada bronze vazia. Execute as etapas extract e bronze.")
        bronze = ler_tabela(spark, CONFIG.db_bronze, "precos_combustiveis_raw",
                            predicados=[f"_periodo = '{p}'" for p in periodos])

        padronizado = T.motivo_rejeicao(T.padronizar(bronze)).cache()
        m.lidas = padronizado.count()

        validos = padronizado.filter(F.col("motivo_rejeicao").isNull())
        invalidos = padronizado.filter(F.col("motivo_rejeicao").isNotNull())
        unicos, duplicados = T.deduplicar(validos)

        agora = F.date_trunc("second", F.current_timestamp())
        silver = (
            T.marcar_outliers(unicos)
            .withColumn("id_registro", F.xxhash64("cnpj_revenda", "produto", "data_coleta"))
            .withColumn("_dt_processamento", agora)
            .select(*COLUNAS_SILVER)
            .cache()
        )
        rejeitados = invalidos.unionByName(duplicados).select(
            "motivo_rejeicao", "_hash_linha", "_periodo",
            F.col("_cnpj_orig").alias("cnpj_revenda"), F.col("_produto_orig").alias("produto"),
            F.col("_data_orig").alias("data_coleta"), F.col("_valor_orig").alias("valor_venda"),
            agora.alias("_dt_processamento"),
        ).cache()

        qtd_silver, qtd_rej = silver.count(), rejeitados.count()
        m.gravadas, m.rejeitadas = qtd_silver, qtd_rej

        # ---- verificações de qualidade antes da carga --------------------------------------
        registrar_verificacao(id_lote, "silver", "conservação: lidas = válidas + rejeitadas",
                              m.lidas == qtd_silver + qtd_rej, f"{m.lidas} = {qtd_silver} + {qtd_rej}")
        taxa = qtd_rej / m.lidas if m.lidas else 0
        registrar_verificacao(id_lote, "silver", f"taxa de rejeição <= {TAXA_REJEICAO_MAX:.0%}",
                              taxa <= TAXA_REJEICAO_MAX, f"{taxa:.2%}", severidade_falha="ALERTA")
        chaves = silver.select("id_registro").distinct().count()
        if not registrar_verificacao(id_lote, "silver", "unicidade de id_registro", chaves == qtd_silver,
                                     f"{chaves} / {qtd_silver}"):
            raise RuntimeError("Colisão de id_registro na silver - carga abortada.")
        outliers = silver.filter("flag_outlier = 1").count()
        registrar_verificacao(id_lote, "silver", "percentual de outliers (IQR) <= 5%",
                              outliers / max(qtd_silver, 1) <= 0.05,
                              f"{outliers} ({outliers / max(qtd_silver, 1):.2%})", severidade_falha="ALERTA")
        for motivo, qtd in rejeitados.groupBy("motivo_rejeicao").count().collect():
            log.info("  rejeitados por %-25s %d", motivo, qtd)

        # ---- carga (full refresh da silver a partir de toda a bronze) ------------------------
        mysql.truncar(CONFIG.db_silver, [TABELA, TABELA_REJ])
        gravar_tabela(silver, CONFIG.db_silver, TABELA)
        gravar_tabela(rejeitados, CONFIG.db_silver, TABELA_REJ)

        padronizado.unpersist(); silver.unpersist(); rejeitados.unpersist()
