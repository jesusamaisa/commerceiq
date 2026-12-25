{{ config(indexes=[{'columns': ['customer_unique_id'], 'unique': true}]) }}

-- One row per person. The address is the one used on the most recent order.
with ranked as (
    select
        c.customer_unique_id,
        c.zip_prefix,
        c.city,
        c.state,
        min(o.purchased_at) over (partition by c.customer_unique_id) as first_order_at,
        max(o.purchased_at) over (partition by c.customer_unique_id) as last_order_at,
        count(*) over (partition by c.customer_unique_id)            as order_count,
        row_number() over (
            partition by c.customer_unique_id
            order by o.purchased_at desc, o.order_id
        ) as recency_rank
    from {{ ref('stg_customers') }} as c
    inner join {{ ref('stg_orders') }} as o using (customer_id)
)

select
    customer_unique_id,
    zip_prefix,
    city,
    state,
    first_order_at,
    last_order_at,
    order_count
from ranked
where recency_rank = 1
