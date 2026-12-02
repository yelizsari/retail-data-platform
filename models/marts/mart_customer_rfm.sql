-- Müşteri değeri: marka bazında RFM skorları (1-5) ve aksiyon alınabilir RFM segmenti.
-- Skorlar marka içinde beşte birlik dilimlerdir; 5 = en iyi (en yakın / en sık / en çok harcayan).
-- ntile yerine cume_dist: eşit değerler (ör. tek siparişli binlerce müşteri) aynı skoru alır,
-- müşteri id'sine göre keyfi olarak farklı dilimlere bölünmez.
with base as (
    select * from {{ ref('dim_customer_brand') }}
),

scored as (
    select
        *,
        {{ quintile_score('recency_days desc') }}              as r_score,
        {{ quintile_score('order_count') }}                    as f_score,
        {{ quintile_score('net_revenue_after_returns') }}      as m_score,
        ntile(10) over (partition by brand_code order by net_revenue_after_returns desc, customer_id)
                                                                                               as value_decile
    from base
)

select
    customer_id,
    brand_code,
    customer_type,
    current_segment,
    cohort_month,
    first_order_date,
    last_order_date,
    recency_days,
    order_count                     as frequency,
    net_revenue_after_returns       as monetary,
    avg_order_value,
    r_score,
    f_score,
    m_score,
    r_score * 100 + f_score * 10 + m_score as rfm_code,
    -- Kurallar skora + ham sipariş sayısına bakar: tek siparişli müşteri (frekans eşitliği yüzünden
    -- skoru markaya göre 2-3 olabilir) her zaman 'new' ya da 'hibernating' olarak ayrışır.
    case
        when r_score >= 4 and f_score >= 4 and m_score >= 4 then 'champions'
        when r_score >= 3 and f_score >= 4                  then 'loyal'
        when r_score >= 4 and order_count = 1               then 'new'
        when r_score >= 4                                   then 'potential_loyalist'
        when r_score <= 2 and f_score = 5 and m_score >= 4  then 'cant_lose'
        when r_score <= 2 and order_count >= 2              then 'at_risk'
        when r_score <= 2                                   then 'hibernating'
        else 'need_attention'
    end                             as rfm_segment,
    value_decile,
    recency_days <= 365             as is_active_12m
from scored
