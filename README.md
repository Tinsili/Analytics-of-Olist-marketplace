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