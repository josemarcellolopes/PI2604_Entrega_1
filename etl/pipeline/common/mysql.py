"""Comandos DDL/DML diretos no MySQL (TRUNCATE, DELETE, auditoria) via PyMySQL."""
from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator, Sequence

import pymysql

from pipeline.config import CONFIG, Config


@contextmanager
def conexao(database: str | None = None, cfg: Config = CONFIG) -> Iterator[pymysql.connections.Connection]:
    conn = pymysql.connect(
        host=cfg.mysql_host, port=cfg.mysql_port, user=cfg.mysql_user,
        password=cfg.mysql_password, database=database, charset="utf8mb4", autocommit=True,
    )
    try:
        yield conn
    finally:
        conn.close()


def executar(sql: str, params: Sequence | None = None, database: str | None = None) -> int:
    with conexao(database) as conn, conn.cursor() as cur:
        return cur.execute(sql, params)


def consultar(sql: str, params: Sequence | None = None, database: str | None = None) -> list[tuple]:
    with conexao(database) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return list(cur.fetchall())


def truncar(database: str, tabelas: Sequence[str]) -> None:
    """Esvazia tabelas preservando o DDL (FK desligada apenas nesta sessão)."""
    with conexao(database) as conn, conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0")
        for t in tabelas:
            cur.execute(f"TRUNCATE TABLE `{t}`")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1")


def aguardar_mysql(tentativas: int = 30, intervalo: float = 2.0) -> None:
    for i in range(tentativas):
        try:
            consultar("SELECT 1")
            return
        except pymysql.MySQLError:
            if i == tentativas - 1:
                raise
            time.sleep(intervalo)
