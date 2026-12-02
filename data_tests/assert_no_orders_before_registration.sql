-- Müşteri, kayıt tarihinden önce sipariş veremez.
select f.order_id, f.order_date, c.registration_date
from {{ ref('fct_transactions') }} as f
join {{ ref('dim_customer') }} as c using (customer_id)
where f.order_date < c.registration_date
