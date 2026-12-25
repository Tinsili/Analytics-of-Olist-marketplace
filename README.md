# Marketplace Seller & Payment Health Analytics

End-to-end data analytics and experimentation portfolio project built on the **Olist Brazilian E-Commerce** dataset (9 raw tables) and the **Marketing A/B Testing** dataset.

## Tech Stack
- **Data Warehouse & Storage:** DuckDB (`data/olist_analytics.duckdb`)
- **Transformation & Semantic Layer:** dbt-core + dbt-duckdb (`dbt_project/`), MetricFlow (`semantic_models.yml`, `metricflow_time_spine`)
- **Data Quality:** dbt tests (`unique`, `not_null`, `accepted_values`)
- **Analysis & Experimentation:** Python 3.12 (`pandas`, `numpy`, `scipy`, `statsmodels`, `scikit-learn`)

## Project Structure
```text
Project/
├── data/                        # Raw CSVs & olist_analytics.duckdb
├── dbt_project/                 # dbt staging & marts SQL models, tests, semantic layer
│   └── models/
│       ├── staging/             # 7 staging views + sources.yml
│       └── marts/               # fct_orders, fct_payments, dim_sellers, dim_customers, metricflow_time_spine
├── load_raw_to_duckdb.py        # Raw CSV ingestion into DuckDB raw schema
├── sql_analysis.py              # Payment comparison, seller GMV tiering, repeat rate
├── exp_a_marketing_ab.py        # SRM check, two-proportion Z-test, Bootstrap CI, Holm correction
├── exp_b_power_cuped.py         # Power analysis & CUPED variance reduction simulation
├── exp_c_causal_inference.py    # OLS & 1:1 Propensity Score Matching (late delivery impact)
├── Executive_Memo.md            # One-page business summary & recommendations
└── README.md
```

## 📊 Interactive BI Dashboard (Tableau Public)

🔗 **[Explore the Live Interactive Dashboard on Tableau Public](https://public.tableau.com/shared/7FB99X6GR?:display_count=n&:origin=viz_share_link)**

This 3-page dashboard tracks marketplace KPIs, identifies at-risk high-GMV sellers, and breaks down delivery delay stages driving review score drops.

### 1. Executive Overview
Top-level KPIs (99,092 orders, 13.54M GMV, 8.1% late rate, 4.089 avg review score), monthly trends, and state-level late rate heatmap across Brazil.
[![Executive Overview](docs/images/tableau_executive_overview.png)](https://public.tableau.com/views/OlistMarketplaceAnalysis_17981480780140/Dashboard1?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link)

### 2. Seller Health
Seller tier distribution, GMV vs. smoothed late rate risk matrix, and a filtered watchlist of 201 `At-Risk High GMV` sellers.
[![Seller Health](docs/images/tableau_seller_health.png)](https://public.tableau.com/views/OlistMarketplaceAnalysis_17981480780140/Dashboard2?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link)

### 3. Delivery Delay Breakdown
Stage-by-stage duration comparison (`On-Time` vs. `Late` orders across approval, seller handling, and carrier transit) alongside the impact on average review scores (4.300 vs. 2.570).
[![Delivery Delay Breakdown](docs/images/tableau_delivery_delay.png)](https://public.tableau.com/views/OlistMarketplaceAnalysis_17981480780140/DeliveryDelay?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link)
