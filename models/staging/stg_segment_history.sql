select
    cast(customer_id as bigint)         as customer_id,
    upper(trim(brand))                  as brand_code,
    lower(trim(segment))                as segment,
    cast(valid_from as date)            as valid_from,
    cast(valid_to as date)              as valid_to,
    lower(trim(reason))                 as change_reason,
    round(basis_net_revenue, 2)::decimal(18, 2) as basis_net_revenue
from {{ source('raw', 'segment_history') }}
