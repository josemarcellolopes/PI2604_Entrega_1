"""GOLD: constrói o modelo dimensional (esquema estrela) e os agregados a partir da silver.

Dimensões: dim_tempo, dim_produto, dim_localidade, dim_bandeira, dim_revenda
Fato:      fato_preco_combustivel (grão: coleta de 1 produto, em 1 revenda, em 1 dia)
Agregados: agg_preco_mensal_uf_produto, agg_preco_mensal_bandeira
"""
from __future__ import annotations

import logging

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from pipeline.common import mysql
from pipeline.common.auditoria import registrar_etapa, registrar_verificacao
from pipeline.common.spark import gravar_tabela, ler_tabela
from pipeline.config import CONFIG

log = logging.getLogger(__name__)

MESES = ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO",
         "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"]
DIAS = ["DOMINGO", "SEGUNDA-FEIRA", "TERÇA-FEIRA", "QUARTA-FEIRA", "QUINTA-FEIRA", "SEXTA-FEIRA", "SÁBADO"]

TABELAS_GOLD = ["fato_preco_combustivel", "dim_revenda", "dim_tempo", "dim_produto",
                "dim_localidade", "dim_bandeira", "agg_preco_mensal_uf_produto", "agg_preco_mensal_bandeira"]


def _sk(df: DataFrame, nome: str, ordem: list[str]) -> DataFrame:
    """Chave substituta sequencial e determinística (ordenada pela chave natural)."""
    return df.withColumn(nome, F.row_number().over(Window.orderBy(*ordem)).cast("int"))


def dim_tempo(silver: DataFrame) -> DataFrame:
    lim = silver.agg(F.min("data_coleta").alias("ini"), F.max("data_coleta").alias("fim"))
    datas = lim.select(F.explode(F.sequence("ini", "fim", F.expr("interval 1 day"))).alias("data"))
    nome_mes = F.element_at(F.array(*[F.lit(m) for m in MESES]), F.month("data"))
    nome_dia = F.element_at(F.array(*[F.lit(d) for d in DIAS]), F.dayofweek("data"))
    return datas.select(
        F.date_format("data", "yyyyMMdd").cast("int").alias("sk_tempo"),
        "data",
        F.dayofmonth("data").alias("dia"),
        F.month("data").alias("mes"),
        nome_mes.alias("nome_mes"),
        F.date_format("data", "yyyy-MM").alias("ano_mes"),
        F.quarter("data").alias("trimestre"),
        F.when(F.month("data") <= 6, 1).otherwise(2).alias("semestre"),
        F.year("data").alias("ano"),
        F.weekofyear("data").alias("semana_ano"),
        F.dayofweek("data").alias("dia_semana"),
        nome_dia.alias("nome_dia_semana"),
        F.dayofweek("data").isin(1, 7).cast("int").alias("fim_de_semana"),
    )


def dim_produto(silver: DataFrame) -> DataFrame:
    base = silver.select("produto", "categoria_produto", "unidade_medida").distinct()
    return _sk(base, "sk_produto", ["produto"]).select("sk_produto", "produto", "categoria_produto", "unidade_medida")


def dim_localidade(silver: DataFrame) -> DataFrame:
    base = silver.select("municipio", "uf_sigla", "uf_nome", "regiao_sigla", "regiao_nome").distinct()
    return _sk(base, "sk_localidade", ["uf_sigla", "municipio"]).select(
        "sk_localidade", "municipio", "uf_sigla", "uf_nome", "regiao_sigla", "regiao_nome")


def dim_bandeira(silver: DataFrame) -> DataFrame:
    base = silver.select("bandeira", "tipo_bandeira").distinct()
    return _sk(base, "sk_bandeira", ["bandeira"]).select("sk_bandeira", "bandeira", "tipo_bandeira")


def dim_revenda(silver: DataFrame, dim_loc: DataFrame) -> DataFrame:
    """SCD tipo 1: mantém os atributos da coleta mais recente de cada CNPJ."""
    w = Window.partitionBy("cnpj_revenda").orderBy(F.col("data_coleta").desc(), F.col("id_registro"))
    ultimo = silver.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1")
    base = ultimo.join(dim_loc.select("sk_localidade", "uf_sigla", "municipio"), ["uf_sigla", "municipio"])
    return _sk(base, "sk_revenda", ["cnpj_revenda"]).select(
        "sk_revenda", "cnpj_revenda", F.substring("cnpj_revenda", 1, 8).alias("cnpj_raiz"),
        "razao_social", "endereco", "bairro", "cep", "sk_localidade")


def fato(silver: DataFrame, d_prod, d_loc, d_band, d_rev) -> DataFrame:
    return (
        silver
        .join(F.broadcast(d_prod.select("sk_produto", "produto")), "produto")
        .join(F.broadcast(d_loc.select("sk_localidade", "uf_sigla", "municipio")), ["uf_sigla", "municipio"])
        .join(F.broadcast(d_band.select("sk_bandeira", "bandeira")), "bandeira")
        .join(d_rev.select("sk_revenda", "cnpj_revenda"), "cnpj_revenda")
        .select(
            F.date_format("data_coleta", "yyyyMMdd").cast("int").alias("sk_tempo"),
            "sk_produto", "sk_localidade", "sk_revenda", "sk_bandeira",
            "valor_venda", "valor_compra",
            (F.col("valor_venda") - F.col("valor_compra")).cast("decimal(10,3)").alias("margem_bruta"),
            F.lit(1).alias("qtd_coleta"),
            "flag_outlier",
        )
    )


def agg_mensal_uf_produto(silver: DataFrame) -> DataFrame:
    base = silver.filter("flag_outlier = 0").withColumn("ano_mes", F.date_format("data_coleta", "yyyy-MM"))
    agg = base.groupBy("ano_mes", "uf_sigla", "regiao_sigla", "produto").agg(
        F.avg("valor_venda").alias("preco_medio"),
        F.percentile_approx("valor_venda", 0.5, 1000).alias("preco_mediano"),
        F.min("valor_venda").alias("preco_minimo"),
        F.max("valor_venda").alias("preco_maximo"),
        F.stddev("valor_venda").alias("desvio_padrao"),
        F.count("*").alias("qtd_coletas"),
        F.countDistinct("cnpj_revenda").alias("qtd_revendas"),
    )
    w = Window.partitionBy("uf_sigla", "produto").orderBy("ano_mes")
    anterior = F.lag("preco_medio").over(w)
    return agg.select(
        "ano_mes", "uf_sigla", "regiao_sigla", "produto",
        F.round("preco_medio", 3).cast("decimal(10,3)").alias("preco_medio"),
        F.col("preco_mediano").cast("decimal(10,3)").alias("preco_mediano"),
        F.col("preco_minimo").cast("decimal(10,3)").alias("preco_minimo"),
        F.col("preco_maximo").cast("decimal(10,3)").alias("preco_maximo"),
        F.round("desvio_padrao", 4).cast("decimal(10,4)").alias("desvio_padrao"),
        F.round(F.col("desvio_padrao") / F.col("preco_medio") * 100, 2).cast("decimal(8,2)").alias("coef_variacao_pct"),
        "qtd_coletas", "qtd_revendas",
        F.round((F.col("preco_medio") / anterior - 1) * 100, 2).cast("decimal(8,2)").alias("variacao_mensal_pct"),
    )


def agg_mensal_bandeira(silver: DataFrame) -> DataFrame:
    base = silver.filter("flag_outlier = 0").withColumn("ano_mes", F.date_format("data_coleta", "yyyy-MM"))
    return base.groupBy("ano_mes", "bandeira", "tipo_bandeira", "produto").agg(
        F.round(F.avg("valor_venda"), 3).cast("decimal(10,3)").alias("preco_medio"),
        F.round(F.avg(F.col("valor_venda") - F.col("valor_compra")), 3).cast("decimal(10,3)").alias("margem_media"),
        F.count("*").alias("qtd_coletas"),
        F.countDistinct("cnpj_revenda").alias("qtd_revendas"),
    )


def executar(spark: SparkSession, id_lote: str) -> None:
    periodos = [r[0] for r in mysql.consultar(
        "SELECT DISTINCT _periodo FROM precos_combustiveis ORDER BY 1", database=CONFIG.db_silver)]
    if not periodos:
        raise RuntimeError("Camada silver vazia. Execute a etapa silver.")
    silver = ler_tabela(spark, CONFIG.db_silver, "precos_combustiveis",
                        predicados=[f"_periodo = '{p}'" for p in periodos]).cache()
    qtd_silver = silver.count()

    d_tempo = dim_tempo(silver).cache()
    d_prod = dim_produto(silver).cache()
    d_loc = dim_localidade(silver).cache()
    d_band = dim_bandeira(silver).cache()
    d_rev = dim_revenda(silver, d_loc).cache()
    f_preco = fato(silver, d_prod, d_loc, d_band, d_rev).cache()

    mysql.truncar(CONFIG.db_gold, TABELAS_GOLD)

    # Ordem de carga respeita as chaves estrangeiras: dimensões -> fato
    cargas = [
        ("dim_tempo", d_tempo), ("dim_produto", d_prod), ("dim_localidade", d_loc),
        ("dim_bandeira", d_band), ("dim_revenda", d_rev), ("fato_preco_combustivel", f_preco),
        ("agg_preco_mensal_uf_produto", agg_mensal_uf_produto(silver)),
        ("agg_preco_mensal_bandeira", agg_mensal_bandeira(silver)),
    ]
    for tabela, df in cargas:
        with registrar_etapa(id_lote, "gold", f"{CONFIG.db_gold}.{tabela}") as m:
            m.lidas = qtd_silver if tabela.startswith(("fato", "agg")) else None
            gravar_tabela(df, CONFIG.db_gold, tabela)
            m.gravadas = mysql.consultar(f"SELECT COUNT(*) FROM {tabela}", database=CONFIG.db_gold)[0][0]

    # ---- verificações de integridade do modelo dimensional -----------------------------------
    qtd_fato = mysql.consultar("SELECT COUNT(*) FROM fato_preco_combustivel", database=CONFIG.db_gold)[0][0]
    registrar_verificacao(id_lote, "gold", "fato contém todas as linhas da silver",
                          qtd_fato == qtd_silver, f"{qtd_fato} / {qtd_silver}")
    soma = mysql.consultar(
        "SELECT ROUND((SELECT SUM(valor_venda) FROM anp_silver.precos_combustiveis) - "
        "(SELECT SUM(valor_venda) FROM anp_gold.fato_preco_combustivel), 3)")[0][0]
    registrar_verificacao(id_lote, "gold", "reconciliação SUM(valor_venda) silver x fato", soma == 0, soma)
    orfas = mysql.consultar(
        "SELECT COUNT(*) FROM fato_preco_combustivel f LEFT JOIN dim_tempo t USING (sk_tempo) "
        "WHERE t.sk_tempo IS NULL", database=CONFIG.db_gold)[0][0]
    registrar_verificacao(id_lote, "gold", "fato sem chaves órfãs em dim_tempo", orfas == 0, orfas)

    for df in (silver, d_tempo, d_prod, d_loc, d_band, d_rev, f_preco):
        df.unpersist()
