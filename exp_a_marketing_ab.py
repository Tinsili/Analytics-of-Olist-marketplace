import duckdb
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.multitest import multipletests

con = duckdb.connect("data/olist_analytics.duckdb")
df = con.execute("SELECT * FROM raw.marketing_AB").df()
con.close()

# 清理列名空格，统一为 lowercase + underscore
df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
df["converted"] = df["converted"].astype(int)

ad = df[df["test_group"] == "ad"]
psa = df[df["test_group"] == "psa"]

print("=== 1. 基础转化率概览 ===")
summary = df.groupby("test_group")["converted"].agg(["count", "sum", "mean"])
summary["conversion_rate_pct"] = (summary["mean"] * 100).round(3)
print(summary[["count", "sum", "conversion_rate_pct"]])

print("\n=== 2. SRM 检验（检查分流比例是否为 96:4） ===")
n_ad, n_psa = len(ad), len(psa)
n_total = n_ad + n_psa
chi2, p_srm = stats.chisquare(f_obs=[n_ad, n_psa], f_exp=[n_total * 0.96, n_total * 0.04])
print(f"ad: {n_ad:,} ({n_ad/n_total*100:.2f}%), psa: {n_psa:,} ({n_psa/n_total*100:.2f}%)")
print(f"Chi2 = {chi2:.4f}, p-value = {p_srm:.4e}")

print("\n=== 3. 双样本 Z 检验（ad vs psa 转化率） ===")
count = np.array([ad["converted"].sum(), psa["converted"].sum()])
nobs = np.array([n_ad, n_psa])
z_stat, p_val = proportions_ztest(count, nobs, alternative="two-sided")
diff = ad["converted"].mean() - psa["converted"].mean()
rel_lift = diff / psa["converted"].mean() * 100
print(f"绝对提升 (Absolute Lift): {diff*100:.3f} pp")
print(f"相对提升 (Relative Lift): {rel_lift:.2f}%")
print(f"Z-stat = {z_stat:.4f}, p-value = {p_val:.4e}")

print("\n=== 4. Bootstrap 95% 置信区间（1000 次重采样） ===")
rng = np.random.default_rng(42)
ad_vals = ad["converted"].to_numpy()
psa_vals = psa["converted"].to_numpy()
boot_diffs = np.empty(1000)
for i in range(1000):
    b_ad = rng.choice(ad_vals, size=len(ad_vals), replace=True).mean()
    b_psa = rng.choice(psa_vals, size=len(psa_vals), replace=True).mean()
    boot_diffs[i] = b_ad - b_psa
ci_low, ci_high = np.percentile(boot_diffs, [2.5, 97.5])
print(f"Bootstrap 95% CI: [{ci_low*100:.3f} pp, {ci_high*100:.3f} pp]")

print("\n=== 5. 按星期几分层的子群检验 + Holm 多重比较校正 ===")
days = sorted(df["most_ads_day"].dropna().unique())
rows = []
for d in days:
    sub = df[df["most_ads_day"] == d]
    s_ad = sub[sub["test_group"] == "ad"]["converted"]
    s_psa = sub[sub["test_group"] == "psa"]["converted"]
    if len(s_ad) > 0 and len(s_psa) > 0:
        _, pv = proportions_ztest([s_ad.sum(), s_psa.sum()], [len(s_ad), len(s_psa)])
        rows.append({"day": d, "lift_pp": round((s_ad.mean() - s_psa.mean()) * 100, 3), "p_raw": pv})

day_df = pd.DataFrame(rows)
day_df["p_holm"] = multipletests(day_df["p_raw"], method="holm")[1]
day_df["sig_after_holm"] = day_df["p_holm"] < 0.05
print(day_df.to_string(index=False))
