-- A few orders were reviewed more than once, and some review ids cover several orders.
-- Keep the latest answer per order so that joining reviews never multiplies orders.
with ranked as (
    select
        review_id,
        order_id,
        review_score,
        nullif(trim(review_comment_message), '') is not null as has_comment,
        review_creation_date    as created_at,
        review_answer_timestamp as answered_at,
        row_number() over (
            partition by order_id
            order by review_answer_timestamp desc, review_id
        ) as recency_rank
    from {{ source('raw', 'order_reviews') }}
)

select
    review_id,
    order_id,
    review_score,
    has_comment,
    created_at,
    answered_at
from ranked
where recency_rank = 1
