-- base_online_retail__transactions: Typed, deduplicated rows labelled with why
-- they are excluded from sales (reject_reason is null for valid sales)

-- Stored as a table because every downstream model would otherwise repeat the dedupe
{{ config(materialized='table') }}

with source as (
    select distinct
        invoice_no,
        stock_code,
        description,
        quantity,
        invoice_date,
        unit_price,
        customer_id,
        country
    from {{ source('online_retail', 'online_retail_data') }}
),

typed as (
    select
        invoice_no,
        stock_code,
        description,
        cast(nullif(quantity, '') as integer)   as quantity,
        cast(invoice_date as timestamp)                 as invoice_date,
        cast(nullif(unit_price, '') as numeric) as unit_price,
        nullif(customer_id, '')                 as customer_id,
        country                                 as source_country
    from source
)

select
    typed.invoice_no,
    typed.stock_code,
    typed.description,
    typed.quantity,
    typed.invoice_date,
    typed.unit_price,
    typed.customer_id,
    coalesce(country_names.country, typed.source_country) as country,
    typed.quantity * typed.unit_price                     as revenue,
    typed.stock_code !~ '^[A-Za-z]+$'                     as is_product,
    case
        when typed.quantity <= 0 and typed.invoice_no like 'C%' then 'cancellation'
        when typed.quantity is null or typed.quantity <= 0 then 'invalid_quantity'
        when typed.unit_price is null or typed.unit_price < 0 then 'invalid_price'
        when typed.stock_code is null or typed.stock_code ~ '^[A-Za-z]+$' then 'non_product_code'
        when typed.customer_id is null then 'missing_customer'
    end as reject_reason
from typed
left join {{ ref('country_names') }} as country_names
    on typed.source_country = country_names.source_country
