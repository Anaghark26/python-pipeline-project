-- daily_tickets: one row per calendar date and issue category, with counts of tickets created and closed that day and SLA outcomes for tickets closed that day.
CREATE OR REPLACE TABLE daily_tickets AS
WITH bounds AS (
    SELECT
        min(created_date) AS first_date,
        greatest(max(created_date), max(CAST(closed_at AS DATE))) AS last_date
    FROM fact_ticket
),
spine AS (
    SELECT CAST(d AS DATE) AS date
    FROM bounds, generate_series(first_date, last_date, INTERVAL 1 DAY) AS t(d)
),
created AS (
    SELECT created_date AS date, category_key, count(*) AS tickets_created
    FROM fact_ticket
    GROUP BY ALL
),
closed AS (
    SELECT
        CAST(closed_at AS DATE) AS date,
        category_key,
        count(*) AS tickets_closed,
        count(*) FILTER (WHERE sla_met)     AS sla_met_count,
        count(*) FILTER (WHERE NOT sla_met) AS sla_breached_count
    FROM fact_ticket
    WHERE is_closed AND closed_at IS NOT NULL
    GROUP BY ALL
)
SELECT
    s.date,
    k.category_key,
    COALESCE(c.tickets_created, 0)    AS tickets_created,
    COALESCE(x.tickets_closed, 0)     AS tickets_closed,
    COALESCE(x.sla_met_count, 0)      AS sla_met_count,
    COALESCE(x.sla_breached_count, 0) AS sla_breached_count
FROM spine s
CROSS JOIN dim_category k
LEFT JOIN created c ON c.date = s.date AND c.category_key = k.category_key
LEFT JOIN closed  x ON x.date = s.date AND x.category_key = k.category_key
ORDER BY s.date, k.category_key;
