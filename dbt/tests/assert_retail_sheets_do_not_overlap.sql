-- After staging, no line may appear more often than in the workbook sheet it was taken from.
with staged as (
    select invoice, count(*) as lines from {{ ref('stg_retail_lines') }} group by invoice
),
per_sheet as (
    select invoice, source_sheet, count(*) as lines
    from {{ source('raw', 'online_retail') }}
    group by invoice, source_sheet
),
largest as (select invoice, max(lines) as lines from per_sheet group by invoice)
select staged.invoice, staged.lines, largest.lines as expected
from staged inner join largest using (invoice)
where staged.lines > largest.lines
