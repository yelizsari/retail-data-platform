select
    s.store_id,
    s.brand_code,
    b.brand_name,
    s.city,
    s.store_type,
    s.store_type = 'outlet' as is_outlet
from {{ ref('stg_stores') }} as s
left join {{ ref('brands') }} as b using (brand_code)
