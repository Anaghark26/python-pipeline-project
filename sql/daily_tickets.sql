
-- daily_tickets: One row represents one date and its ticket-level summary.

CREATE OR REPLACE TABLE daily_tickets AS
SELECT
    CAST(created_at AS DATE) AS ticket_date,
    COUNT(*) AS total_tickets
FROM fact_ticket
GROUP BY CAST(created_at AS DATE)
ORDER BY ticket_date;
