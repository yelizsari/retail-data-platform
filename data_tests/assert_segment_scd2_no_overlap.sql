-- SCD2 bütünlüğü (temizlenmiş boyut): müşteri × marka için aralıklar çakışmaz ve
-- tam olarak bir güncel kayıt vardır.
with ordered as (
    select
        customer_id, brand_code, valid_from, valid_to, is_current,
        lead(valid_from) over (partition by customer_id, brand_code order by valid_from) as next_from
    from {{ ref('dim_customer_segment') }}
),

overlapping as (
    select customer_id, brand_code, 'overlap' as issue from ordered where next_from <= valid_to
),

current_counts as (
    select customer_id, brand_code, 'current_count=' || count(*) filter (where is_current) as issue
    from ordered
    group by 1, 2
    having count(*) filter (where is_current) <> 1
)

select * from overlapping
union all
select * from current_counts
