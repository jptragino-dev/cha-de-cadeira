select
    origem,
    destino,
    companhia,
    faixa,
    count(*) as voos,
    count(atrasou) as medidos,
    count(*) filter (where atrasou) as atrasados,
    count(*) filter (where cancelado) as cancelados
from {{ ref('fct_voos') }}
group by all
