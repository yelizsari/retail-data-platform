select
    cast(store_id as integer)   as store_id,
    upper(trim(brand))          as brand_code,
    trim(city)                  as city,
    lower(trim(store_type))     as store_type
from {{ source('raw', 'stores') }}
