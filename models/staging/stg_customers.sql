-- Kaynakta doğum tarihi için iki "eksik" gösterimi var: null ve 1900-01-01 (varsayılan değer).
-- İkisini de null'a çeviriyoruz ama varsayılanı bir bayrakla saklıyoruz (veri kalitesi raporu için).
with source as (
    select * from {{ source('raw', 'customers') }}
)

select
    cast(customer_id as bigint)                                   as customer_id,
    lower(trim(customer_type))                                    as customer_type,
    case upper(trim(gender)) when 'F' then 'F' when 'M' then 'M' else 'U' end as gender,
    case when cast(birth_date as date) = date '1900-01-01' then null
         else cast(birth_date as date) end                        as birth_date,
    coalesce(cast(birth_date as date) = date '1900-01-01', false) as is_birth_date_placeholder,
    trim(city)                                                    as city,
    cast(registration_date as date)                               as registration_date,
    lower(trim(registration_channel))                             as registration_channel,
    coalesce(sms_optin, false)                                    as has_sms_optin,
    coalesce(email_optin, false)                                  as has_email_optin
from source
