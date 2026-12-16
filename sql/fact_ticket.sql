
-- fact_ticket: one row per validated ticket, including category, resolution time and SLA result.

CREATE OR REPLACE TABLE fact_ticket AS

WITH targeted AS (
    SELECT
        t.ticket_id,
        t.customer_id,
        t.created_at,
        t.closed_at,
        t.category_id,
        d.category_key,
        d.category_name,
        t.area_id,
        t.state,
        t.channel,
        t.plan,

        CASE
            WHEN t.closed_at IS NOT NULL
            THEN DATE_DIFF(
                'second',
                t.created_at,
                t.closed_at
            ) / 3600.0
        END AS resolution_hrs,

        CASE
            WHEN UPPER(TRIM(t.plan)) = 'HOME'
                THEN d.home_target_hrs
            WHEN UPPER(TRIM(t.plan)) = 'BUSINESS'
                THEN d.business_target_hrs
        END AS sla_target_hrs,

        (t.closed_at IS NOT NULL) AS is_closed

    FROM tickets t

    LEFT JOIN dim_category d
        ON UPPER(TRIM(t.category_id)) = d.category_name
)

SELECT
    ticket_id,
    customer_id,
    created_at,
    closed_at,
    category_id,
    category_key,
    category_name,
    area_id,
    state,
    channel,
    plan,
    resolution_hrs,
    sla_target_hrs,
    is_closed,

    CASE
        WHEN is_closed
             AND sla_target_hrs IS NOT NULL
        THEN resolution_hrs <= sla_target_hrs
    END AS sla_met

FROM targeted;
