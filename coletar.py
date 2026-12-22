"""Baixa os meses mais recentes do VRA (Voo Regular Ativo) da ANAC."""

import datetime as dt
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://siros.anac.gov.br/siros/registros/diversos/vra"
DESTINO = Path("dados/bruto")
MESES = 12
CABECALHO = "Sigla ICAO Empresa Aérea;"


def abrir(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as resposta:
        return resposta.read()


def meses_na_listagem(html: str) -> set[str]:
    return set(re.findall(r"VRA_(\d{4}_\d{2})\.csv", html))


def meses_recentes(ano_atual: int) -> list[str]:
    encontrados: set[str] = set()
    for ano in (ano_atual - 2, ano_atual - 1, ano_atual):
        try:
            encontrados |= meses_na_listagem(abrir(f"{BASE}/{ano}/").decode("utf-8", "ignore"))
        except urllib.error.HTTPError as erro:
            if erro.code != 404:  # em janeiro a pasta do ano novo ainda não existe
                raise
    if len(encontrados) < MESES:
        raise SystemExit(f"A ANAC listou só {len(encontrados)} meses; esperava {MESES}.")
    return sorted(encontrados)[-MESES:]


def baixar(mes: str) -> str:
    conteudo = abrir(f"{BASE}/{mes[:4]}/VRA_{mes}.csv")
    if not conteudo.decode("utf-8-sig", "ignore").startswith(CABECALHO):
        raise ValueError(f"VRA_{mes}.csv veio com um formato inesperado.")
    parcial = DESTINO / f"VRA_{mes}.parcial"
    parcial.write_bytes(conteudo)
    parcial.replace(DESTINO / f"VRA_{mes}.csv")
    return f"VRA_{mes}.csv: {len(conteudo) / 1e6:.1f} MB"


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    meses = meses_recentes(dt.date.today().year)
    # A ANAC corrige meses já publicados, por isso todos são baixados de novo.
    with ThreadPoolExecutor(4) as executor:
        for linha in executor.map(baixar, meses):
            print(linha)
    for antigo in DESTINO.glob("VRA_*.csv"):
        if antigo.stem.removeprefix("VRA_") not in meses:
            antigo.unlink()


if __name__ == "__main__":
    sys.exit(main())
