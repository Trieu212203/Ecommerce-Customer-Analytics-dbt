-- monthly_sales_performance: Monthly sales trends
-- Grain: one row per calendar month
-- Returns count in the month they were cancelled, not the month of the sale

with sales as (
    select
        date_trunc('month', date_key)::date as month_key,
        count(distinct invoice_no)          as order_count,
        count(distinct customer_id)         as customer_count,
        sum(revenue)                        as monthly_revenue,
        sum(quantity)                       as total_quantity
    from {{ ref('fact_sales') }}
    group by 1
),

returns as (
    select
        date_trunc('month', date_key)::date as month_key,
        sum(returned_revenue)               as returned_revenue
    from {{ ref('fact_returns') }}
    group by 1
),

last_day as (
    select max(date_key) as last_date
    from {{ ref('fact_sales') }}
)

select
    sales.month_key,
    extract(year from sales.month_key)::int           as year,
    extract(month from sales.month_key)::int          as month,
    to_char(sales.month_key, 'Mon YYYY')              as month_label,
    sales.order_count,
    sales.customer_count,
    sales.monthly_revenue,
    sales.total_quantity,
    round(sales.monthly_revenue / sales.order_count, 2) as avg_order_value,
    coalesce(returns.returned_revenue, 0)             as returned_revenue,
    sales.monthly_revenue - coalesce(returns.returned_revenue, 0) as net_revenue,
    last_day.last_date < (sales.month_key + interval '1 month - 1 day')::date as is_partial_month
from sales
left join returns on sales.month_key = returns.month_key
cross join last_day
