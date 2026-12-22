# 🪑 Chá de Cadeira

[![CI](https://github.com/jptragino-dev/cha-de-cadeira/actions/workflows/ci.yml/badge.svg)](https://github.com/jptragino-dev/cha-de-cadeira/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![dbt](https://img.shields.io/badge/dbt-DuckDB-orange)

**Qual companhia e horário escolher para não ficar esperando no aeroporto?** Este projeto responde com os registros
oficiais de 789 mil voos domésticos, modelados com dbt e DuckDB.

🌐 **[Abrir o site](https://jptragino-dev.github.io/cha-de-cadeira/)**

![Site mostrando a rota Congonhas–Santos Dumont, com a porcentagem de atrasos por companhia e horário](docs/site.jpg)

## O que os dados mostram

Voos de novembro de 2025 a outubro de 2026. Atraso é chegar 15 minutos ou mais depois do previsto.
O site é atualizado todo mês; os números abaixo são desse período.

- **17,6% dos voos atrasaram** e 1,8% foram cancelados.
- **O horário pesa muito.** Quem parte às 4h atrasa 7% das vezes; às 23h, 25%. Isso não é só efeito
  das rotas: em 261 de 306 rotas comparáveis (85%), a noite atrasa mais que a manhã.
- **Na mesma rota e faixa de horário, a GOL atrasa menos:** 15,6%, contra 19,4% das concorrentes.
  A LATAM fica 4,2 pontos acima das concorrentes, e a Azul praticamente empata.
- **Sexta é o pior dia** (21%). Sábado e domingo são os melhores (15%).
- **Dezembro de 2025 foi o pior mês** (27%), o dobro de março de 2026 (13%).

## Como funciona

```mermaid
flowchart LR
    A[ANAC<br>12 CSVs, 1 milhão de linhas] --> B[coletar.py]
    B --> C[stg_voos<br>nomes e tipos]
    C --> D[fct_voos<br>um voo por linha]
    C --> E[dim_aeroportos<br>cidade, UF e fuso]
    E --> D
    D --> F[agg_*<br>rotas, horários,<br>companhias, meses]
    F --> G[exportar.py] --> H[Site<br>GitHub Pages]
```

O dbt organiza as transformações em SQL e testa os dados a cada execução. O DuckDB roda dentro do
próprio processo, então não há servidor para configurar.

## Problemas dos dados e como foram tratados

| Problema | Tratamento |
|---|---|
| Todos os horários vêm no fuso de Brasília, mesmo os de Manaus ou Rio Branco | Convertidos para a hora local da origem, pela UF |
| Voos extras, muitos sem horário previsto | Fora: sem previsão não existe atraso |
| Datas trocadas, com "atrasos" de até 31 dias | Marcadas como suspeitas e fora da conta. Um teste falha se passarem de 0,5% |
| O mesmo voo registrado duas vezes | Fica um registro por companhia, número, rota e horário |
| Curitiba aparece como "São José dos Pinhais", e Belo Horizonte como "Confins" | Tabela com os nomes conhecidos dos principais aeroportos |

### Comparação justa entre companhias

O total de cada companhia engana, porque cada uma voa rotas e horários diferentes. Em
[`agg_companhias`](dbt/models/marts/agg_companhias.sql), cada companhia é comparada só com as
concorrentes na **mesma rota e faixa de horário**, com pelo menos 30 voos de cada lado. A média é
ponderada pelo número de voos dela.

## Como rodar

Precisa de Python 3.12 e cerca de 320 MB para os arquivos da ANAC.

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt

python coletar.py                                    # baixa os 12 meses mais recentes
dbt build --project-dir dbt --profiles-dir dbt       # cria e testa as tabelas
python exportar.py                                   # gera docs/dados.json
python -m http.server --directory docs               # abre em http://localhost:8000
```

Para rodar os testes, que não precisam baixar nada: `pytest`.

## Limitações

- Os números descrevem o passado. Eles não preveem um voo específico.
- A base não informa a causa do atraso nem a matrícula do avião. Por isso não dá para medir quanto
  do atraso veio do voo anterior.
- Com 30 voos, a porcentagem ainda oscila bastante. O site mostra a quantidade ao lado de cada número.
- O fuso é definido por UF. O extremo oeste do Amazonas, uma hora atrás de Manaus, fica com a hora de Manaus.

## Fonte

[ANAC, Voo Regular Ativo (VRA)](https://www.gov.br/anac/pt-br/assuntos/dados-e-estatisticas/historico-de-voos).
Projeto independente, sem vínculo com a ANAC ou com as companhias aéreas.
