import duckdb

con = duckdb.connect("data/olist_analytics.duckdb")

print("=== 1. 支付方式对比（订单数、总金额、客单价、平均分期数） ===")
q_payment = """
select
    payment_type,
    count(distinct order_id) as orders,
    round(sum(payment_value), 2) as total_payment_value,
    round(avg(payment_value), 2) as avg_payment_value,
    round(avg(payment_installments), 2) as avg_installments
from analytics.fct_payments
where order_status = 'delivered'
group by 1
order by total_payment_value desc
"""
print(con.execute(q_payment).df().to_string(index=False))

print("\n=== 2. 卖家 GMV 分层（Top / Mid / Long-tail） ===")
q_seller_tier = """
with ranked as (
    select
        seller_id,
        total_orders,
        total_gmv,
        late_delivery_rate,
        avg_review_score,
        ntile(5) over (order by total_gmv desc) as gmv_quintile
    from analytics.dim_sellers
    where total_orders > 0
)
select
    case
        when gmv_quintile = 1 then 'Tier 1 (Top 20%)'
        when gmv_quintile in (2, 3) then 'Tier 2 (Mid 40%)'
        else 'Tier 3 (Tail 40%)'
    end as seller_tier,
    count(*) as seller_count,
    round(sum(total_gmv), 2) as tier_gmv,
    round(avg(late_delivery_rate) * 100, 2) as avg_late_rate_pct,
    round(avg(avg_review_score), 2) as avg_review_score
from ranked
group by 1
order by 1
"""
print(con.execute(q_seller_tier).df().to_string(index=False))

print("\n=== 3. 客户复购率概览 ===")
q_repeat = """
select
    case when total_orders >= 2 then 'Repeat (2+ orders)' else 'One-time (1 order)' end as customer_type,
    count(*) as customer_count,
    round(count(*) * 100.0 / sum(count(*)) over (), 2) as pct_customers,
    round(sum(lifetime_gmv), 2) as total_gmv
from analytics.dim_customers
where total_orders > 0
group by 1
"""
print(con.execute(q_repeat).df().to_string(index=False))

con.close()
