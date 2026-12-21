-- 1. Total Ticket Volume
SELECT
    COUNT(*) AS total_ticket_volume
FROM fact_tickets;
-- 2. Median Time to Close (days)
SELECT
    ROUND(
        MEDIAN(
            DATE_DIFF(
                'second',
                CAST(created_at AS TIMESTAMP),
                CAST(closed_at AS TIMESTAMP)
            ) / 86400.0
        ), 2
    ) AS median_time_to_close_days
FROM fact_tickets
WHERE created_at IS NOT NULL
  AND closed_at IS NOT NULL
  AND TRY_CAST(created_at AS TIMESTAMP) IS NOT NULL
  AND TRY_CAST(closed_at AS TIMESTAMP) IS NOT NULL
  AND CAST(closed_at AS TIMESTAMP) >= CAST(created_at AS TIMESTAMP);

  -- 3. 90th Percentile Time to Close (days)
  SELECT
    ROUND(
        QUANTILE_CONT(
            DATE_DIFF(
                'second',
                CAST(created_at AS TIMESTAMP),
                CAST(closed_at AS TIMESTAMP)
            ) / 86400.0,
            0.90
        ), 2
    ) AS percentile_90_time_to_close_days
FROM fact_tickets
WHERE created_at IS NOT NULL
  AND closed_at IS NOT NULL
  AND TRY_CAST(created_at AS TIMESTAMP) IS NOT NULL
  AND TRY_CAST(closed_at AS TIMESTAMP) IS NOT NULL
  AND CAST(closed_at AS TIMESTAMP) >= CAST(created_at AS TIMESTAMP);
