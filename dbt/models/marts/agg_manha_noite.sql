-- Mesma rota, manhã contra noite: separa o efeito do horário do efeito da rota.
select
    origem,
    destino,
    count(atrasou) filter (where faixa = 'manha') as medidos_manha,
    count(atrasou) filter (where faixa = 'noite') as medidos_noite,
    avg(atrasou::integer) filter (where faixa = 'manha') as taxa_manha,
    avg(atrasou::integer) filter (where faixa = 'noite') as taxa_noite
from {{ ref('fct_voos') }}
group by origem, destino
having medidos_manha >= {{ var('minimo_voos') }}
   and medidos_noite >= {{ var('minimo_voos') }}
