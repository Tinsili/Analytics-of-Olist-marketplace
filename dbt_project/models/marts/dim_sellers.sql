{{ config(materialized='table') }}

select
    s.seller_id,
    s.seller_city,
    s.seller_state,
    count(distinct i.order_id) as total_orders,
    sum(i.item_price) as total_gmv,
    min(o.purchased_at) as first_order_at,
    max(o.purchased_at) as last_order_at,
    avg(o.is_late_delivery) as late_delivery_rate,
    avg(r.review_score) as avg_review_score
from {{ ref('stg_sellers') }} s
left join {{ ref('stg_order_items') }} i on s.seller_id = i.seller_id
left join {{ ref('stg_orders') }} o on i.order_id = o.order_id
left join {{ ref('stg_reviews') }} r on i.order_id = r.order_id
group by 1, 2, 3
