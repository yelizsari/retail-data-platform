{{
    config(
        materialized='incremental',
        unique_key='order_id',
        incremental_strategy='delete+insert',
        on_schema_change='append_new_columns'
    )
}}
-- İşlem fact'i: sipariş başına bir satır (grain = order_id).
-- İnkremental: sadece son yüklenen tarihten `incremental_lookback_days` gün geriye kadar olan
-- siparişler yeniden işlenir (geç gelen/düzeltilen kayıtlar için). `--full-refresh` tamamını kurar.
-- Segment, sipariş TARİHİNDEKİ değerdir (SCD2 point-in-time join), bugünkü değer değil.

with transactions as (
    select * from {{ ref('stg_transactions') }}
    {% if is_incremental() %}
    where order_date >= (
        select max(order_date) - interval {{ var('incremental_lookback_days') }} day from {{ this }}
    )
    {% endif %}
),

customers as (
    select customer_id, customer_type from {{ ref('dim_customer') }}
),

segments as (
    select customer_segment_key, customer_id, brand_code, segment, valid_from, valid_to
    from {{ ref('dim_customer_segment') }}
),

products as (
    select product_category_key, brand_code, category from {{ ref('dim_product_category') }}
)

select
    t.order_id,
    cast(strftime(t.order_date, '%Y%m%d') as integer)        as date_key,
    t.order_date,
    t.customer_id,
    t.brand_code,
    t.channel_code,
    t.store_id,
    p.product_category_key,
    s.customer_segment_key,
    coalesce(s.segment, case when c.customer_type = 'corporate' then 'corporate' else 'unknown' end)
                                                            as segment_at_order,
    t.item_count,
    t.gross_amount,
    t.campaign_discount_rate,
    t.card_discount_rate,
    t.campaign_discount_rate > 0                            as is_campaign_discounted,
    t.gross_amount - t.net_amount                           as discount_amount,
    t.net_amount,
    t.is_returned,
    t.returned_amount,
    t.net_amount - t.returned_amount                        as net_amount_after_returns,
    current_timestamp                                       as _loaded_at
from transactions as t
left join customers as c using (customer_id)
left join products as p
    on p.brand_code = t.brand_code and p.category = t.category
left join segments as s
    on  s.customer_id = t.customer_id
    and s.brand_code = t.brand_code
    and t.order_date between s.valid_from and s.valid_to
