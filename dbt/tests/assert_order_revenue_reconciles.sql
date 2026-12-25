-- Revenue must be identical at item grain and at order grain. A fan-out join would break this.
with item_grain as (select sum(gross_value) as total from {{ ref('fact_order_items') }}),
order_grain as (select sum(item_value + freight_value) as total from {{ ref('fact_orders') }})
select item_grain.total as item_total, order_grain.total as order_total
from item_grain cross join order_grain
where item_grain.total is distinct from order_grain.total
