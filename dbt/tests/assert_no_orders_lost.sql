-- Every raw order must reach the fact table.
select r.order_id
from {{ source('raw', 'orders') }} as r
left join {{ ref('fact_orders') }} as f using (order_id)
where f.order_id is null
