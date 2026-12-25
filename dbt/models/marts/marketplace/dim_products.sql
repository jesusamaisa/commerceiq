{{ config(indexes=[{'columns': ['product_id'], 'unique': true}, {'columns': ['category']}]) }}

select * from {{ ref('stg_products') }}
