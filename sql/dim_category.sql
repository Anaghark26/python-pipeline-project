-- Dimension table: one row represents one category.
-- dim_category: one row per canonical ticket issue category, with its SLA target hours for Home and Business plans (NULL where no target is defined).
CREATE OR REPLACE TABLE dim_category AS
WITH categories AS (
    SELECT ISSUE AS category_name, HOME_HRS AS home_target_hrs, BUSINESS_HRS AS business_target_hrs
    FROM raw_targets
    UNION ALL
    -- Categories that appear in tickets but have no SLA target in the targets file
    SELECT 'INSTALLATION', NULL, NULL
    UNION ALL
    SELECT 'BILLING', NULL, NULL
)
SELECT
    row_number() OVER (ORDER BY category_name) AS category_key,
    category_name,
    home_target_hrs,
    business_target_hrs
FROM categories;
