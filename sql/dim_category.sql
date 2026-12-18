-- dim_category: One row represents one unique ticket category.

CREATE OR REPLACE TABLE dim_category AS
SELECT DISTINCT *
FROM categories;
