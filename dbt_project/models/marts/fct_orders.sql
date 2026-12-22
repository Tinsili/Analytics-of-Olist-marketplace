{{ config(materialized='table') }}

with order_items_agg as (
    select
        order_id,
        count(*) as item_count,
        sum(item_price) as gmv,
        sum(freight_value) as total_freight,
        min(seller_id) as primary_seller_id
    from {{ ref('stg_order_items') }}
    group by 1
),
payments_agg as (
    select
        order_id,
        sum(payment_value) as total_paid,
        max(payment_installments) as max_installments
    from {{ ref('stg_payments') }}
    group by 1
),
reviews_agg as (
    select
        order_id,
        avg(review_score) as avg_review_score
    from {{ ref('stg_reviews') }}
    group by 1
)

select
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    o.order_status,
    o.purchased_at,
    o.approved_at,
    o.delivered_customer_at,
    o.estimated_delivery_at,
    o.is_late_delivery,
    datediff('day', o.purchased_at, o.delivered_customer_at) as delivery_days,
    coalesce(i.item_count, 0) as item_count,
    coalesce(i.gmv, 0) as gmv,
    coalesce(i.total_freight, 0) as total_freight,
    i.primary_seller_id,
    coalesce(p.total_paid, 0) as total_paid,
    coalesce(p.max_installments, 0) as max_installments,
    r.avg_review_score
from {{ ref('stg_orders') }} o
left join {{ ref('stg_customers') }} c on o.customer_id = c.customer_id
left join order_items_agg i on o.order_id = i.order_id
left join payments_agg p on o.order_id = p.order_id
left join reviews_agg r on o.order_id = r.order_id
