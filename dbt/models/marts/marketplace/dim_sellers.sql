{{ config(indexes=[{'columns': ['seller_id'], 'unique': true}]) }}

select * from {{ ref('stg_sellers') }}
