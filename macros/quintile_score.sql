{#- Marka içinde 1-5 arası skor; eşit değerler aynı skoru alır. -#}
{% macro quintile_score(order_by, partition_by='brand_code') -%}
    cast(greatest(1, ceil(5 * cume_dist() over (partition by {{ partition_by }} order by {{ order_by }}))) as integer)
{%- endmacro %}
