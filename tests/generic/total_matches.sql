{% test total_matches(model, column_name, compare_to, compare_column) %}

with actual as (
    select sum({{ column_name }}) as total from {{ model }}
),

expected as (
    select sum({{ compare_column }}) as total from {{ compare_to }}
)

select
    actual.total   as actual_total,
    expected.total as expected_total
from actual
cross join expected
where actual.total is distinct from expected.total

{% endtest %}
