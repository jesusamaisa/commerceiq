{{ config(alias='fact_orders', indexes=[
    {'columns': ['invoice'], 'unique': true},
    {'columns': ['customer_id', 'ordered_at']},
]) }}

-- One row per invoice, counting only sales that were not reversed afterwards.
select
    invoice,
    max(customer_id)            as customer_id,
    max(country)                as country,
    min(invoiced_at)            as ordered_at,
    min(invoice_day)            as order_day,
    count(*)                    as line_count,
    count(distinct stock_code)  as product_count,
    sum(quantity)               as units,
    sum(line_value)             as order_value
from {{ ref('retail_fact_lines') }}
where line_type = 'sale' and not is_reversed
group by invoice
