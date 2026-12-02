-- Müşteri boyutu (SCD1: her çalıştırmada güncel hali). Segment geçmişi ayrı SCD2 boyutta.
with customers as (
    select * from {{ ref('stg_customers') }}
),

purchases as (
    select
        customer_id,
        min(order_date)              as first_order_date,
        max(order_date)              as last_order_date,
        count(*)                     as lifetime_orders,
        count(distinct brand_code)   as brands_purchased
    from {{ ref('stg_transactions') }}
    group by 1
),

store_cities as (
    select distinct city from {{ ref('stg_stores') }}
)

select
    c.customer_id,
    c.customer_type,
    c.gender,
    c.birth_date,
    c.is_birth_date_placeholder,
    case when c.birth_date is not null
         then date_diff('year', c.birth_date, date '{{ var("as_of_date") }}') end as age,
    case
        when c.birth_date is null then 'unknown'
        when date_diff('year', c.birth_date, date '{{ var("as_of_date") }}') < 25 then '<25'
        when date_diff('year', c.birth_date, date '{{ var("as_of_date") }}') < 35 then '25-34'
        when date_diff('year', c.birth_date, date '{{ var("as_of_date") }}') < 45 then '35-44'
        when date_diff('year', c.birth_date, date '{{ var("as_of_date") }}') < 55 then '45-54'
        when date_diff('year', c.birth_date, date '{{ var("as_of_date") }}') < 65 then '55-64'
        else '65+'
    end                                                     as age_band,
    c.city,
    sc.city is not null                                     as lives_in_store_city,
    c.registration_date,
    c.registration_channel,
    c.has_sms_optin,
    c.has_email_optin,
    c.has_sms_optin or c.has_email_optin                    as is_contactable,
    p.first_order_date,
    p.last_order_date,
    coalesce(p.lifetime_orders, 0)                          as lifetime_orders,
    coalesce(p.brands_purchased, 0)                         as brands_purchased,
    coalesce(p.brands_purchased, 0) > 1                     as is_multi_brand
from customers as c
left join purchases as p using (customer_id)
left join store_cities as sc on sc.city = c.city
