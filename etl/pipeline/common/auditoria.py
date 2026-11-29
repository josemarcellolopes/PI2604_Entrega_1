"""Registro de auditoria das execuções e das verificações de qualidade."""
from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Iterator

from pipeline.common import mysql
from pipeline.config import CONFIG

log = logging.getLogger(__name__)


@dataclass
class Metricas:
    lidas: int | None = None
    gravadas: int | None = None
    rejeitadas: int | None = None
    mensagem: str | None = None


@contextmanager
def registrar_etapa(id_lote: str, etapa: str, tabela_destino: str) -> Iterator[Metricas]:
    """Envolve uma etapa do ETL, medindo tempo e gravando o resultado em anp_metadados."""
    m = Metricas()
    inicio = datetime.now()
    t0 = time.perf_counter()
    status = "SUCESSO"
    try:
        log.info("[%s] início -> %s", etapa.upper(), tabela_destino)
        yield m
    except Exception as exc:  # noqa: BLE001 - registra e propaga
        status = "FALHA"
        m.mensagem = f"{type(exc).__name__}: {exc}"[:2000]
        raise
    finally:
        dur = round(time.perf_counter() - t0, 2)
        log.info("[%s] %s em %.1fs | lidas=%s gravadas=%s rejeitadas=%s",
                 etapa.upper(), status, dur, m.lidas, m.gravadas, m.rejeitadas)
        mysql.executar(
            """INSERT INTO execucao_etl (id_lote, etapa, tabela_destino, status, qtd_linhas_lidas,
                   qtd_linhas_gravadas, qtd_linhas_rejeitadas, dt_inicio, dt_fim, duracao_seg, mensagem)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (id_lote, etapa, tabela_destino, status, m.lidas, m.gravadas, m.rejeitadas,
             inicio, datetime.now(), dur, m.mensagem),
            database=CONFIG.db_metadados,
        )


def registrar_verificacao(id_lote: str, camada: str, regra: str, ok: bool,
                          valor: object, severidade_falha: str = "ERRO") -> bool:
    resultado = "OK" if ok else severidade_falha
    nivel = logging.INFO if ok else logging.WARNING
    log.log(nivel, "[QUALIDADE/%s] %-55s -> %s (%s)", camada.upper(), regra, resultado, valor)
    mysql.executar(
        """INSERT INTO verificacao_qualidade (id_lote, camada, regra, resultado, valor_obtido, dt_verificacao)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        (id_lote, camada, regra, resultado, str(valor)[:120], datetime.now()),
        database=CONFIG.db_metadados,
    )
    return ok
