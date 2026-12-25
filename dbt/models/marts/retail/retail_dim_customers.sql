{{ config(alias='dim_customers', indexes=[{'columns': ['customer_id'], 'unique': true}]) }}

select
    customer_id,
    mode() within group (order by country)  as country,
    min(ordered_at)                         as first_order_at,
    max(ordered_at)                         as last_order_at,
    date_trunc('month', min(ordered_at))::date as cohort_month,
    count(*)                                as order_count,
    sum(order_value)                        as total_spent
from {{ ref('retail_fact_orders') }}
where customer_id is not null
group by customer_id
