-- dim_customer: RFM Analysis and Segmentation
-- Grain: one row per customer
-- customer_id breaks ntile ties so segments do not change between runs
with orders as (
    select * from {{ ref('stg_online_retail__orders') }}
),

today_logic as (
    select max(invoice_date) + interval '1 day' as today_date
    from orders
),

customer_metrics as (
    select
        customer_id,
        extract(day from (
            (select today_date from today_logic) - max(invoice_date)
        ))::int                              as recency,
        count(distinct invoice_no)           as frequency,
        sum(revenue)                         as monetary,
        min(invoice_date)::date              as first_order_date,
        max(invoice_date)::date              as last_order_date
    from orders
    group by 1
),

customer_returns as (
    select
        customer_id,
        sum(returned_revenue) as returned_revenue
    from {{ ref('fact_returns') }}
    group by 1
),

rfm_scores as (
    select
        *,
        ntile(5) over (order by recency desc, customer_id asc)  as r_score,
        ntile(5) over (order by frequency asc, customer_id asc) as f_score,
        ntile(5) over (order by monetary asc, customer_id asc)  as m_score
    from customer_metrics
)

select
    rfm_scores.*,
    segments.rfm_segment,
    coalesce(customer_returns.returned_revenue, 0) as returned_revenue,
    rfm_scores.monetary - coalesce(customer_returns.returned_revenue, 0) as net_monetary
from rfm_scores
left join {{ ref('rfm_segments') }} as segments
    on
        rfm_scores.r_score = segments.r_score
        and rfm_scores.f_score = segments.f_score
left join customer_returns
    on rfm_scores.customer_id = customer_returns.customer_id
