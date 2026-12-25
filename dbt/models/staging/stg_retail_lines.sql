{{ config(materialized='table') }}

-- Cleaned Online Retail II lines. Every rule that removes or relabels a row lives here.
-- The two workbook sheets both contain 1-9 December 2010. Keep the second sheet's copy.
-- Written as an anti-join on purpose: `not (... and exists (...))` made PostgreSQL rescan
-- the table once per row (see docs/query-optimization.md).
with second_sheet_invoices as (
    select distinct invoice
    from {{ source('raw', 'online_retail') }}
    where source_sheet = 2
),

source_lines as (
    select r.*
    from {{ source('raw', 'online_retail') }} as r
    left join second_sheet_invoices as s2
        on s2.invoice = r.invoice and r.source_sheet = 1
    where s2.invoice is null
)

select
    invoice,
    upper(trim(stock_code))         as stock_code,
    nullif(trim(description), '')   as description,
    quantity,
    invoice_date                    as invoiced_at,
    price                           as unit_price,
    round(quantity * price, 2)      as line_value,
    customer_id,
    country,
    case
        when invoice like 'A%' then 'adjustment'              -- bad debt entries
        when stock_code !~ '^[0-9]{5}' then 'non_product'     -- postage, fees, vouchers, tests
        when invoice like 'C%' then 'cancellation'
        when quantity <= 0 or price <= 0 then 'write_off'     -- damaged, lost or free stock
        else 'sale'
    end                             as line_type
from source_lines
