import os
import duckdb
import pandas as pd

# Ensure output directory exists
os.makedirs("data/bi_exports", exist_ok=True)

con = duckdb.connect("data/olist_analytics.duckdb", read_only=True)

# ---------------------------------------------------------
# 1. Order-level details & 3-stage delay breakdown (#5 & Dashboard Pages 1/3)
# ---------------------------------------------------------
orders_query = """
WITH order_items_agg AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(price) AS gmv,
        SUM(freight_value) AS freight_value,
        -- For multi-seller orders, pick the primary seller (highest price item)
        ARG_MAX(seller_id, price) AS seller_id,
        ARG_MAX(product_id, price) AS product_id
    FROM raw.olist_order_items_dataset
    GROUP BY order_id
),
reviews_agg AS (
    SELECT
        order_id,
        AVG(review_score) AS review_score
    FROM raw.olist_order_reviews_dataset
    GROUP BY order_id
),
products_en AS (
    SELECT
        p.product_id,
        COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category
    FROM raw.olist_products_dataset p
    LEFT JOIN raw.product_category_name_translation t
        ON p.product_category_name = t.product_category_name
)
SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_state,
    oi.seller_id,
    s.seller_state,
    pe.category,
    o.order_status,
    STRFTIME(CAST(o.order_purchase_timestamp AS TIMESTAMP), '%Y-%m') AS order_month,
    CAST(o.order_purchase_timestamp AS TIMESTAMP) AS purchase_ts,
    CAST(o.order_approved_at AS TIMESTAMP) AS approved_ts,
    CAST(o.order_delivered_carrier_date AS TIMESTAMP) AS carrier_ts,
    CAST(o.order_delivered_customer_date AS TIMESTAMP) AS delivered_ts,
    CAST(o.order_estimated_delivery_date AS TIMESTAMP) AS estimated_ts,
    -- Revenue & review score
    COALESCE(oi.item_count, 0) AS item_count,
    ROUND(COALESCE(oi.gmv, 0), 2) AS gmv,
    ROUND(COALESCE(oi.freight_value, 0), 2) AS freight_value,
    r.review_score,
    -- Late delivery flag (delivered orders only)
    CASE
        WHEN o.order_status = 'delivered'
             AND o.order_delivered_customer_date IS NOT NULL
             AND CAST(o.order_delivered_customer_date AS TIMESTAMP) > CAST(o.order_estimated_delivery_date AS TIMESTAMP)
        THEN 1
        WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
        THEN 0
        ELSE NULL
    END AS is_late,
    -- 3-stage delivery breakdown (in days)
    ROUND(DATE_DIFF('second', CAST(o.order_purchase_timestamp AS TIMESTAMP), CAST(o.order_approved_at AS TIMESTAMP)) / 86400.0, 2) AS approval_days,
    ROUND(DATE_DIFF('second', CAST(o.order_approved_at AS TIMESTAMP), CAST(o.order_delivered_carrier_date AS TIMESTAMP)) / 86400.0, 2) AS seller_handling_days,
    ROUND(DATE_DIFF('second', CAST(o.order_delivered_carrier_date AS TIMESTAMP), CAST(o.order_delivered_customer_date AS TIMESTAMP)) / 86400.0, 2) AS carrier_transit_days,
    ROUND(DATE_DIFF('second', CAST(o.order_purchase_timestamp AS TIMESTAMP), CAST(o.order_delivered_customer_date AS TIMESTAMP)) / 86400.0, 2) AS total_delivery_days,
    ROUND(DATE_DIFF('second', CAST(o.order_purchase_timestamp AS TIMESTAMP), CAST(o.order_estimated_delivery_date AS TIMESTAMP)) / 86400.0, 2) AS promised_days
FROM raw.olist_orders_dataset o
LEFT JOIN raw.olist_customers_dataset c ON o.customer_id = c.customer_id
LEFT JOIN order_items_agg oi ON o.order_id = oi.order_id
LEFT JOIN raw.olist_sellers_dataset s ON oi.seller_id = s.seller_id
LEFT JOIN products_en pe ON oi.product_id = pe.product_id
LEFT JOIN reviews_agg r ON o.order_id = r.order_id
WHERE CAST(o.order_purchase_timestamp AS TIMESTAMP) >= '2017-01-01'
  AND CAST(o.order_purchase_timestamp AS TIMESTAMP) < '2018-09-01'
"""

df_orders = con.execute(orders_query).df()

# Nullify anomalous negative durations before calculating stage averages
for col in ["approval_days", "seller_handling_days", "carrier_transit_days", "total_delivery_days"]:
    df_orders.loc[df_orders[col] < 0, col] = None

df_orders.to_csv("data/bi_exports/bi_orders_delay_breakdown.csv", index=False)
print(f"[1/3] Exported: bi_orders_delay_breakdown.csv ({len(df_orders):,} rows)")

# ---------------------------------------------------------
# 2. Delay stage summary: On-Time vs. Late
# ---------------------------------------------------------
delivered = df_orders[df_orders["is_late"].notna()].copy()
delay_summary = (
    delivered.groupby("is_late")[["approval_days", "seller_handling_days", "carrier_transit_days", "total_delivery_days", "review_score"]]
    .mean()
    .round(2)
    .reset_index()
)
delay_summary["status"] = delay_summary["is_late"].map({0: "On-Time", 1: "Late"})
delay_summary.to_csv("data/bi_exports/bi_delay_stage_summary.csv", index=False)
print("\n=== 3-Stage Delay Breakdown Summary (Days) ===")
print(delay_summary[["status", "approval_days", "seller_handling_days", "carrier_transit_days", "total_delivery_days", "review_score"]].to_string(index=False))

# ---------------------------------------------------------
# 3. Seller health scoring (#4 & Dashboard Page 2)
# ---------------------------------------------------------
# Bayesian smoothing to prevent low-volume sellers from skewing late rates (e.g., 1/1 = 100%)
global_late_rate = delivered["is_late"].mean()
global_review = delivered["review_score"].mean()
PRIOR_WEIGHT = 10  # Equivalent to 10 virtual prior orders

seller_base = df_orders.groupby(["seller_id", "seller_state"]).agg(
    total_orders=("order_id", "count"),
    delivered_orders=("is_late", lambda x: x.notna().sum()),
    late_orders=("is_late", lambda x: (x == 1).sum()),
    canceled_orders=("order_status", lambda x: (x == "canceled").sum()),
    total_gmv=("gmv", "sum"),
    avg_review=("review_score", "mean"),
    avg_handling_days=("seller_handling_days", "mean"),
).reset_index()

# Keep sellers with at least 1 delivered order
seller_base = seller_base[seller_base["delivered_orders"] >= 1].copy()
seller_base["raw_late_rate"] = seller_base["late_orders"] / seller_base["delivered_orders"]
seller_base["smoothed_late_rate"] = (
    (seller_base["late_orders"] + PRIOR_WEIGHT * global_late_rate)
    / (seller_base["delivered_orders"] + PRIOR_WEIGHT)
)
seller_base["smoothed_review"] = (
    (seller_base["avg_review"].fillna(global_review) * seller_base["delivered_orders"] + PRIOR_WEIGHT * global_review)
    / (seller_base["delivered_orders"] + PRIOR_WEIGHT)
)
seller_base["cancel_rate"] = seller_base["canceled_orders"] / seller_base["total_orders"]

# GMV trend: compare monthly avg GMV in 2018-01~08 vs. 2017
gmv_2017 = df_orders[df_orders["order_month"] < "2018-01"].groupby("seller_id")["gmv"].sum() / 12.0
gmv_2018 = df_orders[df_orders["order_month"] >= "2018-01"].groupby("seller_id")["gmv"].sum() / 8.0
seller_base["monthly_gmv_2017"] = seller_base["seller_id"].map(gmv_2017).fillna(0)
seller_base["monthly_gmv_2018"] = seller_base["seller_id"].map(gmv_2018).fillna(0)
seller_base["gmv_trend_pct"] = pd.to_numeric(
    (seller_base["monthly_gmv_2018"] - seller_base["monthly_gmv_2017"])
    / seller_base["monthly_gmv_2017"].replace(0, float("nan")),
    errors="coerce"
)

# Composite health score (0-100): 45% smoothed late rate + 40% smoothed review + 15% cancel rate
late_score = (1 - seller_base["smoothed_late_rate"].clip(0, 0.5) / 0.5) * 100
review_score_norm = ((seller_base["smoothed_review"].clip(1, 5) - 1) / 4.0) * 100
cancel_score = (1 - seller_base["cancel_rate"].clip(0, 0.2) / 0.2) * 100
seller_base["health_score"] = (0.45 * late_score + 0.40 * review_score_norm + 0.15 * cancel_score).round(1)

# Seller tiers including "At-Risk High GMV"
gmv_75 = seller_base["total_gmv"].quantile(0.75)

def assign_tier(row):
    if row["delivered_orders"] < 10:
        return "Low Volume (<10 orders)"
    if row["total_gmv"] >= gmv_75 and (row["health_score"] < 70 or (pd.notna(row["gmv_trend_pct"]) and row["gmv_trend_pct"] < -0.2)):
        return "At-Risk High GMV"
    if row["health_score"] >= 80:
        return "Healthy"
    elif row["health_score"] >= 65:
        return "Watchlist"
    else:
        return "Critical"

seller_base["health_tier"] = seller_base.apply(assign_tier, axis=1)

# Save output
seller_export = seller_base.round(4)
seller_export.to_csv("data/bi_exports/bi_seller_health.csv", index=False)
print(f"\n[3/3] Exported: bi_seller_health.csv ({len(seller_export):,} sellers)")
print("\n=== Seller Health Tier Distribution ===")
print(seller_export["health_tier"].value_counts().to_string())

con.close()