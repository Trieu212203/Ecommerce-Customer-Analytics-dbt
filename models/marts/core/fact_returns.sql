-- fact_returns: Cancelled product lines, with quantity and value as positive numbers
-- Grain: one row per distinct cancelled invoice line
-- The source does not say which sale a cancellation belongs to

with cancellations as (
    select *
    from {{ ref('stg_online_retail__rejected') }}
    where
        reject_reason = 'cancellation'
        and is_product
        and customer_id is not null
)

select
    {{ surrogate_key([
        'invoice_no', 'stock_code', 'description', 'quantity',
        'invoice_date', 'unit_price', 'customer_id', 'country'
    ]) }} as return_key,
    invoice_no,
    invoice_date::date as date_key,
    customer_id,
    stock_code,
    -quantity as quantity,
    unit_price,
    -revenue as returned_revenue,
    country
from cancellations
