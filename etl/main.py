"""Orquestrador do pipeline ETL - Arquitetura Medalhão (ANP: preços de combustíveis).

Uso:
    python main.py --etapa all                     # extract -> bronze -> silver -> gold
    python main.py --etapa extract --periodos 2024-02,2025-01
    python main.py --etapa silver                  # reprocessa só a silver a partir da bronze
"""
from __future__ import annotations

import argparse
import logging
import sys
import uuid
from datetime import datetime

from pipeline.config import CONFIG

ETAPAS = ["extract", "bronze", "silver", "gold"]


def configurar_log() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )
    logging.getLogger("py4j").setLevel(logging.WARNING)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--etapa", choices=ETAPAS + ["all"], default="all")
    parser.add_argument("--periodos", help="Semestres AAAA-SS separados por vírgula (padrão: ANP_PERIODOS)")
    args = parser.parse_args()

    configurar_log()
    log = logging.getLogger("main")
    periodos = [p.strip() for p in args.periodos.split(",")] if args.periodos else CONFIG.periodos
    etapas = ETAPAS if args.etapa == "all" else [args.etapa]
    id_lote = f"{datetime.now():%Y%m%d%H%M%S}-{uuid.uuid4().hex[:6]}"
    log.info("Lote %s | etapas=%s | períodos=%s", id_lote, etapas, periodos)

    from pipeline.common import mysql
    mysql.aguardar_mysql()

    if "extract" in etapas:
        from pipeline.common.auditoria import registrar_etapa
        from pipeline.extract.download_anp import extrair_periodo
        for p in periodos:
            with registrar_etapa(id_lote, "extract", f"landing/periodo={p}") as m:
                m.gravadas = extrair_periodo(p).qtd_linhas

    if any(e in etapas for e in ("bronze", "silver", "gold")):
        from pipeline.common.spark import criar_spark
        spark = criar_spark()
        try:
            if "bronze" in etapas:
                from pipeline.bronze import ingestao
                ingestao.executar(spark, id_lote, periodos)
            if "silver" in etapas:
                from pipeline.silver import processamento
                processamento.executar(spark, id_lote)
            if "gold" in etapas:
                from pipeline.gold import modelagem
                modelagem.executar(spark, id_lote)
        finally:
            spark.stop()

    log.info("Lote %s concluído com sucesso.", id_lote)
    return 0


if __name__ == "__main__":
    sys.exit(main())
