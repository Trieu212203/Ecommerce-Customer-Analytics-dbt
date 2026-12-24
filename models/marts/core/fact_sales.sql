-- fact_sales: Transaction-level fact table for sales
-- Grain: one row per distinct invoice line. The source has no line number and
-- (invoice_no, stock_code) repeats, so sales_key hashes the whole line.
with sales as (
    select *
    from {{ ref('stg_online_retail__orders') }}
)

select
    {{ surrogate_key([
        'invoice_no', 'stock_code', 'description', 'quantity',
        'invoice_date', 'unit_price', 'customer_id', 'country'
    ]) }} as sales_key,
    invoice_no,
    invoice_date::date as date_key,
    customer_id,
    stock_code,
    description,
    quantity,
    unit_price,
    revenue,
    country
from sales
