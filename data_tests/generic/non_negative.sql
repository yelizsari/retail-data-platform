{#- Özel generic test: kolonda negatif değer olmamalı (null'lar hariç). -#}
{% test non_negative(model, column_name) %}
select {{ column_name }} as invalid_value
from {{ model }}
where {{ column_name }} < 0
{% endtest %}
