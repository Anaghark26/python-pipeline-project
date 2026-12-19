-- fact_tickets: One row represents one validated customer support ticket.

CREATE OR REPLACE TABLE fact_tickets AS
SELECT *
FROM tickets;
