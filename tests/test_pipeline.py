"""Roda os modelos dbt sobre um VRA pequeno, com respostas conhecidas."""

import datetime as dt

import duckdb
import pytest
from dbt.cli.main import dbtRunner

import coletar
import exportar

CABECALHO = (
    "Sigla ICAO Empresa Aérea;Empresa Aérea;Número Voo;Código DI;Código Tipo Linha;Modelo Equipamento;"
    "Número de Assentos;Sigla ICAO Aeroporto Origem;Descrição Aeroporto Origem;Partida Prevista;Partida Real;"
    "Sigla ICAO Aeroporto Destino;Descrição Aeroporto Destino;Chegada Prevista;Chegada Real;Situação Voo;"
    "Justificativa;Referência;Situação Partida;Situação Chegada;Codeshare"
)
AEROPORTOS = {
    "SBSP": "CONGONHAS - SÃO PAULO - SP - BRASIL",
    "SBRJ": "SANTOS DUMONT - RIO DE JANEIRO - RJ - BRASIL",
    "SBRB": "PLÁCIDO DE CASTRO - RIO BRANCO - AC - BRASIL",
}


def voo(numero, atraso=0, cia="GLO", origem="SBSP", destino="SBRJ", hora=8, dia=1, di="0", tipo="N",
        assentos=180, cancelado=False, sem_previsao=False):
    partida = dt.datetime(2026, 3, dia, hora)
    chegada = partida + dt.timedelta(hours=1)
    atrasar = dt.timedelta(minutes=atraso)

    def texto(quando, vazio):
        return "" if vazio else quando.strftime("%d/%m/%Y %H:%M")

    return ";".join([
        cia, cia, numero, di, tipo, "B738", str(assentos),
        origem, AEROPORTOS[origem], texto(partida, sem_previsao), texto(partida + atrasar, cancelado),
        destino, AEROPORTOS[destino], texto(chegada, sem_previsao), texto(chegada + atrasar, cancelado),
        "CANCELADO" if cancelado else "REALIZADO", "", partida.strftime("%d/%m/%Y 00:00:00"), "", "", "",
    ])


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("vra")
    linhas = [
        # mesma rota e faixa: GOL atrasa 1 em 10, LATAM 3 em 10
        *(voo(f"G{i}", atraso=40 if i < 1 else 0) for i in range(10)),
        *(voo(f"T{i}", atraso=40 if i < 3 else 0, cia="TAM") for i in range(10)),
        # limites da regra de atraso, à noite para não mexer na comparação acima
        voo("L14", atraso=14, hora=20),
        voo("L15", atraso=15, hora=20),
        voo("CANC", cancelado=True, hora=20),
        voo("ERRO", atraso=31 * 24 * 60, hora=20),
        voo("DUP", hora=20),
        voo("DUP", hora=20),
        # 1h de domingo em Brasília são 23h de sábado no Acre
        voo("ACRE", origem="SBRB", hora=1),
        # fora do escopo
        voo("EXTRA", di="2"),
        voo("CARGA", assentos=0),
        voo("INTER", tipo="I"),
        voo("SEMPREV", sem_previsao=True),
    ]
    (pasta / "VRA_2026_03.csv").write_text("\n".join([CABECALHO, *linhas]), encoding="utf-8")
    banco = pasta / "teste.duckdb"
    variaveis = {
        "arquivos_vra": (pasta / "*.csv").as_posix(),
        "minimo_voos": 5, "minimo_voos_companhia": 5, "minimo_voos_comparaveis": 5,
    }
    with pytest.MonkeyPatch.context() as ambiente:
        ambiente.setenv("CHA_DE_CADEIRA_DB", banco.as_posix())
        resultado = dbtRunner().invoke([
            "build", "--exclude-resource-type", "test", "--project-dir", "dbt", "--profiles-dir", "dbt",
            "--target-path", str(pasta / "target"), "--vars", str(variaveis),
        ])
    assert resultado.success, resultado.exception
    with duckdb.connect(banco.as_posix()) as conexao:
        yield conexao


def buscar(con, numero, colunas):
    return con.execute(f"select {colunas} from fct_voos where numero_voo = ?", [numero]).fetchall()


def test_atraso_comeca_aos_15_minutos(con):
    assert buscar(con, "L14", "atrasou") == [(False,)]
    assert buscar(con, "L15", "atrasou") == [(True,)]


def test_cancelado_e_data_errada_nao_contam_como_atraso(con):
    assert buscar(con, "CANC", "cancelado, atrasou") == [(True, None)]
    assert buscar(con, "ERRO", "registro_suspeito, atrasou, atraso_min") == [(True, None, None)]


def test_repetido_entra_uma_vez(con):
    assert len(buscar(con, "DUP", "voo_id")) == 1


def test_hora_e_dia_sao_locais(con):
    # 01/03/2026 é domingo
    assert buscar(con, "ACRE", "hora_local, dia_semana, faixa") == [(23, 6, "noite")]


@pytest.mark.parametrize("numero", ["EXTRA", "CARGA", "INTER", "SEMPREV"])
def test_fora_do_escopo(con, numero):
    assert buscar(con, numero, "voo_id") == []


def test_companhia_so_e_comparada_com_as_outras(con):
    taxas = con.execute("select companhia, taxa_propria, taxa_concorrentes from agg_companhias order by 1").fetchall()
    assert taxas == [("GLO", pytest.approx(0.1), pytest.approx(0.3)), ("TAM", pytest.approx(0.3), pytest.approx(0.1))]


def test_exportacao_do_site(con):
    dados = exportar.montar(con)
    assert dados["rotas"]["SBSP-SBRJ"]["TAM"][1] == [10, 10, 3, 0]
    assert dados["aeroportos"]["SBSP"] == ["São Paulo (Congonhas)", "SP", "CGH"]
    assert dados["meses"][0][0] == "2026-03"


def test_nome_cidade():
    assert exportar.nome_cidade("SÃO JOSÉ DOS CAMPOS") == "São José dos Campos"
    assert exportar.nome_cidade("Belo Horizonte (Confins)") == "Belo Horizonte (Confins)"


def test_pega_os_12_meses_mais_recentes_mesmo_sem_a_pasta_do_ano(monkeypatch):
    def abrir(url):
        ano = int(url.rstrip("/")[-4:])
        if ano == 2027:
            raise coletar.urllib.error.HTTPError(url, 404, "", None, None)
        return "".join(f"VRA_{ano}_{m:02}.csv " for m in range(1, 11 if ano == 2026 else 13)).encode()

    monkeypatch.setattr(coletar, "abrir", abrir)
    meses = coletar.meses_recentes(2027)
    assert (len(meses), meses[0], meses[-1]) == (12, "2025_11", "2026_10")
