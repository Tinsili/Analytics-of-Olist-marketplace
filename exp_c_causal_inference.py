import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

con = duckdb.connect("data/olist_analytics.duckdb")
query = """
select
    o.order_id,
    o.customer_unique_id,
    o.customer_state,
    o.is_late_delivery,
    o.item_count,
    o.gmv,
    o.total_freight,
    o.avg_review_score,
    case when c.total_orders >= 2 then 1 else 0 end as is_repeat_customer
from analytics.fct_orders o
left join analytics.dim_customers c
    on o.customer_unique_id = c.customer_unique_id
where o.order_status = 'delivered'
  and o.avg_review_score is not null
  and o.gmv > 0
"""
df = con.execute(query).df()
con.close()

print(f"Loaded {len(df):,} delivered orders with review scores.")

print("\n=== 1. Naive Comparison (Late vs On-time) ===")
naive = df.groupby("is_late_delivery").agg(
    orders=("order_id", "count"),
    avg_review=("avg_review_score", "mean"),
    repeat_rate_pct=("is_repeat_customer", lambda x: x.mean() * 100)
).round(4)
print(naive)

print("\n=== 2. OLS Regression (Controlling for Confounders) ===")
ols_model = smf.ols(
    "avg_review_score ~ is_late_delivery + item_count + gmv + total_freight + C(customer_state)",
    data=df
).fit(cov_type="HC3")
print(f"OLS Coefficient (is_late_delivery): {ols_model.params['is_late_delivery']:.4f}")
print(f"Robust SE:                          {ols_model.bse['is_late_delivery']:.4f}")
print(f"p-value:                            {ols_model.pvalues['is_late_delivery']:.4e}")
print(f"R-squared:                          {ols_model.rsquared:.4f}")

print("\n=== 3. Propensity Score Matching (PSM, 1:1 Nearest Neighbor) ===")
covariates = ["item_count", "gmv", "total_freight"]
X = StandardScaler().fit_transform(df[covariates])
y = df["is_late_delivery"].to_numpy()

logit = LogisticRegression(max_iter=500)
logit.fit(X, y)
df["pscore"] = logit.predict_proba(X)[:, 1]

treated = df[df["is_late_delivery"] == 1].reset_index(drop=True)
control = df[df["is_late_delivery"] == 0].reset_index(drop=True)

nn = NearestNeighbors(n_neighbors=1)
nn.fit(control[["pscore"]])
distances, indices = nn.kneighbors(treated[["pscore"]])

matched_control = control.iloc[indices.flatten()].reset_index(drop=True)

att_review = (treated["avg_review_score"] - matched_control["avg_review_score"]).mean()
att_repeat = (treated["is_repeat_customer"] - matched_control["is_repeat_customer"]).mean() * 100

print(f"Matched pairs (Treated = Late):     {len(treated):,}")
print(f"Treated avg review score:           {treated['avg_review_score'].mean():.4f}")
print(f"Matched Control avg review score:   {matched_control['avg_review_score'].mean():.4f}")
print(f"ATT on Review Score:                {att_review:.4f} stars")
print(f"ATT on Repeat Rate:                 {att_repeat:.3f} pp")
