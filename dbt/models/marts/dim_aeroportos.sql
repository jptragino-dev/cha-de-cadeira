with descricoes as (
    select origem as icao, origem_descricao as descricao from {{ ref('stg_voos') }}
    union all
    select destino, destino_descricao from {{ ref('stg_voos') }}
),

brasileiros as (
    -- o mesmo aeroporto pode ter mais de uma descrição: vale a mais comum
    select icao, mode(descricao) as descricao
    from descricoes
    where descricao like '% - BRASIL'
    group by icao
),

partes as (
    select
        icao,
        descricao,
        string_split(descricao, ' - ')[-3] as cidade,
        string_split(descricao, ' - ')[-2] as uf
    from brasileiros
)

select
    partes.icao,
    conhecidos.iata,
    coalesce(conhecidos.rotulo, partes.cidade) as rotulo,
    partes.uf,
    coalesce(fusos.horas_de_brasilia, 0) as horas_de_brasilia
from partes
left join {{ ref('aeroportos_conhecidos') }} as conhecidos using (icao)
left join {{ ref('fusos_uf') }} as fusos using (uf)
