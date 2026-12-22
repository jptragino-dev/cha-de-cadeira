select
    dia_semana,
    hora_local,
    count(atrasou) as medidos,
    count(*) filter (where atrasou) as atrasados
from {{ ref('fct_voos') }}
group by all
