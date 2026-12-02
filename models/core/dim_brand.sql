with brands as (
    select * from {{ ref('brands') }}
),

stores as (
    select brand_code, count(*) as store_count, count(distinct city) as store_city_count
    from {{ ref('stg_stores') }}
    group by 1
)

select
    b.brand_code,
    b.brand_name,
    b.positioning,
    b.target_audience,
    b.launched_year,
    coalesce(s.store_count, 0)      as store_count,
    coalesce(s.store_city_count, 0) as store_city_count
from brands as b
left join stores as s using (brand_code)
