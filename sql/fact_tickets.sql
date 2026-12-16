-- fact_ticket: one row per support ticket (TEST tickets removed, duplicate ticket IDs collapsed), with cleaned dimensions, parsed timestamps and SLA outcome.
CREATE OR REPLACE TABLE fact_ticket AS
WITH parsed AS (
    SELECT
        TICKET_ID AS ticket_id,
        COALESCE(try_strptime(CREATED, '%d-%m-%Y %H:%M'),
                 try_strptime(CREATED, '%d/%m/%y %I:%M %p'),
                 try_strptime(CREATED, '%Y-%m-%dT%H:%M:%S')) AS created_at,
        COALESCE(try_strptime(CLOSED, '%d-%m-%Y %H:%M'),
                 try_strptime(CLOSED, '%d/%m/%y %I:%M %p'),
                 try_strptime(CLOSED, '%Y-%m-%dT%H:%M:%S')) AS closed_at,
        CASE upper(trim(ISSUE))
            WHEN 'NO INTERNET'      THEN 'NO INTERNET'
            WHEN 'INTERNET DOWN'    THEN 'NO INTERNET'
            WHEN 'NO CONNECTIVITY'  THEN 'NO INTERNET'
            WHEN 'LINK DOWN'        THEN 'LINK DOWN'
            WHEN 'LOS / LINK DOWN'  THEN 'LINK DOWN'
            WHEN 'SLOW SPEED'       THEN 'SLOW SPEED'
            WHEN 'LOW SPEED'        THEN 'SLOW SPEED'
            WHEN 'SPEED ISSUE'      THEN 'SLOW SPEED'
            ELSE upper(trim(ISSUE))
        END AS category_name,
        CASE upper(trim(AREA))
            WHEN 'ALWAYE'        THEN 'ALUVA'
            WHEN 'EDAPALLY'      THEN 'EDAPPALLY'
            WHEN 'KKD'           THEN 'KAKKANAD'
            WHEN 'KAKKANAD EAST' THEN 'KAKKANAD'
            ELSE upper(trim(AREA))
        END AS area,
        upper(trim(STATE)) AS status,
        VIA AS channel,
        CUST_ID AS customer_id,
        CASE
            WHEN upper(PLAN) IN ('HOME', 'HOME 100', 'HOME 300') THEN 'HOME'
            WHEN upper(PLAN) IN ('BIZ', 'BUSINESS')              THEN 'BUSINESS'
        END AS segment,
        CASE
            WHEN upper(PLAN) = 'BIZ' THEN 'BUSINESS'
            ELSE upper(PLAN)
        END AS plan
    FROM raw_tickets
    WHERE upper(trim(ISSUE)) <> 'TEST'
),
deduped AS (
    -- Duplicate ticket IDs differ only by channel; keep one row deterministically
    SELECT * FROM parsed
    QUALIFY row_number() OVER (PARTITION BY ticket_id ORDER BY channel) = 1
),
measured AS (
    SELECT
        d.*,
        status IN ('CLOSED', 'RESOLVED') AS is_closed,
        -- Closed-before-created is a data error: no resolution time is reported
        CASE WHEN closed_at >= created_at
             THEN date_diff('minute', created_at, closed_at) / 60.0
        END AS resolution_hrs
    FROM deduped d
)
SELECT
    m.ticket_id,
    c.category_key,
    CAST(m.created_at AS DATE) AS created_date,
    m.created_at,
    m.closed_at,
    m.status,
    m.is_closed,
    m.channel,
    m.area,
    m.customer_id,
    m.plan,
    m.segment,
    m.resolution_hrs,
    m.closed_at < m.created_at AS has_invalid_dates,
    CASE m.segment WHEN 'HOME' THEN c.home_target_hrs
                   WHEN 'BUSINESS' THEN c.business_target_hrs END AS sla_target_hrs,
    -- NULL when ticket is not closed, has bad dates, has no target, or plan is unknown
    CASE WHEN m.is_closed AND m.resolution_hrs IS NOT NULL
              AND (CASE m.segment WHEN 'HOME' THEN c.home_target_hrs
                                  WHEN 'BUSINESS' THEN c.business_target_hrs END) IS NOT NULL
         THEN m.resolution_hrs <= (CASE m.segment WHEN 'HOME' THEN c.home_target_hrs
                                                  ELSE c.business_target_hrs END)
    END AS sla_met
FROM measured m
LEFT JOIN dim_category c USING (category_name);
