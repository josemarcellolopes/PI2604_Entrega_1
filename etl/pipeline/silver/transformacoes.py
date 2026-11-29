"""Regras de transformação e qualidade da camada SILVER (funções puras, testáveis)."""
from __future__ import annotations

from itertools import chain

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

REGIOES = {"N": "NORTE", "NE": "NORDESTE", "CO": "CENTRO-OESTE", "SE": "SUDESTE", "S": "SUL"}

UFS = {
    "AC": "ACRE", "AL": "ALAGOAS", "AP": "AMAPÁ", "AM": "AMAZONAS", "BA": "BAHIA", "CE": "CEARÁ",
    "DF": "DISTRITO FEDERAL", "ES": "ESPÍRITO SANTO", "GO": "GOIÁS", "MA": "MARANHÃO",
    "MT": "MATO GROSSO", "MS": "MATO GROSSO DO SUL", "MG": "MINAS GERAIS", "PA": "PARÁ",
    "PB": "PARAÍBA", "PR": "PARANÁ", "PE": "PERNAMBUCO", "PI": "PIAUÍ", "RJ": "RIO DE JANEIRO",
    "RN": "RIO GRANDE DO NORTE", "RS": "RIO GRANDE DO SUL", "RO": "RONDÔNIA", "RR": "RORAIMA",
    "SC": "SANTA CATARINA", "SP": "SÃO PAULO", "SE": "SERGIPE", "TO": "TOCANTINS",
}

CATEGORIA_PRODUTO = {
    "GASOLINA": "GASOLINA", "GASOLINA ADITIVADA": "GASOLINA",
    "ETANOL": "ETANOL",
    "DIESEL": "DIESEL", "DIESEL S10": "DIESEL", "DIESEL S500": "DIESEL",
    "GNV": "GNV",
}

# Faixa fisicamente plausível de preço (R$) — fora disso o registro é rejeitado
PRECO_MINIMO, PRECO_MAXIMO = 1.0, 20.0


def _mapa(d: dict[str, str]) -> Column:
    return F.create_map(*[F.lit(x) for x in chain(*d.items())])


def _texto(c: str) -> Column:
    """trim + maiúsculas + espaços múltiplos colapsados; vazio vira nulo."""
    v = F.upper(F.trim(F.regexp_replace(F.col(c), r"\s+", " ")))
    return F.when(v == "", None).otherwise(v)


def _decimal_br(c: str) -> Column:
    """'6,69' -> 6.690 (DECIMAL 10,3). Valores não numéricos viram nulo."""
    bruto = F.trim(F.col(c))
    # formato BR ("1.234,56"): remove milhar e troca vírgula; sem vírgula, mantém o ponto decimal
    v = F.when(bruto.contains(","), F.regexp_replace(F.regexp_replace(bruto, r"\.", ""), ",", ".")) \
         .otherwise(bruto)
    return F.when(v.rlike(r"^-?\d+(\.\d+)?$"), v.cast("decimal(10,3)"))


def padronizar(df: DataFrame) -> DataFrame:
    """Tipagem, limpeza e enriquecimento (sem remover linhas)."""
    cnpj = F.regexp_replace(F.col("cnpj_revenda"), r"\D", "")
    cep = F.regexp_replace(F.col("cep"), r"\D", "")
    unidade = F.lower(F.col("unidade_medida"))
    bandeira = F.coalesce(_texto("bandeira"), F.lit("NÃO INFORMADA"))
    valor_compra = _decimal_br("valor_compra")

    return df.select(
        F.to_date(F.trim("data_coleta"), "dd/MM/yyyy").alias("data_coleta"),
        _texto("regiao_sigla").alias("regiao_sigla"),
        _texto("estado_sigla").alias("uf_sigla"),
        _texto("municipio").alias("municipio"),
        F.when(F.length(cnpj) > 0, F.lpad(cnpj, 14, "0")).alias("cnpj_revenda"),
        _texto("revenda").alias("razao_social"),
        F.concat_ws(", ", _texto("nome_rua"), _texto("numero_rua"), _texto("complemento")).alias("endereco"),
        _texto("bairro").alias("bairro"),
        F.when(F.length(cep) == 8, cep).alias("cep"),
        _texto("produto").alias("produto"),
        F.when(unidade.contains("litro"), "L").when(unidade.rlike("m(3|³)"), "M3").alias("unidade_medida"),
        bandeira.alias("bandeira"),
        F.when(bandeira == "BRANCA", "BANDEIRA BRANCA").otherwise("BANDEIRADA").alias("tipo_bandeira"),
        _decimal_br("valor_venda").alias("valor_venda"),
        F.when(valor_compra > 0, valor_compra).alias("valor_compra"),
        F.col("_periodo"), F.col("_hash_linha"), F.col("_dt_ingestao"),
        # colunas originais preservadas para a quarentena
        F.col("cnpj_revenda").alias("_cnpj_orig"), F.col("produto").alias("_produto_orig"),
        F.col("data_coleta").alias("_data_orig"), F.col("valor_venda").alias("_valor_orig"),
    ).withColumn("regiao_nome", _mapa(REGIOES)[F.col("regiao_sigla")]) \
     .withColumn("uf_nome", _mapa(UFS)[F.col("uf_sigla")]) \
     .withColumn("categoria_produto", _mapa(CATEGORIA_PRODUTO)[F.col("produto")])


def motivo_rejeicao(df: DataFrame) -> DataFrame:
    """Aplica as regras de qualidade; a 1ª regra violada define o motivo (nulo = válido)."""
    linha_vazia = F.col("_cnpj_orig").isNull() & F.col("_produto_orig").isNull() & F.col("_data_orig").isNull()
    motivo = (
        F.when(linha_vazia, "LINHA_VAZIA")  # o arquivo 2025-01 da ANP traz linhas só com ';'
        .when(F.col("data_coleta").isNull(), "DATA_COLETA_INVALIDA")
        .when(F.col("cnpj_revenda").isNull() | (F.length("cnpj_revenda") != 14), "CNPJ_INVALIDO")
        .when(F.col("uf_nome").isNull(), "UF_INVALIDA")
        .when(F.col("regiao_nome").isNull(), "REGIAO_INVALIDA")
        .when(F.col("municipio").isNull(), "MUNICIPIO_AUSENTE")
        .when(F.col("categoria_produto").isNull(), "PRODUTO_DESCONHECIDO")
        .when(F.col("unidade_medida").isNull(), "UNIDADE_DESCONHECIDA")
        .when(F.col("valor_venda").isNull(), "VALOR_VENDA_AUSENTE")
        .when((F.col("valor_venda") < PRECO_MINIMO) | (F.col("valor_venda") > PRECO_MAXIMO),
              "VALOR_VENDA_FORA_FAIXA")
    )
    return df.withColumn("motivo_rejeicao", motivo)


def deduplicar(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Mantém 1 coleta por (CNPJ, produto, data). Retorna (únicos, duplicados)."""
    w = Window.partitionBy("cnpj_revenda", "produto", "data_coleta") \
              .orderBy(F.col("_dt_ingestao").desc(), F.col("_periodo").desc(), F.col("_hash_linha"))
    ranqueado = df.withColumn("_rn", F.row_number().over(w))
    unicos = ranqueado.filter("_rn = 1").drop("_rn")
    duplicados = ranqueado.filter("_rn > 1").drop("_rn").withColumn("motivo_rejeicao", F.lit("DUPLICADO"))
    return unicos, duplicados


def marcar_outliers(df: DataFrame) -> DataFrame:
    """Marca (sem remover) preços fora de [Q1 - 1,5·IQR ; Q3 + 1,5·IQR] por produto e mês."""
    ano_mes = F.date_format("data_coleta", "yyyy-MM")
    quartis = (
        df.withColumn("_ano_mes", ano_mes)
        .groupBy("produto", "_ano_mes")
        .agg(F.percentile_approx("valor_venda", [0.25, 0.75], 1000).alias("_q"))
        .select("produto", "_ano_mes", F.col("_q")[0].alias("_q1"), F.col("_q")[1].alias("_q3"))
    )
    iqr = F.col("_q3") - F.col("_q1")
    return (
        df.withColumn("_ano_mes", ano_mes)
        .join(F.broadcast(quartis), ["produto", "_ano_mes"], "left")
        .withColumn("flag_outlier",
                    ((F.col("valor_venda") < F.col("_q1") - 1.5 * iqr) |
                     (F.col("valor_venda") > F.col("_q3") + 1.5 * iqr)).cast("int"))
        .drop("_ano_mes", "_q1", "_q3")
    )
