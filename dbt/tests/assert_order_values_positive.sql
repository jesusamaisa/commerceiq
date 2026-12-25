select invoice, order_value from {{ ref('retail_fact_orders') }} where order_value <= 0
