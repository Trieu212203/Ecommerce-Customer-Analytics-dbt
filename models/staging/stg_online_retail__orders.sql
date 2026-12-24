-- stg_online_retail__orders: Valid sales lines
-- Grain: one row per distinct invoice line

select
    invoice_no,
    stock_code,
    description,
    quantity,
    invoice_date,
    unit_price,
    customer_id,
    country,
    revenue
from {{ ref('base_online_retail__transactions') }}
where reject_reason is null
