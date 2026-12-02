{{ config(severity='warn', warn_if='>0', error_if='>' ~ var('max_source_segment_overlaps', 1000)) }}
-- KAYNAK veri kalitesi izlemesi: ham segment geçmişinde çakışan aralıklar.
-- Core katmanı bunları düzeltir; burada sadece görünür kılıyoruz (warn). Sayı patlarsa
-- (eşik: max_source_segment_overlaps) kaynakta yeni bir hata var demektir -> error.
select customer_id, brand_code, valid_from, valid_to, next_from
from (
    select *, lead(valid_from) over (partition by customer_id, brand_code order by valid_from, valid_to) as next_from
    from {{ ref('stg_segment_history') }}
)
where next_from <= valid_to
