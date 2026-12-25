-- customer_segment_metrics: Customers and sales by RFM segment
-- Grain: one row per segment

select
    rfm_segment,
    count(customer_id)             as total_customers,
    sum(monetary)                  as total_revenue,
    sum(frequency)                 as total_orders,
    sum(monetary) / sum(frequency) as aov,
    sum(net_monetary)              as net_revenue,
    round(avg(net_monetary), 2)    as net_revenue_per_customer
from {{ ref('dim_customer') }}
group by 1
