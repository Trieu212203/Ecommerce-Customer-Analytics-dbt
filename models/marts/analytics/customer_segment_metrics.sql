-- customer_segment_metrics: Customers and sales by RFM segment
-- Grain: one row per segment

select
    rfm_segment,
    count(customer_id)             as total_customers,
    sum(monetary)                  as total_revenue,
    sum(frequency)                 as total_orders,
    sum(monetary) / sum(frequency) as aov
from {{ ref('dim_customer') }}
group by 1
