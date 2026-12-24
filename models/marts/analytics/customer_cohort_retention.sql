-- customer_cohort_retention: Share of each cohort that orders again N months later
-- Grain: one row per first-order month and months since it, including months with no orders
-- The first cohort also holds customers who first ordered before the data starts

with customer_months as (
    select distinct
        sales.customer_id,
        date_trunc('month', customers.first_order_date)::date as cohort_month,
        date_trunc('month', sales.date_key)::date             as order_month
    from {{ ref('fact_sales') }} as sales
    inner join {{ ref('dim_customer') }} as customers
        on sales.customer_id = customers.customer_id
),

cohorts as (
    select
        cohort_month,
        count(distinct customer_id) as cohort_size
    from customer_months
    group by 1
),

months as (
    select distinct date_trunc('month', date_key)::date as order_month
    from {{ ref('dim_date') }}
),

activity as (
    select
        cohort_month,
        order_month,
        count(*) as active_customers
    from customer_months
    group by 1, 2
)

select
    cohorts.cohort_month,
    (
        extract(year from age(months.order_month, cohorts.cohort_month)) * 12
        + extract(month from age(months.order_month, cohorts.cohort_month))
    )::int                                                                    as months_since_first_order,
    cohorts.cohort_size,
    coalesce(activity.active_customers, 0)                                    as active_customers,
    round(coalesce(activity.active_customers, 0) * 100.0 / cohorts.cohort_size, 2) as retention_pct
from cohorts
inner join months on cohorts.cohort_month <= months.order_month
left join activity
    on
        cohorts.cohort_month = activity.cohort_month
        and months.order_month = activity.order_month
