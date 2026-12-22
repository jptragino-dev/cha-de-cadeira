select
    mes,
    count(*) as voos,
    avg(atrasou::integer) as taxa_atraso,
    avg(cancelado::integer) as taxa_cancelamento
from {{ ref('fct_voos') }}
group by mes
