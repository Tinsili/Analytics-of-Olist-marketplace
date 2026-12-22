select
    order_id,
    customer_id,
    order_status,
    cast(order_purchase_timestamp as timestamp) as purchased_at,
    cast(order_approved_at as timestamp) as approved_at,
    cast(order_delivered_carrier_date as timestamp) as delivered_carrier_at,
    cast(order_delivered_customer_date as timestamp) as delivered_customer_at,
    cast(order_estimated_delivery_date as timestamp) as estimated_delivery_at,
    case
        when order_delivered_customer_date is not null
             and cast(order_delivered_customer_date as timestamp) > cast(order_estimated_delivery_date as timestamp)
        then 1
        else 0
    end as is_late_delivery
from {{ source('raw', 'olist_orders_dataset') }}
