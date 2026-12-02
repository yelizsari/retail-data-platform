select
    upper(trim(brand))                         as brand_code,
    cast(year as integer)                      as threshold_year,
    massclusive_min_tl::decimal(18, 2)         as massclusive_min_amount,
    exclusive_min_tl::decimal(18, 2)           as exclusive_min_amount
from {{ source('raw', 'segment_thresholds') }}
