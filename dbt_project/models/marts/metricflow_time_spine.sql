{{ config(materialized='table') }}

with days as (
    select
        cast(d as date) as date_day
    from range(date '2016-01-01', date '2020-01-01', interval 1 day) t(d)
)

select date_day from days
