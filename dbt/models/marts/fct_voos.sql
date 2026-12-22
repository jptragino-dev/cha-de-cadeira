-- Voos domésticos regulares de passageiros, um por linha.
with escopo as (
    select *
    from {{ ref('stg_voos') }}
    where tipo_linha = 'N'                -- doméstico de passageiros
      and codigo_di = '0'                 -- voo regular, sem extras e fretamentos
      and assentos > 0                    -- fora os cargueiros
      and partida_prevista is not null    -- sem previsão não existe atraso
      and chegada_prevista is not null
    qualify row_number() over (
        partition by companhia, numero_voo, origem, destino, partida_prevista
        order by chegada_real nulls last
    ) = 1
),

medidos as (
    select
        escopo.*,
        partida_prevista + to_hours(aeroportos.horas_de_brasilia::integer) as partida_local,
        date_diff('minute', chegada_prevista, chegada_real) as minutos
    from escopo
    inner join {{ ref('dim_aeroportos') }} as aeroportos on escopo.origem = aeroportos.icao
)

select
    md5(concat_ws('|', companhia, numero_voo, origem, destino, partida_prevista)) as voo_id,
    companhia,
    numero_voo,
    origem,
    destino,
    partida_local,
    hour(partida_local) as hora_local,
    isodow(partida_local) as dia_semana,
    case
        when hour(partida_local) < 6 then 'madrugada'
        when hour(partida_local) < 12 then 'manha'
        when hour(partida_local) < 18 then 'tarde'
        else 'noite'
    end as faixa,
    date_trunc('month', data_referencia)::date as mes,
    situacao = 'CANCELADO' as cancelado,
    -- mais de 24 h de atraso ou 2 h de adiantamento é erro de data no registro
    coalesce(minutos not between -120 and 1440, false) as registro_suspeito,
    case when minutos between -120 and 1440 then minutos end as atraso_min,
    case
        when minutos between -120 and 1440 then minutos >= {{ var('minutos_atraso') }}
    end as atrasou
from medidos
