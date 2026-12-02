-- Müşteri × marka ilişkisi: ilk/son alışveriş, kohort ayı, ömür boyu değer, güncel segment.
-- Marts katmanındaki RFM ve kohort modellerinin ortak tabanı.
with orders as (
    select
        customer_id,
        brand_code,
        min(order_date)                     as first_order_date,
        max(order_date)                     as last_order_date,
        count(*)                            as order_count,
        sum(item_count)                     as item_count,
        sum(net_amount)                     as net_revenue,
        sum(net_amount_after_returns)       as net_revenue_after_returns,
        avg(is_returned::int)               as return_rate,
        avg(is_campaign_discounted::int)    as discounted_order_share,
        avg((channel_code = 'online')::int) as online_order_share
    from {{ ref('fct_transactions') }}
    group by 1, 2
),

current_segment as (
    select customer_id, brand_code, segment
    from {{ ref('dim_customer_segment') }}
    where is_current
)

select
    o.customer_id,
    o.brand_code,
    c.customer_type,
    cast(date_trunc('month', o.first_order_date) as date)   as cohort_month,
    o.first_order_date,
    o.last_order_date,
    date_diff('day', o.last_order_date, date '{{ var("as_of_date") }}') as recency_days,
    date_diff('day', o.first_order_date, date '{{ var("as_of_date") }}') as tenure_days,
    o.order_count,
    o.item_count,
    o.net_revenue,
    o.net_revenue_after_returns,
    round(o.net_revenue / o.order_count, 2)                 as avg_order_value,
    o.return_rate,
    o.discounted_order_share,
    o.online_order_share,
    coalesce(cs.segment, case when c.customer_type = 'corporate' then 'corporate' else 'unknown' end)
                                                            as current_segment
from orders as o
left join {{ ref('dim_customer') }} as c using (customer_id)
left join current_segment as cs using (customer_id, brand_code)
