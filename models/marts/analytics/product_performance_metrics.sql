-- product_performance_metrics: Sales by product
-- Grain: one row per stock code

with product_metrics as (
    select
        stock_code,
        count(distinct invoice_no)  as order_count,
        count(distinct customer_id) as customer_count,
        sum(quantity)               as total_quantity,
        sum(revenue)                as total_revenue,
        round(avg(unit_price), 2)   as avg_unit_price
    from {{ ref('fact_sales') }}
    group by 1
),

product_returns as (
    select
        stock_code,
        sum(returned_revenue) as returned_revenue
    from {{ ref('fact_returns') }}
    group by 1
)

select
    product_metrics.stock_code,
    products.description,
    product_metrics.order_count,
    product_metrics.customer_count,
    product_metrics.total_quantity,
    product_metrics.total_revenue,
    product_metrics.avg_unit_price,
    coalesce(product_returns.returned_revenue, 0) as returned_revenue,
    product_metrics.total_revenue - coalesce(product_returns.returned_revenue, 0) as net_revenue
from product_metrics
left join {{ ref('dim_product') }} as products
    on product_metrics.stock_code = products.stock_code
left join product_returns
    on product_metrics.stock_code = product_returns.stock_code
