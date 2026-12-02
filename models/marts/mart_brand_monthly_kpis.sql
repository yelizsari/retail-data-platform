-- Marka × ay KPI tablosu (yönetim raporu / dashboard kaynağı).
with tx as (
    select
        f.*,
        cast(date_trunc('month', f.order_date) as date) as month_start,
        cb.cohort_month
    from {{ ref('fct_transactions') }} as f
    left join {{ ref('dim_customer_brand') }} as cb using (customer_id, brand_code)
),

monthly as (
    select
        brand_code,
        month_start,
        count(*)                                                        as orders,
        count(distinct customer_id)                                     as active_customers,
        count(distinct customer_id) filter (where cohort_month = month_start) as new_customers,
        sum(item_count)                                                 as items_sold,
        sum(gross_amount)                                               as gross_revenue,
        sum(discount_amount)                                            as discount_amount,
        sum(net_amount)                                                 as net_revenue,
        sum(returned_amount)                                            as returned_amount,
        sum(net_amount_after_returns)                                   as net_revenue_after_returns,
        sum(net_amount) filter (where segment_at_order in ('massclusive', 'exclusive'))
                                                                        as top_tier_net_revenue,
        avg(is_returned::int)                                           as return_rate_orders,
        avg(is_campaign_discounted::int)                                as discounted_order_share,
        avg((channel_code = 'online')::int)                             as online_order_share
    from tx
    group by 1, 2
)

select
    m.brand_code,
    b.brand_name,
    m.month_start,
    m.orders,
    m.active_customers,
    m.new_customers,
    m.active_customers - m.new_customers                                as returning_customers,
    m.items_sold,
    m.gross_revenue,
    m.discount_amount,
    m.net_revenue,
    m.returned_amount,
    m.net_revenue_after_returns,
    round(m.net_revenue / m.orders, 2)                                  as avg_order_value,
    round(m.items_sold / m.orders, 3)                                   as items_per_order,
    round(m.return_rate_orders, 4)                                      as return_rate_orders,
    round(m.returned_amount / nullif(m.net_revenue, 0), 4)              as return_rate_value,
    round(m.discount_amount / nullif(m.gross_revenue, 0), 4)            as discount_depth,
    round(m.discounted_order_share, 4)                                  as discounted_order_share,
    round(m.online_order_share, 4)                                      as online_order_share,
    round(coalesce(m.top_tier_net_revenue, 0) / nullif(m.net_revenue, 0), 4) as top_tier_revenue_share,
    round(m.net_revenue / nullif(lag(m.net_revenue, 1) over w, 0) - 1, 4)  as net_revenue_mom,
    round(m.net_revenue / nullif(lag(m.net_revenue, 12) over w, 0) - 1, 4) as net_revenue_yoy,
    round(m.active_customers / nullif(lag(m.active_customers, 12) over w, 0) - 1, 4)
                                                                        as active_customers_yoy
from monthly as m
left join {{ ref('dim_brand') }} as b using (brand_code)
window w as (partition by m.brand_code order by m.month_start)
