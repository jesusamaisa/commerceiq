{{ config(indexes=[{'columns': ['date_day'], 'unique': true}]) }}

select
    d::date                                 as date_day,
    extract(year from d)::int               as year,
    extract(quarter from d)::int            as quarter,
    extract(month from d)::int              as month,
    date_trunc('month', d)::date            as month_start,
    date_trunc('week', d)::date             as week_start,
    extract(isodow from d)::int             as iso_weekday,
    trim(to_char(d, 'Day'))                 as weekday_name,
    extract(isodow from d) in (6, 7)        as is_weekend
from generate_series(
    (select min(purchased_at)::date from {{ ref('stg_orders') }}),
    (select max(greatest(purchased_at, estimated_delivery_at, delivered_at))::date from {{ ref('stg_orders') }}),
    interval '1 day'
) as d
