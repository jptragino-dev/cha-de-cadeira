-- Uma linha por registro do VRA, só com nomes e tipos arrumados.
select
    "Sigla ICAO Empresa Aérea" as companhia,
    "Empresa Aérea" as companhia_nome,
    "Número Voo" as numero_voo,
    "Código DI" as codigo_di,
    "Código Tipo Linha" as tipo_linha,
    coalesce(try_cast("Número de Assentos" as integer), 0) as assentos,
    "Sigla ICAO Aeroporto Origem" as origem,
    "Descrição Aeroporto Origem" as origem_descricao,
    "Sigla ICAO Aeroporto Destino" as destino,
    "Descrição Aeroporto Destino" as destino_descricao,
    -- a ANAC publica todos os horários no fuso de Brasília
    try_strptime("Partida Prevista", '%d/%m/%Y %H:%M') as partida_prevista,
    try_strptime("Partida Real", '%d/%m/%Y %H:%M') as partida_real,
    try_strptime("Chegada Prevista", '%d/%m/%Y %H:%M') as chegada_prevista,
    try_strptime("Chegada Real", '%d/%m/%Y %H:%M') as chegada_real,
    "Situação Voo" as situacao,
    try_strptime("Referência", '%d/%m/%Y %H:%M:%S')::date as data_referencia
from read_csv(
    '{{ var("arquivos_vra") }}',
    delim = ';', header = true, all_varchar = true, union_by_name = true
)
