# CivicPulse – KPI Measure Definitions

## Purpose

This document defines the five key performance indicators (KPIs) used in the CivicPulse Broadband Customer Service Analytics Platform. These definitions follow the calculation logic implemented in `measures.py`.

## 1. Total Ticket Volume

Counts the total number of ticket records in the supplied dataset, representing the overall customer support workload.

**Python function:** `ticket_volume(tickets)`

## 2. Median Time to Close

Calculates the median elapsed time, in days, between ticket creation and closure for tickets with a non-null closing timestamp.

**Python function:** `median_time_to_close(tickets)`

## 3. 90th Percentile Time to Close

Calculates the 90th percentile of elapsed time, in days, between ticket creation and closure for tickets with a non-null closing timestamp.

**Python function:** `percentile_90_time_to_close(tickets)`

## 4. Open Backlog

Counts tickets whose state, after trimming spaces and converting to uppercase, is equal to `OPEN`.

**Python function:** `open_backlog(tickets)`

## 5. Share of Tickets Closed Within Allowed Time (SLA Achievement)

Calculates the percentage of eligible closed tickets resolved within their applicable issue-specific and customer-plan-specific SLA target, excluding records with invalid dates, negative resolution durations or missing applicable SLA targets.

**Python function:** `share_closed_within_allowed_time(tickets, targets)`

## Notes on Calculation Rules

- Closure durations are measured in days for the median and 90th-percentile measures.
- SLA resolution durations and target thresholds are measured in hours.
- SLA targets are selected according to normalized issue and customer-plan values.
- The median and 90th-percentile functions do not explicitly exclude negative closure durations.
- The SLA achievement percentage is calculated only from eligible records.
- The total ticket volume depends on the dataset passed to the function and any upstream filtering.

