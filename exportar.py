"""Transforma as tabelas do dbt no arquivo que alimenta o site."""

import json
import os
from pathlib import Path

import duckdb

BANCO = os.environ.get("CHA_DE_CADEIRA_DB", "dados/voos.duckdb")
SAIDA = Path("docs/dados.json")
FAIXAS = ["madrugada", "manha", "tarde", "noite"]
NOMES = {"TAM": "LATAM", "AZU": "Azul", "GLO": "GOL", "ACN": "Azul Conecta", "ABJ": "Abaeté", "CQB": "Apuí Táxi Aéreo"}
MINUSCULAS = {"da", "das", "de", "do", "dos", "e", "del"}


def nome_cidade(texto: str) -> str:
    """'SÃO JOSÉ DOS CAMPOS' -> 'São José dos Campos'. Mantém o que já está arrumado."""
    if texto != texto.upper():
        return texto
    palavras = texto.lower().split()
    return " ".join(p if i and p in MINUSCULAS else p.title() for i, p in enumerate(palavras))


def montar(con: duckdb.DuckDBPyConnection) -> dict:
    def linhas(sql: str) -> list[dict]:
        cursor = con.execute(sql)
        colunas = [c[0] for c in cursor.description]
        return [dict(zip(colunas, linha, strict=True)) for linha in cursor.fetchall()]

    resumo = linhas("""
        select count(*) as voos, avg(atrasou::integer) as taxa_atraso,
               avg(cancelado::integer) as taxa_cancelamento,
               strftime(min(mes), '%Y-%m') as inicio, strftime(max(mes), '%Y-%m') as fim
        from fct_voos""")[0]
    manha_noite = linhas("""
        select count(*) as rotas, count(*) filter (where taxa_noite > taxa_manha) as noite_pior,
               median(taxa_manha) as mediana_manha, median(taxa_noite) as mediana_noite
        from agg_manha_noite""")[0]
    companhias = linhas("select * from agg_companhias order by diferenca_justa nulls last")
    for companhia in companhias:
        companhia["nome"] = NOMES.get(companhia["companhia"], companhia["companhia"])
    aeroportos = {
        a["icao"]: [nome_cidade(a["rotulo"]), a["uf"], a["iata"] or a["icao"]]
        for a in linhas("""
            select * from dim_aeroportos
            where icao in (select origem from agg_rotas union select destino from agg_rotas)""")
    }
    # rota -> companhia -> [voos, medidos, atrasados, cancelados] por faixa de horário
    rotas: dict = {}
    for r in linhas("select * from agg_rotas order by origem, destino, companhia"):
        por_faixa = rotas.setdefault(f"{r['origem']}-{r['destino']}", {}).setdefault(
            r["companhia"], [[0, 0, 0, 0] for _ in FAIXAS]
        )
        por_faixa[FAIXAS.index(r["faixa"])] = [r["voos"], r["medidos"], r["atrasados"], r["cancelados"]]

    return {
        "resumo": resumo,
        "manha_noite": manha_noite,
        "companhias": companhias,
        "nomes": NOMES,
        "aeroportos": aeroportos,
        "rotas": rotas,
        "horarios": [
            [h["dia_semana"], h["hora_local"], h["medidos"], h["atrasados"]]
            for h in linhas("select * from agg_horarios order by dia_semana, hora_local")
        ],
        "meses": [
            [m["mes"], m["voos"], m["taxa_atraso"], m["taxa_cancelamento"]]
            for m in linhas("select strftime(mes, '%Y-%m') as mes, voos, taxa_atraso, taxa_cancelamento "
                            "from agg_meses order by mes")
        ],
    }


def main() -> None:
    with duckdb.connect(BANCO, read_only=True) as con:
        dados = montar(con)
    SAIDA.parent.mkdir(exist_ok=True)
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(texto, encoding="utf-8")
    print(f"{SAIDA}: {len(texto) / 1024:.0f} KB, {len(dados['rotas'])} rotas")


if __name__ == "__main__":
    main()
