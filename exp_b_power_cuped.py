import duckdb
import numpy as np
import pandas as pd
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

print("=== 1. Power Analysis (Sample Size Estimation) ===")
# Based on Olist baseline repeat purchase rate ~ 3.12% from sql_analysis.py
p_base = 0.0312
analysis = NormalIndPower()
rows = []
for rel_mde in [0.10, 0.15, 0.20, 0.30]:
    p_treat = p_base * (1 + rel_mde)
    eff_size = proportion_effectsize(p_base, p_treat)
    n_per_group = analysis.solve_power(effect_size=eff_size, power=0.80, alpha=0.05, ratio=1.0, alternative="two-sided")
    rows.append({
        "relative_mde": f"+{int(rel_mde*100)}%",
        "target_rate_pct": round(p_treat * 100, 2),
        "n_per_group": int(np.ceil(n_per_group)),
        "total_n_needed": int(np.ceil(n_per_group) * 2)
    })
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== 2. CUPED Variance Reduction Simulation (Marketing A/B Data) ===")
con = duckdb.connect("data/olist_analytics.duckdb")
df = con.execute("SELECT * FROM raw.marketing_AB").df()
con.close()

df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
y = df["converted"].astype(float)
x = df["total_ads"].astype(float)

# Calculate theta = Cov(Y, X) / Var(X)
theta = np.cov(y, x)[0, 1] / np.var(x, ddof=1)
y_cuped = y - theta * (x - x.mean())

var_raw = np.var(y, ddof=1)
var_cuped = np.var(y_cuped, ddof=1)
var_reduction_pct = (1 - var_cuped / var_raw) * 100
corr = np.corrcoef(y, x)[0, 1]

print(f"Correlation r (total_ads vs converted) = {corr:.4f}")
print(f"Theoretical variance reduction (r^2)   = {corr**2 * 100:.2f}%")
print(f"Raw variance Var(Y)                    = {var_raw:.6f}")
print(f"CUPED variance Var(Y_adj)              = {var_cuped:.6f}")
print(f"Actual variance reduction              = {var_reduction_pct:.2f}%")
print(f"Estimated theta                        = {theta:.6f}")
