{{ config(alias='fact_lines', indexes=[
    {'columns': ['invoice']},
    {'columns': ['customer_id', 'invoiced_at']},
    {'columns': ['stock_code']},
]) }}

-- Product lines only. A sale that was later cancelled in full (same customer, product and
-- quantity) is flagged: the largest orders in this data are typing errors reversed minutes later.
-- Models must filter on `reversed_at` instead of `is_reversed`, which knows the future.
with numbered as (
    select
        *,
        row_number() over (
            partition by line_type, customer_id, stock_code, abs(quantity)
            order by invoiced_at, invoice
        ) as occurrence
    from {{ ref('stg_retail_lines') }}
    where line_type in ('sale', 'cancellation')
)

select
    s.invoice,
    s.stock_code,
    s.description,
    s.quantity,
    s.invoiced_at,
    s.invoiced_at::date     as invoice_day,
    s.unit_price,
    s.line_value,
    s.customer_id,
    s.country,
    s.line_type,
    c.invoiced_at           as reversed_at,
    c.invoice is not null   as is_reversed
from numbered as s
left join numbered as c
    on s.line_type = 'sale'
    and c.line_type = 'cancellation'
    and c.customer_id = s.customer_id
    and c.stock_code = s.stock_code
    and c.quantity = -s.quantity
    and c.occurrence = s.occurrence
    and c.invoiced_at >= s.invoiced_at
