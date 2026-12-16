-- daily_tickets: one row per calendar date and issue category, with counts of tickets created and closed that day and SLA outcomes for tickets closed that day.

-- daily_tickets: one row per calendar date and category, with created, closed and SLA counts.

CREATE OR REPLACE TABLE daily_tickets AS
WITH date_bounds AS (
    SELECT
        MIN(CAST(created_at AS DATE)) AS min_date,
        MAX(CAST(COALESCE(closed_at, created_at) AS DATE)) AS max_date
    FROM fact_ticket
),

spine AS (
    SELECT CAST(date_value AS DATE) AS date
    FROM date_bounds,
    LATERAL generate_series(min_date, max_date, INTERVAL '1 day')
        AS dates(date_value)
),

created AS (
    SELECT
        CAST(created_at AS DATE) AS date,
        category_key,
        COUNT(*) AS tickets_created
    FROM fact_ticket
    GROUP BY 1, 2
),

closed AS (
    SELECT
        CAST(closed_at AS DATE) AS date,
        category_key,
        COUNT(*) AS tickets_closed,
        SUM(CASE WHEN sla_met IS TRUE THEN 1 ELSE 0 END)
            AS sla_met_count,
        SUM(CASE WHEN sla_met IS FALSE THEN 1 ELSE 0 END)
            AS sla_breached_count
    FROM fact_ticket
    WHERE is_closed
    GROUP BY 1, 2
)

SELECT
    s.date,
    k.category_key,
    k.category_name,
    COALESCE(c.tickets_created, 0) AS tickets_created,
    COALESCE(x.tickets_closed, 0) AS tickets_closed,
    COALESCE(x.sla_met_count, 0) AS sla_met_count,
    COALESCE(x.sla_breached_count, 0) AS sla_breached_count

FROM spine s
CROSS JOIN dim_category k
LEFT JOIN created c
    ON c.date = s.date
    AND c.category_key = k.category_key
LEFT JOIN closed x
    ON x.date = s.date
    AND x.category_key = k.category_key

ORDER BY s.date, k.category_key;
