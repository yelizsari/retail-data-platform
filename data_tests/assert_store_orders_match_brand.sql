-- Mağaza siparişi, siparişin markasına ait bir mağazada olmalı; online siparişte mağaza olmamalı.
select f.order_id, f.brand_code, f.channel_code, f.store_id, s.brand_code as store_brand
from {{ ref('fct_transactions') }} as f
left join {{ ref('dim_store') }} as s using (store_id)
where (f.channel_code = 'store' and (s.brand_code is null or s.brand_code <> f.brand_code))
   or (f.channel_code = 'online' and f.store_id is not null)
