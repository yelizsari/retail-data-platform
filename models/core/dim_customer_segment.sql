-- Sadakat segmenti, SCD Tip 2 (müşteri × marka).
--
-- Kaynak zaten valid_from/valid_to taşıyor ama küçük bir oranda ÇAKIŞAN aralıklar var
-- (aynı gün iki kayıt, ya da yeni kayıt açılırken önceki kapanmamış). Point-in-time join'in
-- her sipariş için TEK segment döndürmesi gerektiği için burada deterministik olarak çözülür:
--   1) aynı valid_from'da birden fazla kayıt -> en yüksek segment kalır
--   2) bir sonraki kayıt başladıysa önceki kayıt bir gün önce kapatılır
-- Düzeltilen satırlar is_overlap_corrected = true ile işaretlenir (kalite raporunda sayılır).
with src as (
    select
        *,
        case segment when 'exclusive' then 4 when 'massclusive' then 3 when 'mass' then 2 else 1 end
            as segment_rank,
        count(*) over (partition by customer_id, brand_code, valid_from) as same_day_records
    from {{ ref('stg_segment_history') }}
),

deduplicated as (
    select *
    from src
    qualify row_number() over (
        partition by customer_id, brand_code, valid_from
        order by segment_rank desc, valid_to desc, change_reason
    ) = 1
),

sequenced as (
    select
        *,
        lead(valid_from) over (partition by customer_id, brand_code order by valid_from) as next_valid_from
    from deduplicated
)

select
    {{ dbt_utils.generate_surrogate_key(['customer_id', 'brand_code', 'valid_from']) }}
                                                        as customer_segment_key,
    customer_id,
    brand_code,
    segment,
    segment_rank,
    change_reason,
    basis_net_revenue,
    valid_from,
    case when next_valid_from is not null and next_valid_from <= valid_to
         then cast(next_valid_from - interval 1 day as date)
         else valid_to end                              as valid_to,
    next_valid_from is null                             as is_current,
    same_day_records > 1
        or (next_valid_from is not null and next_valid_from <= valid_to)
                                                        as is_overlap_corrected
from sequenced
