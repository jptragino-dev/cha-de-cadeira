-- Comparar o total de cada companhia é injusto: cada uma voa rotas e horários
-- diferentes. Aqui cada uma só é comparada com as concorrentes que voam a
-- mesma rota na mesma faixa de horário.
with grandes as (
    select companhia
    from {{ ref('fct_voos') }}
    group by companhia
    having count(*) >= {{ var('minimo_voos_companhia') }}
),

celulas as (
    select
        *,
        sum(medidos) over celula - medidos as medidos_outras,
        sum(atrasados) over celula - atrasados as atrasados_outras
    from {{ ref('agg_rotas') }}
    window celula as (partition by origem, destino, faixa)
),

justa as (
    select
        companhia,
        sum(medidos) as voos_comparaveis,
        sum(atrasados) / sum(medidos) as taxa_propria,
        sum(medidos * atrasados_outras / medidos_outras) / sum(medidos) as taxa_concorrentes
    from celulas
    where medidos >= {{ var('minimo_voos') }}
      and medidos_outras >= {{ var('minimo_voos') }}
    group by companhia
    having sum(medidos) >= {{ var('minimo_voos_comparaveis') }}
),

geral as (
    select
        companhia,
        count(*) as voos,
        avg(atrasou::integer) as taxa_atraso,
        avg(cancelado::integer) as taxa_cancelamento,
        median(atraso_min) filter (where atrasou) as mediana_quando_atrasa
    from {{ ref('fct_voos') }}
    group by companhia
)

select
    geral.*,
    justa.voos_comparaveis,
    justa.taxa_propria,
    justa.taxa_concorrentes,
    justa.taxa_propria - justa.taxa_concorrentes as diferenca_justa
from geral
inner join grandes using (companhia)
left join justa using (companhia)
