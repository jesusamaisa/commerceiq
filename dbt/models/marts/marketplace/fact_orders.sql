{{ config(indexes=[
    {'columns': ['order_id'], 'unique': true},
    {'columns': ['customer_unique_id', 'purchased_at']},
    {'columns': ['purchase_date']},
]) }}

-- One row per order. Items, payments and reviews are aggregated to order grain first,
-- because joining them directly would multiply rows and inflate revenue.
with items as (
    select
        order_id,
        count(*)                   as item_count,
        count(distinct seller_id)  as seller_count,
        sum(price)                 as item_value,
        sum(freight_value)         as freight_value
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments as (
    select
        order_id,
        sum(payment_value)         as payment_value,
        max(payment_installments)  as max_installments
    from {{ ref('stg_payments') }}
    group by order_id
)

select
    o.order_id,
    c.customer_unique_id,
    c.zip_prefix                             as customer_zip_prefix,
    c.state                                  as customer_state,
    o.order_status,
    o.order_status not in ('canceled', 'unavailable') as is_valid_sale,
    o.purchased_at,
    o.purchased_at::date                     as purchase_date,
    o.delivered_at,
    o.estimated_delivery_at,
    coalesce(i.item_count, 0)                as item_count,
    coalesce(i.seller_count, 0)              as seller_count,
    coalesce(i.item_value, 0)                as item_value,
    coalesce(i.freight_value, 0)             as freight_value,
    p.payment_value,
    p.max_installments,
    r.review_score,
    round((extract(epoch from o.delivered_at - o.purchased_at) / 86400)::numeric, 2) as delivery_days,
    -- The promise is a calendar date, so an order is late only from the next day on.
    o.delivered_at::date - o.estimated_delivery_at::date                             as delay_days,
    o.delivered_at::date > o.estimated_delivery_at::date                             as is_late
from {{ ref('stg_orders') }} as o
inner join {{ ref('stg_customers') }} as c using (customer_id)
left join items as i using (order_id)
left join payments as p using (order_id)
left join {{ ref('stg_reviews') }} as r using (order_id)
