-- fact_ticket: One row represents one validated customer support ticket.

CREATE OR REPLACE TABLE fact_ticket AS
SELECT *
FROM tickets;
