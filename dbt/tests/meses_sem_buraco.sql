-- Falha se faltar um mês no meio do período.
select mes
from (select mes, lead(mes) over (order by mes) as proximo from {{ ref('agg_meses') }})
where proximo is not null and proximo <> mes + interval 1 month
