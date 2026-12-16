-- fact_ticket: one row per validated support ticket (TEST tickets excluded), with cleaned category, area, plan and SLA outcome.
CREATE OR REPLACE TABLE fact_ticket AS
WITH cleaned AS (
    SELECT
        ticket_id,
        customer_id,
        created_at,
        closed_at,
        CASE upper(trim(category_id))
            WHEN 'NO INTERNET'     THEN 'NO INTERNET'
            WHEN 'INTERNET DOWN'   THEN 'NO INTERNET'
            WHEN 'NO CONNECTIVITY' THEN 'NO INTERNET'
            WHEN 'LINK DOWN'       THEN 'LINK DOWN'
            WHEN 'LOS / LINK DOWN' THEN 'LINK DOWN'
            WHEN 'SLOW SPEED'      THEN 'SLOW SPEED'
            WHEN 'LOW SPEED'       THEN 'SLOW SPEED'
            WHEN 'SPEED ISSUE'     THEN 'SLOW SPEED'
            ELSE upper(trim(category_id))
        END AS category_name,
        CASE upper(trim(area_id))
            WHEN 'ALWAYE'        THEN 'ALUVA'
            WHEN 'EDAPALLY'      THEN 'EDAPPALLY'
            WHEN 'KKD'           THEN 'KAKKANAD'
            WHEN 'KAKKANAD EAST' THEN 'KAKKANAD'
            ELSE upper(trim(area_id))
        END AS area,
        upper(trim(state)) AS status,
        channel,
        CASE
            WHEN upper(plan) IN ('HOME', 'HOME 100', 'HOME 300') THEN 'HOME'
            WHEN upper(plan) IN ('BIZ', 'BUSINESS')              THEN 'BUSINESS'
        END AS segment,
        CASE WHEN upper(plan) = 'BIZ' THEN 'BUSINESS' ELSE upper(plan) END AS plan
    FROM tickets
    WHERE upper(trim(category_id)) <> 'TEST'
),
measured AS (
    SELECT
        c.*,
        status IN ('CLOSED', 'RESOLVED') AS is_closed,
        date_diff('minute', created_at, closed_at) / 60.0 AS resolution_hrs
    FROM cleaned c
),
targeted AS (
    SELECT
        m.*,
        d.category_key,
        CASE m.segment WHEN 'HOME'     THEN d.home_target_hrs
                       WHEN 'BUSINESS' THEN d.business_target_hrs END AS sla_target_hrs
    FROM measured m
    LEFT JOIN dim_category d USING (category_name)
)
SELECT
    ticket_id,
    category_key,
    CAST(created_at AS DATE) AS created_date,
    created_at,
    closed_at,
    status,
    is_closed,
    channel,
    area,
    customer_id,
    plan,
    segment,
    resolution_hrs,
    sla_target_hrs,
    -- NULL when the ticket is not closed, has no target, or its plan is unknown
    CASE WHEN is_closed AND closed_at IS NOT NULL AND sla_target_hrs IS NOT NULL
         THEN resolution_hrs <= sla_target_hrs
    END AS sla_met
FROM targeted;
