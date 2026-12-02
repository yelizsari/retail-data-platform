-- Takvim boyutu: ilk siparişten raporlama tarihine kadar her gün.
with bounds as (
    select min(order_date) as start_date, date '{{ var("as_of_date") }}' as end_date
    from {{ ref('stg_transactions') }}
),

days as (
    select cast(unnest(generate_series(start_date, end_date, interval 1 day)) as date) as date_day
    from bounds
)

select
    cast(strftime(date_day, '%Y%m%d') as integer)   as date_key,
    date_day,
    year(date_day)                                  as year,
    quarter(date_day)                               as quarter,
    month(date_day)                                 as month,
    cast(date_trunc('month', date_day) as date)     as month_start,
    isodow(date_day)                                as iso_day_of_week,
    isodow(date_day) in (6, 7)                      as is_weekend,
    month(date_day) in (1, 7)                       as is_sale_month,   -- sezon sonu indirimleri
    month(date_day) = 11                            as is_black_friday_month
from days
