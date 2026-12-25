-- The lookup an API or a CRM screen runs for one customer.
SELECT order_id, purchased_at, item_value + freight_value AS order_value
FROM marketplace.fact_orders
WHERE customer_unique_id = %(customer_id)s
ORDER BY purchased_at DESC;
