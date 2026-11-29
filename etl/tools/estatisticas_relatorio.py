"""Coleta as estatísticas da última execução para o relatório (gera data/estatisticas_etapa1.json).

Uso (dentro do container): python3 -m tools.estatisticas_relatorio
"""
import json
from decimal import Decimal

from pipeline.common.mysql import consultar
from pipeline.config import CONFIG


def um(sql):
    v = consultar(sql)[0][0]
    return float(v) if isinstance(v, Decimal) else v


def main():
    lote = um("SELECT id_lote FROM anp_metadados.execucao_etl WHERE etapa='bronze' ORDER BY id_execucao DESC LIMIT 1")
    bronze = [{"periodo": p, "linhas": n} for p, n in consultar(
        "SELECT _periodo, COUNT(*) FROM anp_bronze.precos_combustiveis_raw GROUP BY 1 ORDER BY 1")]
    bronze_total = sum(b["linhas"] for b in bronze)
    silver_total = um("SELECT COUNT(*) FROM anp_silver.precos_combustiveis")
    rej_total = um("SELECT COUNT(*) FROM anp_silver.registros_rejeitados")
    tabelas = ["fato_preco_combustivel", "dim_tempo", "dim_produto", "dim_localidade", "dim_revenda",
               "dim_bandeira", "agg_preco_mensal_uf_produto", "agg_preco_mensal_bandeira"]
    ultimo_mes = um("SELECT MAX(ano_mes) FROM anp_gold.agg_preco_mensal_uf_produto")
    stats = {
        "id_lote": lote,
        "periodos": [b["periodo"] for b in bronze],
        "bronze_por_periodo": bronze,
        "bronze_total": bronze_total,
        "silver_total": silver_total,
        "rejeitados_total": rej_total,
        "taxa_rejeicao": round(rej_total / bronze_total * 100, 2),
        "rejeitados_por_motivo": [{"motivo": m, "qtd": q} for m, q in consultar(
            "SELECT motivo_rejeicao, COUNT(*) FROM anp_silver.registros_rejeitados GROUP BY 1 ORDER BY 2 DESC")],
        "outliers": um("SELECT SUM(flag_outlier) FROM anp_gold.fato_preco_combustivel"),
        "gold": {t: um(f"SELECT COUNT(*) FROM anp_gold.{t}") for t in tabelas},
        "data_min": um("SELECT DATE_FORMAT(MIN(data), '%d/%m/%Y') FROM anp_gold.dim_tempo"),
        "data_max": um("SELECT DATE_FORMAT(MAX(data), '%d/%m/%Y') FROM anp_gold.dim_tempo"),
        "duracao_total_seg": um("SELECT TIMESTAMPDIFF(SECOND, MIN(dt_inicio), MAX(dt_fim)) "
                                f"FROM anp_metadados.execucao_etl WHERE id_lote = '{lote}'"),
        "verificacoes_ok": um(f"SELECT COUNT(*) FROM anp_metadados.verificacao_qualidade WHERE id_lote='{lote}' AND resultado='OK'"),
        "verificacoes_total": um(f"SELECT COUNT(*) FROM anp_metadados.verificacao_qualidade WHERE id_lote='{lote}'"),
        "verificacoes": [list(map(str, r)) for r in consultar(
            "SELECT camada, regra, resultado, valor_obtido FROM anp_metadados.verificacao_qualidade "
            f"WHERE id_lote='{lote}' ORDER BY id_verificacao")],
        "exemplo": {
            "ano_mes": ultimo_mes,
            "gasolina_brasil": um(
                "SELECT ROUND(AVG(f.valor_venda),3) FROM anp_gold.fato_preco_combustivel f "
                "JOIN anp_gold.dim_tempo t USING (sk_tempo) JOIN anp_gold.dim_produto p USING (sk_produto) "
                f"WHERE p.produto='GASOLINA' AND f.flag_outlier=0 AND t.ano_mes='{ultimo_mes}'"),
            "ufs_etanol": um("SELECT COUNT(*) FROM anp_gold.vw_paridade_etanol_gasolina "
                             f"WHERE ano_mes='{ultimo_mes}' AND recomendacao='ETANOL COMPENSA'"),
            "spread_bandeira": um("SELECT ROUND(AVG(preco_bandeirada - preco_branca),3) "
                                  "FROM anp_gold.vw_bandeirada_vs_branca WHERE produto='GASOLINA'"),
        },
    }
    destino = CONFIG.dir_dados / "estatisticas_etapa1.json"
    destino.write_text(json.dumps(stats, indent=2, ensure_ascii=False, default=str))
    print(json.dumps({k: v for k, v in stats.items() if k != "verificacoes"}, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
