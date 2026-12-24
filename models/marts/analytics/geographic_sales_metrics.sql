-- geographic_sales_metrics: Sales by country
-- Grain: one row per country

with country_metrics as (
    select
        country,
        count(distinct invoice_no)  as total_orders,
        count(distinct customer_id) as total_customers,
        sum(quantity)               as total_quantity,
        sum(revenue)                as total_revenue
    from {{ ref('fact_sales') }}
    group by 1
)

select
    *,
    round(total_revenue / total_orders, 2)                                  as avg_order_value,
    round(total_revenue / nullif(sum(total_revenue) over (), 0) * 100, 2)   as revenue_pct
from country_metrics
