-- "Ürün" boyutu: kaynakta SKU yok, en ince ürün seviyesi marka × kategori.
select
    {{ dbt_utils.generate_surrogate_key(['brand_code', 'category']) }} as product_category_key,
    brand_code,
    category,
    category_group,
    is_apparel
from {{ ref('categories') }}
