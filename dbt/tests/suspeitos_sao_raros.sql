-- Falha se mais de 0,5% dos voos tiver data impossível: sinal de que a ANAC mudou o formato.
select avg(registro_suspeito::integer) as taxa
from {{ ref('fct_voos') }}
having taxa > 0.005
