select voo_id
from {{ ref('fct_voos') }}
where cancelado and atraso_min is not null
