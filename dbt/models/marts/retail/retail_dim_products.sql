{{ config(alias='dim_products', indexes=[{'columns': ['stock_code'], 'unique': true}]) }}

-- Descriptions are typed by hand and vary; use the most frequent one.
select
    stock_code,
    mode() within group (order by description)  as description,
    percentile_cont(0.5) within group (order by unit_price)::numeric(12, 2) as median_price,
    min(invoice_day)                            as first_sold_on
from {{ ref('retail_fact_lines') }}
where line_type = 'sale'
group by stock_code
