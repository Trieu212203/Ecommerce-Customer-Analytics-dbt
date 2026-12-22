-- stg_online_retail__rejected: Lines excluded from sales, with the reason
-- Grain: one row per distinct invoice line

select *
from {{ ref('base_online_retail__transactions') }}
where reject_reason is not null
