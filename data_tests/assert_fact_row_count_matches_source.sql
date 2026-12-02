-- Fact satır sayısı = ham tablo = son yüklemenin manifest'i. Satır kaybı/çoğalması yakalanır
-- (ör. point-in-time join'de çakışan SCD2 aralığı siparişi ikiye katlardı).
with counts as (
    select
        (select count(*) from {{ ref('fct_transactions') }})                as fact_rows,
        (select count(*) from {{ source('raw', 'transactions') }})          as raw_rows,
        (select manifest_rows from {{ source('raw', 'load_audit') }}
          where table_name = 'transactions'
          order by loaded_at desc limit 1)                                   as manifest_rows
)
select * from counts
where fact_rows <> raw_rows or fact_rows <> manifest_rows
