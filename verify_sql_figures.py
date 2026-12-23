
import duckdb

con = duckdb.connect("civicpulse_validated_backup.duckdb", read_only=True)

query = """
WITH ticket_data AS (
    SELECT *,
        CASE
            WHEN UPPER(TRIM(category_id)) IN
                ('NO CONNECTIVITY', 'NO INTERNET', 'INTERNET DOWN')
                THEN 'NO INTERNET'
            WHEN UPPER(TRIM(category_id)) IN
                ('LOW SPEED', 'SLOW SPEED', 'SPEED ISSUE')
                THEN 'SLOW SPEED'
            WHEN UPPER(TRIM(category_id)) IN
                ('LOS / LINK DOWN', 'LINK DOWN')
                THEN 'LINK DOWN'
            ELSE UPPER(TRIM(category_id))
        END AS normalized_issue,
        CASE
            WHEN UPPER(TRIM(plan)) IN ('HOME', 'HOME 100', 'HOME 300')
                THEN 'HOME'
            WHEN UPPER(TRIM(plan)) IN ('BIZ', 'BUSINESS')
                THEN 'BUSINESS'
            ELSE NULL
        END AS normalized_plan
    FROM fact_tickets
),
sla_data AS (
    SELECT
        t.created_at,
        t.closed_at,
        CASE
            WHEN t.normalized_plan = 'HOME' THEN s.HOME_HRS
            WHEN t.normalized_plan = 'BUSINESS' THEN s.BUSINESS_HRS
        END AS allowed_hours,
        DATE_DIFF('microsecond', t.created_at, t.closed_at)
            / 3600000000.0 AS resolution_hours
    FROM ticket_data t
    LEFT JOIN read_csv_auto(
        'TB_tickets_Nov25_Oct26/TB_tickets_targets.csv'
    ) s
    ON t.normalized_issue = UPPER(TRIM(s.ISSUE))
)
SELECT 'Total Ticket Volume' AS KPI,
       COUNT(*)::DOUBLE AS result
FROM fact_tickets

UNION ALL

SELECT 'Median Time to Close',
       MEDIAN(DATE_DIFF('microsecond', created_at, closed_at)
              / 86400000000.0)
FROM fact_tickets
WHERE created_at IS NOT NULL AND closed_at IS NOT NULL

UNION ALL

SELECT '90th Percentile Closure Time',
       QUANTILE_CONT(
           DATE_DIFF('microsecond', created_at, closed_at)
           / 86400000000.0, 0.90
       )
FROM fact_tickets
WHERE created_at IS NOT NULL AND closed_at IS NOT NULL

UNION ALL

SELECT 'Open Backlog',
       COUNT(*)::DOUBLE
FROM fact_tickets
WHERE UPPER(TRIM(state)) = 'OPEN'

UNION ALL

SELECT 'SLA Achievement',
       100.0 * AVG(
           CASE WHEN resolution_hours <= allowed_hours
                THEN 1.0 ELSE 0.0 END
       )
FROM sla_data
WHERE allowed_hours IS NOT NULL
  AND resolution_hours >= 0
"""

try:
    print(con.execute(query).fetchdf().to_string(index=False))
finally:
    con.close()
