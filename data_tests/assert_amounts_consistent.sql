-- Tutar mantığı: net <= brüt, iade <= net, iade bayrağı ile iade tutarı uyumlu.
select order_id, gross_amount, net_amount, returned_amount, is_returned
from {{ ref('fct_transactions') }}
where net_amount > gross_amount + 0.01
   or returned_amount > net_amount + 0.01
   or (is_returned and returned_amount = 0)
   or (not is_returned and returned_amount > 0)
