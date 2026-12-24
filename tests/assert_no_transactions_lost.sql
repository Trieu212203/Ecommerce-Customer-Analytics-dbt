-- Every distinct raw row must end up either accepted or rejected, never dropped.
with raw_rows as (
    select count(*) as n
    from (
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
    ) as deduplicated
),

staged_rows as (
    select
        (select count(*) from {{ ref('stg_online_retail__orders') }})
        + (select count(*) from {{ ref('stg_online_retail__rejected') }}) as n
)

select
    raw_rows.n as raw_rows,
    staged_rows.n as staged_rows
from raw_rows
cross join staged_rows
where raw_rows.n != staged_rows.n
