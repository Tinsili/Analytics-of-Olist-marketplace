{{ config(materialized='table') }}

select
    p.order_id,
    o.purchased_at,
    o.order_status,
    c.customer_state,
    p.payment_sequential,
    p.payment_type,
    p.payment_installments,
    p.payment_value
from {{ ref('stg_payments') }} p
left join {{ ref('stg_orders') }} o on p.order_id = o.order_id
left join {{ ref('stg_customers') }} c on o.customer_id = c.customer_id
