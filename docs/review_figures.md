# CivicPulse – Review Figures and SQL Verification

## 1. Purpose

This document records the verified KPI figures generated from the CivicPulse validated DuckDB database.

The Python calculations were independently checked against SQL queries. Both methods produced matching results.

## 2. Verified KPI Results

| KPI | Verified Result |
|---|---:|
| Total Ticket Volume | 29,510 |
| Median Time to Close | 0.54 days |
| 90th Percentile Closure Time | 3.11 days |
| Open Backlog | 1,553 |
| SLA Achievement | 78.62% |

## 3. SQL Verification

The SQL verification was performed using `verify_sql_figures.py`.

The SQL calculations use the `fact_tickets` table and the SLA target file:

`TB_tickets_Nov25_Oct26/TB_tickets_targets.csv`

### KPI 1 – Total Ticket Volume

```sql
SELECT COUNT(*) AS total_ticket_volume
FROM fact_tickets;
```

Expected result: **29,510**

### KPI 2 – Median Time to Close

```sql
SELECT MEDIAN(
    DATE_DIFF('microsecond', created_at, closed_at)
    / 86400000000.0
) AS median_time_to_close_days
FROM fact_tickets
WHERE created_at IS NOT NULL
  AND closed_at IS NOT NULL;
```

Expected result: **0.544097 days**

### KPI 3 – 90th Percentile Closure Time

```sql
SELECT QUANTILE_CONT(
    DATE_DIFF('microsecond', created_at, closed_at)
    / 86400000000.0,
    0.90
) AS p90_closure_time_days
FROM fact_tickets
WHERE created_at IS NOT NULL
  AND closed_at IS NOT NULL;
```

Expected result: **3.105764 days**

### KPI 4 – Open Backlog

```sql
SELECT COUNT(*) AS open_backlog
FROM fact_tickets
WHERE UPPER(TRIM(state)) = 'OPEN';
```

Expected result: **1,553**

### KPI 5 – SLA Achievement

The SLA calculation uses:
- Normalized ticket issue categories.
- Normalized customer plans.
- Home and Business SLA targets.
- Valid creation and closure timestamps.
- Non-negative resolution times.
- Tickets with an available SLA target.

The full SQL implementation, including the target-file join and category/plan normalization, is maintained in `verify_sql_figures.py`.

Expected result: **78.618689%**

## 4. Verification Evidence

Verification commands:

```powershell
python .\verify_measures.py
python .\verify_sql_figures.py
```

Both scripts completed successfully.

| Verification | Status |
|---|---|
| Python KPI calculations | Successful |
| SQL KPI calculations | Successful |
| Ticket volume comparison | Matched |
| Median closure comparison | Matched |
| P90 closure comparison | Matched |
| Open backlog comparison | Matched |
| SLA achievement comparison | Matched |

## 5. Conclusion

All five CivicPulse KPI figures were successfully reproduced using both Python and SQL.

The results confirm that the SQL verification calculations match the Python measures for the validated dataset.

**Note:** These figures were verified using `civicpulse_validated_backup.duckdb`.