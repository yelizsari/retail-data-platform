-- Tip ve isim temizliği; iş kuralı yok. Tutarlar TL, 2 ondalık.
with source as (
    select * from {{ source('raw', 'transactions') }}
)

select
    cast(order_id as bigint)                         as order_id,
    cast(customer_id as bigint)                      as customer_id,
    upper(trim(brand))                               as brand_code,
    cast(order_date as date)                         as order_date,
    lower(trim(channel))                             as channel_code,
    cast(store_id as integer)                        as store_id,      -- online siparişte null
    lower(trim(category))                            as category,
    cast(n_items as integer)                         as item_count,
    round(gross_amount, 2)::decimal(18, 2)           as gross_amount,
    round(campaign_discount_rate, 4)::decimal(6, 4)  as campaign_discount_rate,
    round(card_discount_rate, 4)::decimal(6, 4)      as card_discount_rate,
    round(net_amount, 2)::decimal(18, 2)             as net_amount,
    coalesce(is_returned, false)                     as is_returned,
    round(coalesce(returned_amount, 0), 2)::decimal(18, 2) as returned_amount
from source
