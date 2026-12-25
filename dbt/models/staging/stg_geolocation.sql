-- The source holds about a million points and a quarter of them are exact duplicates.
-- One median point per zip prefix is enough for distances and is robust to stray coordinates.
select
    geolocation_zip_code_prefix as zip_prefix,
    percentile_cont(0.5) within group (order by geolocation_lat) as latitude,
    percentile_cont(0.5) within group (order by geolocation_lng) as longitude,
    mode() within group (order by geolocation_state)             as state,
    count(*)                                                     as source_points
from {{ source('raw', 'geolocation') }}
-- Bounding box of Brazil: points outside it are data entry errors.
where geolocation_lat between -34 and 6
  and geolocation_lng between -74 and -34
group by geolocation_zip_code_prefix
