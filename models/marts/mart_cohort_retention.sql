-- Kohort tutma: ilk alışveriş ayına göre kohortlar, sonraki aylarda tekrar alışveriş yapan oran.
-- Sadece bireysel müşteriler (kurumsal siparişler takvime bağlı, kohort davranışı farklı).
with customers as (
    select customer_id, brand_code, cohort_month
    from {{ ref('dim_customer_brand') }}
    where customer_type = 'individual'
),

activity as (
    select distinct
        f.customer_id,
        f.brand_code,
        cast(date_trunc('month', f.order_date) as date) as activity_month
    from {{ ref('fct_transactions') }} as f
),

cohort_activity as (
    select
        c.brand_code,
        c.cohort_month,
        date_diff('month', c.cohort_month, a.activity_month) as months_since_first_order,
        count(distinct c.customer_id)                        as active_customers
    from customers as c
    join activity as a using (customer_id, brand_code)
    group by 1, 2, 3
),

cohort_size as (
    select brand_code, cohort_month, count(*) as cohort_customers
    from customers
    group by 1, 2
)

select
    ca.brand_code,
    ca.cohort_month,
    year(ca.cohort_month)                                   as cohort_year,
    ca.months_since_first_order,
    cs.cohort_customers,
    ca.active_customers,
    round(ca.active_customers / cs.cohort_customers, 4)     as retention_rate
from cohort_activity as ca
join cohort_size as cs using (brand_code, cohort_month)
