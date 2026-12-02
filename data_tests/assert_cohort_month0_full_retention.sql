-- Kohortun 0. ayında tutma oranı tanım gereği %100'dür; değilse kohort mantığı bozuk.
select brand_code, cohort_month, retention_rate
from {{ ref('mart_cohort_retention') }}
where months_since_first_order = 0 and retention_rate <> 1
