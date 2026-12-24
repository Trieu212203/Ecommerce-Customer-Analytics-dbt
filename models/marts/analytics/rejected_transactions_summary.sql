-- rejected_transactions_summary: What the sales figures leave out, and why
-- Grain: one row per reject_reason

select
    reject_reason,
    count(*)     as line_count,
    sum(revenue) as line_value
from {{ ref('stg_online_retail__rejected') }}
group by 1
