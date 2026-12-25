select
    p.product_id,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category,
    p.product_name_lenght        as name_length,
    p.product_description_lenght as description_length,
    p.product_photos_qty         as photo_count,
    p.product_weight_g           as weight_g,
    p.product_length_cm::bigint * p.product_height_cm * p.product_width_cm as volume_cm3
from {{ source('raw', 'products') }} as p
left join {{ source('raw', 'category_translation') }} as t using (product_category_name)
