-- Ciro mutabakatı: ham kaynak = fact = aylık mart (1 TL tolerans). Katmanlar arası para kaybolmamalı.
with totals as (
    select
        (select round(sum(net_amount), 2) from {{ source('raw', 'transactions') }}) as raw_net,
        (select sum(net_amount) from {{ ref('fct_transactions') }})                  as fact_net,
        (select sum(net_revenue) from {{ ref('mart_brand_monthly_kpis') }})          as mart_net
)
select * from totals
where abs(raw_net - fact_net) > 1 or abs(fact_net - mart_net) > 1
