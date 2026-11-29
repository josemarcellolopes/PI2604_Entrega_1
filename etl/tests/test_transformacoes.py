"""Testes unitários das regras da camada silver (executar dentro do container: make test)."""
from datetime import date
from decimal import Decimal

import pytest
from pyspark.sql import SparkSession

from pipeline.config import COLUNAS_BRONZE
from pipeline.silver import transformacoes as T


@pytest.fixture(scope="session")
def spark():
    s = (SparkSession.builder.master("local[1]").appName("testes")
         .config("spark.sql.legacy.timeParserPolicy", "CORRECTED")
         .config("spark.sql.shuffle.partitions", "2").getOrCreate())
    yield s
    s.stop()


def _linha(**kw):
    base = dict(
        regiao_sigla="SE", estado_sigla="SP", municipio=" sao  paulo ", revenda="POSTO X LTDA",
        cnpj_revenda="01.234.567/0001-89", nome_rua="RUA A", numero_rua="10", complemento=None,
        bairro="CENTRO", cep="01000-000", produto="GASOLINA", data_coleta="01/07/2025",
        valor_venda="6,29", valor_compra=None, unidade_medida="R$ / litro", bandeira="BRANCA",
        _periodo="2025-02", _hash_linha="h", _dt_ingestao=None,
    )
    base.update(kw)
    return base


def _df(spark, linhas):
    cols = COLUNAS_BRONZE + ["_periodo", "_hash_linha", "_dt_ingestao"]
    return spark.createDataFrame([tuple(l[c] for c in cols) for l in linhas],
                                 "{}, _dt_ingestao timestamp".format(
                                     ", ".join(f"{c} string" for c in cols[:-1])))


def test_padronizacao(spark):
    r = T.padronizar(_df(spark, [_linha()])).first()
    assert r.data_coleta == date(2025, 7, 1)
    assert r.valor_venda == Decimal("6.290")
    assert r.cnpj_revenda == "01234567000189"
    assert r.cep == "01000000"
    assert r.municipio == "SAO PAULO"
    assert r.unidade_medida == "L"
    assert r.tipo_bandeira == "BANDEIRA BRANCA"
    assert r.uf_nome == "SÃO PAULO" and r.regiao_nome == "SUDESTE"
    assert r.categoria_produto == "GASOLINA"


@pytest.mark.parametrize("campo,valor,motivo", [
    ("data_coleta", "31/02/2025", "DATA_COLETA_INVALIDA"),
    ("cnpj_revenda", "", "CNPJ_INVALIDO"),
    ("estado_sigla", "XX", "UF_INVALIDA"),
    ("produto", "QUEROSENE", "PRODUTO_DESCONHECIDO"),
    ("valor_venda", "abc", "VALOR_VENDA_AUSENTE"),
    ("valor_venda", "62,90", "VALOR_VENDA_FORA_FAIXA"),
])
def test_regras_de_rejeicao(spark, campo, valor, motivo):
    r = T.motivo_rejeicao(T.padronizar(_df(spark, [_linha(**{campo: valor})]))).first()
    assert r.motivo_rejeicao == motivo


def test_unidade_gnv_metro_cubico(spark):
    for u in ("R$ / m3", "R$ / m³"):
        r = T.padronizar(_df(spark, [_linha(produto="GNV", unidade_medida=u, valor_venda="4,99")])).first()
        assert r.unidade_medida == "M3"


def test_linha_vazia(spark):
    vazia = {c: None for c in COLUNAS_BRONZE}
    r = T.motivo_rejeicao(T.padronizar(_df(spark, [_linha(**vazia)]))).first()
    assert r.motivo_rejeicao == "LINHA_VAZIA"


def test_registro_valido_sem_motivo(spark):
    assert T.motivo_rejeicao(T.padronizar(_df(spark, [_linha()]))).first().motivo_rejeicao is None


def test_deduplicacao(spark):
    df = T.padronizar(_df(spark, [_linha(_hash_linha="a"), _linha(_hash_linha="b"),
                                  _linha(produto="ETANOL", _hash_linha="c")]))
    unicos, dup = T.deduplicar(df)
    assert unicos.count() == 2 and dup.count() == 1
    assert dup.first().motivo_rejeicao == "DUPLICADO"


def test_outlier(spark):
    linhas = [_linha(cnpj_revenda=f"{i:014d}", valor_venda="6,00") for i in range(20)]
    linhas.append(_linha(cnpj_revenda="99999999999999", valor_venda="12,00"))
    r = T.marcar_outliers(T.padronizar(_df(spark, linhas)))
    assert r.filter("flag_outlier = 1").select("cnpj_revenda").first()[0] == "99999999999999"
    assert r.filter("flag_outlier = 1").count() == 1
