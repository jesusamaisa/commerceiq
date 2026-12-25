{{ config(indexes=[{'columns': ['zip_prefix'], 'unique': true}]) }}

select
    zip_prefix,
    state,
    latitude,
    longitude
from {{ ref('stg_geolocation') }}
