{{ config(indexes=[
    {'columns': ['order_id', 'order_item_id'], 'unique': true},
    {'columns': ['product_id']},
    {'columns': ['seller_id']},
]) }}

select
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    o.purchased_at,
    o.purchased_at::date        as purchase_date,
    o.order_status,
    i.price,
    i.freight_value,
    i.price + i.freight_value   as gross_value
from {{ ref('stg_order_items') }} as i
inner join {{ ref('stg_orders') }} as o using (order_id)
