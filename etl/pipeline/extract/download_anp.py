"""EXTRACT: download dos arquivos semestrais da ANP para a zona de landing.

Para cada período (AAAA-SS):
  1. baixa o .zip oficial (com retentativas);
  2. descompacta o CSV em landing/periodo=AAAA-SS/;
  3. valida o cabeçalho contra o layout esperado e detecta a codificação;
  4. grava um manifesto JSON (URL, hash SHA-256, tamanho, encoding, nº de linhas).
O download é idempotente: se o arquivo já existe e o hash confere, não é baixado novamente.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import time
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import requests

from pipeline.config import ANP_URL_SEMESTRAL, COLUNAS_ORIGEM, CONFIG, Config

log = logging.getLogger(__name__)
USER_AGENT = "Mozilla/5.0 (compatible; pi-etl-academico/1.0)"


@dataclass
class Manifesto:
    periodo: str
    url: str
    arquivo_zip: str
    arquivo_csv: str
    sha256_zip: str
    tamanho_bytes: int
    encoding: str
    qtd_linhas: int
    dt_download: str


def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _baixar(url: str, destino: Path, tentativas: int = 4) -> None:
    for i in range(1, tentativas + 1):
        try:
            with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=120) as r:
                r.raise_for_status()
                tmp = destino.with_suffix(".part")
                with tmp.open("wb") as f:
                    for bloco in r.iter_content(chunk_size=1 << 20):
                        f.write(bloco)
                tmp.rename(destino)
            if not zipfile.is_zipfile(destino):
                raise ValueError(f"Conteúdo baixado não é um ZIP válido: {url}")
            return
        except (requests.RequestException, ValueError) as exc:
            log.warning("Falha no download (tentativa %d/%d): %s", i, tentativas, exc)
            if i == tentativas:
                raise
            time.sleep(5 * i)


def _detectar_encoding(amostra: bytes) -> str:
    if amostra.startswith(b"\xef\xbb\xbf"):
        return "UTF-8"
    try:
        amostra.decode("utf-8")
        return "UTF-8"
    except UnicodeDecodeError:
        return "ISO-8859-1"


def _validar_cabecalho(cabecalho: list[str], periodo: str) -> None:
    normalizado = [c.strip().lstrip("﻿") for c in cabecalho]
    if normalizado != COLUNAS_ORIGEM:
        raise ValueError(
            f"Layout inesperado no período {periodo}.\nEsperado: {COLUNAS_ORIGEM}\nObtido:   {normalizado}"
        )


def extrair_periodo(periodo: str, cfg: Config = CONFIG) -> Manifesto:
    url = ANP_URL_SEMESTRAL.format(periodo=periodo)
    pasta = cfg.dir_landing / f"periodo={periodo}"
    pasta.mkdir(parents=True, exist_ok=True)
    zip_path = pasta / f"ca-{periodo}.zip"
    csv_path = pasta / f"precos_combustiveis_{periodo}.csv"
    manifesto_path = pasta / "_manifesto.json"

    if manifesto_path.exists() and zip_path.exists() and csv_path.exists():
        anterior = json.loads(manifesto_path.read_text())
        if anterior.get("sha256_zip") == _sha256(zip_path):
            log.info("Período %s já extraído (hash confere) - reutilizando.", periodo)
            return Manifesto(**anterior)

    log.info("Baixando %s", url)
    _baixar(url, zip_path)

    with zipfile.ZipFile(zip_path) as zf:
        csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"Esperado 1 CSV no ZIP, encontrados: {csvs}")
        with zf.open(csvs[0]) as origem, csv_path.open("wb") as destino:
            while bloco := origem.read(1 << 20):
                destino.write(bloco)

    with csv_path.open("rb") as f:
        encoding = _detectar_encoding(f.read(5 << 20))
    py_enc = "utf-8-sig" if encoding == "UTF-8" else "latin-1"
    with csv_path.open("r", encoding=py_enc, newline="") as f:
        leitor = csv.reader(f, delimiter=";")
        _validar_cabecalho(next(leitor), periodo)
        qtd = sum(1 for _ in leitor)

    m = Manifesto(
        periodo=periodo, url=url, arquivo_zip=zip_path.name, arquivo_csv=csv_path.name,
        sha256_zip=_sha256(zip_path), tamanho_bytes=csv_path.stat().st_size,
        encoding=encoding, qtd_linhas=qtd, dt_download=datetime.now().isoformat(timespec="seconds"),
    )
    manifesto_path.write_text(json.dumps(asdict(m), indent=2, ensure_ascii=False))
    log.info("Período %s extraído: %d linhas, encoding %s", periodo, qtd, encoding)
    return m


def carregar_manifesto(periodo: str, cfg: Config = CONFIG) -> Manifesto:
    caminho = cfg.dir_landing / f"periodo={periodo}" / "_manifesto.json"
    if not caminho.exists():
        raise FileNotFoundError(f"Período {periodo} não extraído. Rode a etapa 'extract' antes.")
    return Manifesto(**json.loads(caminho.read_text()))

