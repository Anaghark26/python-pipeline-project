
-- daily_ticket: One row represents one date and its ticket-level summary.

CREATE OR REPLACE TABLE daily_ticket AS
SELECT
    CAST(created_at AS DATE) AS ticket_date,
    COUNT(*) AS total_tickets
FROM fact_tickets
GROUP BY CAST(created_at AS DATE)
ORDER BY ticket_date;
