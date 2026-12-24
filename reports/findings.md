# CivicPulse – Ticket Repeat-Complaint Findings

**Company:** TARANG BROADBAND PRIVATE LIMITED  
**Reporting period:** 1 November 2025 – 31 October 2026  
**Prepared for:** Operations review  
**Source:** Validated CivicPulse DuckDB database (`tickets` table)  
**Status:** Analytical findings based on the currently available ticket data

---

## 1. Executive summary

The five areas with the highest numbers of repeat complaints are **Cherthala (76), Aluva (67), Kayamkulam (61), Ollur (60), and Fort Kochi (41)**. Together, these areas recorded **305 repeat tickets from 9,899 eligible tickets**, a combined repeat-ticket rate of **3.08%**. This is higher than the overall eligible-ticket repeat rate of **1.7343%**.

If the five areas achieved the overall benchmark, the analysis estimates that approximately **133.31 repeat tickets** could have been avoided across the 12-month period, or approximately **11.11 per month**. This is a benchmark-based improvement opportunity, not a forecast or a confirmed saving.

**Technician-visit savings cannot be established from the available database.** The ticket tables do not contain technician visit dates, visit counts, technician identifiers, or visit costs. Repeat tickets must not be treated as technician visits. Visit records linked to ticket IDs are required to calculate actual visits avoided and cost savings.

## 2. Client question and answer

**Client question:** Which five areas/issue types have the most repeat complaints, and are monthly technician visits saved if the worst five match the average?

**Answer:** The five areas with the most repeat complaints are Cherthala, Aluva, Kayamkulam, Ollur, and Fort Kochi. Their combined repeat rate is 3.08%, compared with the overall rate of 1.7343%. Matching the overall benchmark represents a potential reduction of about 133 repeat tickets over the year (about 11.11 per month). The current data cannot confirm how many technician visits or how much money this would save because technician-visit records are not available.

The top five area-and-issue combinations in the initial ranking were all **Slow Speed**:
- Cherthala – 38 repeat tickets
- Aluva – 35
- Ollur – 34
- Fort Kochi – 25
- Kayamkulam – 24

These are area-and-issue combinations, not a ranking of the five areas across all issue types. The area ranking in Section 3 combines eligible issue types within each area.

## 3. Top five areas by repeat complaints

| Rank | Area | Eligible tickets | Repeat tickets | Repeat-ticket rate |
|---:|---|---:|---:|---:|
| 1 | Cherthala | 2,124 | 76 | 3.58% |
| 2 | Aluva | 1,875 | 67 | 3.57% |
| 3 | Kayamkulam | 2,002 | 61 | 3.05% |
| 4 | Ollur | 1,990 | 60 | 3.02% |
| 5 | Fort Kochi | 1,908 | 41 | 2.15% |
| **Total** | **Top five areas** | **9,899** | **305** | **3.08%** |

The combined rate is calculated as 305 ÷ 9,899. It is a weighted rate, not the simple average of the five area percentages.

All five areas are above the overall benchmark of 1.7343%. Cherthala has the highest repeat count and highest repeat rate among the five. Fort Kochi has the lowest repeat rate among the five, but it is still above the overall benchmark.

## 4. Overall benchmark and potential improvement

| Measure | Result |
|---|---:|
| Total eligible tickets across all areas | 26,236 |
| Repeat tickets across all areas | 455 |
| Overall repeat-ticket rate | 1.7343% |
| Eligible tickets in the top five areas | 9,899 |
| Repeat tickets in the top five areas | 305 |
| Combined repeat-ticket rate in the top five | 3.08% |
| Expected repeats in the top five at the overall benchmark | Approximately 171.69 |
| Potential excess repeats above the benchmark | Approximately 133.31 |
| Average potential excess repeats per month | Approximately 11.11 |

The potential excess is calculated by applying the exact overall repeat rate (455 ÷ 26,236) to each month's eligible ticket volume in the five areas, then subtracting that expected count from actual repeats. Negative monthly differences are set to zero. The result is a comparative improvement estimate; it does not prove that every excess repeat can be prevented.

### Monthly potential excess repeat complaints

| Month | Tickets in top five | Actual repeats | Expected repeats at overall benchmark | Potential excess repeats |
|---|---:|---:|---:|---:|
| Nov 2025 | 710 | 31 | 12.31 | 18.69 |
| Dec 2025 | 641 | 24 | 11.12 | 12.88 |
| Jan 2026 | 768 | 22 | 13.32 | 8.68 |
| Feb 2026 | 686 | 28 | 11.90 | 16.10 |
| Mar 2026 | 709 | 18 | 12.30 | 5.70 |
| Apr 2026 | 634 | 12 | 11.00 | 1.00 |
| May 2026 | 615 | 13 | 10.67 | 2.33 |
| Jun 2026 | 1,110 | 34 | 19.25 | 14.75 |
| Jul 2026 | 1,444 | 57 | 25.04 | 31.96 |
| Aug 2026 | 1,265 | 28 | 21.94 | 6.06 |
| Sep 2026 | 639 | 21 | 11.08 | 9.92 |
| Oct 2026 | 678 | 17 | 11.76 | 5.24 |
| **Total** | **9,899** | **305** | **171.69** | **133.31** |

### Chart: potential excess repeat complaints by month

The chart shows the estimated number of repeat complaints above the overall benchmark in each month.

```mermaid
xychart-beta
    title "Potential excess repeat complaints by month"
    x-axis ["Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]
    y-axis "Potential excess repeats" 0 --> 35
    bar [18.69, 12.88, 8.68, 16.10, 5.70, 1.00, 2.33, 14.75, 31.96, 6.06, 9.92, 5.24]
```

July 2026 has the largest estimated opportunity (31.96 excess repeat complaints), followed by November 2025 (18.69) and February 2026 (16.10). These months are useful starting points for operational investigation.

## 5. Methodology

### 5.1 Data and period

The analysis used the `tickets` table in the validated CivicPulse DuckDB backup. The observed ticket period is **1 November 2025 to 31 October 2026**, covering 12 calendar months. The table contains ticket ID, customer ID, creation and closure timestamps, category, area, state, channel, and plan.

### 5.2 Eligible ticket scope

For this repeat-complaint analysis, categories labelled `INSTALLATION` and `BILLING` were excluded, consistent with the exclusion stated on the client's Monthly Service Report template.

This leaves **26,236 eligible tickets**. Other categories, including `TEST`, were not excluded by the SQL used for this analysis. Confirm with the client whether any additional categories should be excluded before final sign-off.

### 5.3 Standardisation

- Area names were standardised using uppercase text and trimming leading/trailing spaces.
- Issue categories were standardised as follows:
  - `INTERNET DOWN`, `NO INTERNET`, and `NO CONNECTIVITY` → `NO INTERNET`
  - `LINK DOWN`, `LOS / LINK DOWN` → `LINK DOWN`
  - `SLOW SPEED`, `LOW SPEED`, and `SPEED ISSUE` → `SLOW SPEED`
- Other category values were retained in uppercase.

**Data-quality limitation:** This does not merge every possible spelling or naming variation in area names. For example, `EDAPALLY` and `EDAPPALLY` remain separate after uppercase conversion. The five areas shown in the ranking were not affected by the known area spelling variants in the area list, but a complete area master-data mapping should be agreed before publishing a final operational league table.

### 5.4 Repeat-ticket definition

A repeat complaint was counted when the same customer had a second or subsequent ticket in the **same calendar month**, for the **same standardised area and issue category**. Tickets were ordered by creation timestamp and ticket ID. The first ticket in each customer–area–issue–month group was treated as the initial complaint; subsequent tickets in that group were counted as repeats.

This is an operational definition used for this analysis. It should be confirmed with the client. In particular, it does not count a complaint in a later month as a repeat of a complaint from an earlier month.

### 5.5 Calculations

- **Area repeat rate** = repeat tickets in the area ÷ eligible tickets in the area × 100.
- **Overall benchmark rate** = 455 repeat tickets ÷ 26,236 eligible tickets = 1.7343%.
- **Monthly expected repeats at benchmark** = monthly eligible tickets in the top five areas × exact overall benchmark rate.
- **Monthly potential excess repeats** = the greater of zero and (actual monthly repeats − expected monthly repeats).
- **Average monthly potential excess** = total monthly potential excess ÷ 12.

Figures are rounded for display. Calculations use the underlying counts and unrounded benchmark rate.

## 6. Technician visits and potential savings

The available ticket schema does not include technician visit records or costs. It contains no technician ID, visit date, visit count, or visit-to-ticket link.

Therefore:
- The analysis estimates potential repeat-ticket reduction only.
- It does not calculate technician visits saved.
- It does not calculate technician labour, travel, or operating-cost savings.
- A repeat ticket is not necessarily a repeat technician visit: it may be resolved remotely, grouped with another ticket, or handled without a field visit.

To measure actual visit savings, collect a technician visit table with at least:
- `visit_id`
- `ticket_id`
- `technician_id`
- `visit_date`
- `visit_status` (completed, cancelled, no access, etc.)
- `visit_cost` or a consistent cost-allocation measure

With these records, Operations can compare completed visits associated with repeat complaints before and after interventions, while controlling for ticket volume and issue mix.

## 7. Recommendations

1. **Prioritise Cherthala and Aluva.** They have the highest repeat counts and repeat rates among the five areas. Review recurring customer, network-segment, and issue patterns.
2. **Investigate Slow Speed complaints.** Slow Speed was the leading issue in each of the five highest-ranked area-and-issue combinations. Check capacity, congestion, signal quality, and recurring faults before deciding on interventions.
3. **Start recording technician visits against ticket IDs.** Capture completed visits, repeat visits, technician time, and visit cost so future reports can quantify actual visit and cost savings.

## 8. Limitations and items to confirm before final submission

- Confirm that the client's definition of a repeat complaint matches the same-customer, same-area, same-issue, same-calendar-month rule used here.
- Confirm whether categories such as `TEST` should be excluded in addition to Installation and Billing.
- Approve a master mapping for area spelling variants and issue-category aliases.
- Confirm that the 1.7343% overall rate is the agreed comparison benchmark. It includes all eligible areas, including the five areas being assessed.
- Technician visit savings remain unmeasured until visit-level data is supplied.
- The client's weekly template asks for brought-forward, created, resolved, pending, beyond-time, and outage remarks. Those fields have not been calculated in this findings analysis. The client's monthly template also asks for `% within time`, `FTR %`, and repeat measures. These service metrics require their own agreed definitions and validation before being populated.

## 9. Conclusion

Cherthala, Aluva, Kayamkulam, Ollur, and Fort Kochi are the five areas with the highest repeat-ticket counts in the 12-month analysis. Their combined repeat rate (3.08%) is above the overall eligible-ticket benchmark (1.7343%). Reaching that benchmark represents an estimated opportunity to reduce repeat complaints by approximately 133.31 tickets over the year, or 11.11 per month.

This is an opportunity estimate, not a confirmed saving. The current database does not show technician visits, so the number of monthly technician visits saved—and any associated financial benefit—cannot yet be established.
