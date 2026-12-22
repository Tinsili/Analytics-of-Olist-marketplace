# Executive Memo: Marketplace Delivery, Retention & Experimentation

**Project:** Olist Marketplace Seller & Payment Health Analytics  
**Date:** December 2026  

## Executive Summary
Using a DuckDB + dbt analytical warehouse built on Olist e-commerce records and a complementary Marketing A/B dataset, this analysis evaluates platform retention, ad-campaign effectiveness, and the causal cost of late deliveries. Overall repeat purchasing is **3.12% (2,997 of 96,096 customers)**, and late deliveries carry a severe penalty of **-1.73 review stars** and **-0.74 pp in repeat rate** after propensity score matching.

## Key Insights

### 1. Logistics Reliability Directly Drives Customer Satisfaction & Retention
Using 1:1 nearest-neighbor **Propensity Score Matching (PSM)** controlling for order item count, GMV, and freight value (`exp_c_causal_inference.py`):
- **Late orders (Treated):** 2.5665 average review score
- **Matched on-time orders (Control):** 4.2940 average review score
- **Estimated ATT (Review Score):** **-1.7275 stars**
- **Estimated ATT (Repeat Rate):** **-0.744 pp** (substantial relative to the 3.12% platform baseline)

### 2. Targeted Marketing Shows Day-of-Week Heterogeneity
In `exp_a_marketing_ab.py`, stratifying conversion lift by `most_ads_day` and applying **Holm multiple-comparison correction** reveals that ad exposure is not uniformly effective:
- **Significant positive lift:** Tuesday (`+1.599 pp`, `p_holm = 0.000005`), Wednesday (`+0.960 pp`, `p_holm = 0.002258`)
- **Non-significant:** Thursday (`+0.141 pp`, `p_holm = 0.554751`), Sunday (`+0.402 pp`, `p_holm = 0.314372`)

### 3. Experimentation Readiness & Variance Reduction
Power analysis (`exp_b_power_cuped.py`) establishes sample-size requirements around the 3.12% baseline conversion rate for future retention tests. A **CUPED** simulation using `total_ads` as a covariate achieved a **4.73% variance reduction** (`0.024602` → `0.023439`, `theta = 0.000780`).

## Recommendations
1. **Prioritize Late-Delivery Mitigation:** Set SLA alerts for high-risk sellers in `dim_sellers` and proactively issue shipping updates or small apology credits before the estimated delivery date passes.
2. **Reallocate Ad Spend by Day of Week:** Shift marginal ad budget toward high-response days (Tuesday/Wednesday) and re-evaluate creative or bidding strategy for lower-lift days (Thursday/Sunday).
3. **Standardize Experiment Design:** Require pre-registered sample sizes (power = 0.80, alpha = 0.05) and apply true pre-experiment covariates for CUPED in future retention experiments.