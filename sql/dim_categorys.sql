-- dim_categorys: One row represents one unique ticket category.

CREATE OR REPLACE TABLE dim_categorys AS
SELECT DISTINCT *
FROM categories;
