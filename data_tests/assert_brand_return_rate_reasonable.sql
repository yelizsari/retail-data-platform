-- Marka genelinde iade oranı (sipariş bazında) %2-%20 bandında olmalı. Bandın dışı genellikle
-- kaynakta iade bayrağının bozulduğunu ya da iade akışının durduğunu gösterir.
select brand_code, avg(is_returned::int) as return_rate
from {{ ref('fct_transactions') }}
group by 1
having avg(is_returned::int) not between 0.02 and 0.20
