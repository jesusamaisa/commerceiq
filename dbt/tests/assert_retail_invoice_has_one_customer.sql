-- fact_orders takes max(customer_id) per invoice, which is only valid if there is a single one.
select invoice, count(distinct customer_id) as customers
from {{ ref('stg_retail_lines') }}
group by invoice
having count(distinct customer_id) > 1
