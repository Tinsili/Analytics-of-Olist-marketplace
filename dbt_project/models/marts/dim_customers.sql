{{ config(materialized='table') }}

select
    c.customer_unique_id,
    any_value(c.customer_city) as customer_city,
    any_value(c.customer_state) as customer_state,
    count(distinct o.order_id) as total_orders,
    sum(coalesce(i.item_price, 0)) as lifetime_gmv,
    min(o.purchased_at) as first_order_at,
    max(o.purchased_at) as last_order_at,
    avg(o.is_late_delivery) as late_delivery_rate
from {{ ref('stg_customers') }} c
left join {{ ref('stg_orders') }} o on c.customer_id = o.customer_id
left join {{ ref('stg_order_items') }} i on o.order_id = i.order_id
group by 1
