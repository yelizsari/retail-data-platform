-- Her marka için ilk aydan son aya kadar KPI serisinde boş ay olmamalı (dashboard'da kopukluk).
with expected as (
    select b.brand_code, d.month_start
    from {{ ref('dim_brand') }} as b
    cross join (select distinct month_start from {{ ref('dim_date') }}) as d
)
select e.brand_code, e.month_start
from expected as e
left join {{ ref('mart_brand_monthly_kpis') }} as k using (brand_code, month_start)
where k.brand_code is null
