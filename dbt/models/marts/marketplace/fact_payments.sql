{{ config(indexes=[{'columns': ['order_id', 'payment_sequential'], 'unique': true}]) }}

select * from {{ ref('stg_payments') }}
