
-- dim_category: one row per ticket category, including all categories in validated tickets and their SLA targets.

CREATE OR REPLACE TABLE dim_category AS

WITH all_categories AS (

    -- Categories found in validated tickets
    SELECT DISTINCT
        UPPER(TRIM(category_id)) AS category_name
    FROM tickets
    WHERE category_id IS NOT NULL
      AND TRIM(category_id) <> ''

    UNION

    -- Categories found in the SLA targets file
    SELECT DISTINCT
        UPPER(TRIM(ISSUE)) AS category_name
    FROM raw_targets
    WHERE ISSUE IS NOT NULL
      AND TRIM(ISSUE) <> ''
),

target_values AS (

    SELECT
        UPPER(TRIM(ISSUE)) AS category_name,
        MAX(TRY_CAST(HOME_HRS AS INTEGER)) AS home_target_hrs,
        MAX(TRY_CAST(BUSINESS_HRS AS INTEGER)) AS business_target_hrs
    FROM raw_targets
    GROUP BY UPPER(TRIM(ISSUE))
)

SELECT
    ROW_NUMBER() OVER (ORDER BY c.category_name) AS category_key,
    c.category_name,
    t.home_target_hrs,
    t.business_target_hrs

FROM all_categories c

LEFT JOIN target_values t
    ON c.category_name = t.category_name;
