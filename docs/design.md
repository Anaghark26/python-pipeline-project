CivicPulse – Database Design

1. Project Objective

To build a reliable data pipeline that processes broadband customer complaint data, identifies recurring faults, validates records, and generates meaningful analytical summaries.

2. Database

Database: DuckDB

DuckDB will be used to store and analyse structured data efficiently.

3. Proposed Database Tables

Table 1: Tickets

Stores individual customer complaint records.

Proposed columns:

* ticket_id
* customer_id
* created_at
* closed_at
* category_id
* area_id
* state
* channel
* plan

Table 2: Categories

Stores different complaint categories.

Proposed columns:

* category_id
* category_name

Table 3: Areas

Stores geographical service-area information.

Proposed columns:

* area_id
* area_name

Table 4: Calendar

Stores date-related information for analytical purposes.

Proposed columns:

* date_id
* date
* day
* month
* year
* quarter

Table 5: Daily Summary

Stores aggregated complaint information.

Proposed columns:

* date
* category_id
* area_id
* total_tickets
* closed_tickets
* open_tickets

Table 6: Rejected Records

Maintains records that fail data validation.

Proposed columns:

* record_id
* rejection_reason
* rejected_at

4. Data Validation

The pipeline should check:

1. Missing mandatory values.
2. Duplicate ticket IDs.
3. Invalid date formats.
4. Invalid category or area references.
5. Incorrect ticket status.
6. Invalid date sequences, such as a ticket closing before it was created.

5. Data Quality and Rejection Handling

* Invalid records should not silently disappear.
* Every rejected record should have a reason code.
* Original raw data should remain preserved.
* Corrected and rejected records should be traceable.

Task 01 uses these rejection reason codes:

| Code | Meaning |
| --- | --- |
| `ERR_MISSING_MANDATORY` | A required field other than the creation date is blank. |
| `ERR_INVALID_CREATED_DATE` | The required creation date is blank. |
| `ERR_INVALID_DATE_FORMAT` | The creation or closing date cannot be parsed. |
| `ERR_INVALID_CATEGORY` | The category is not present in the category references. |
| `ERR_INVALID_AREA` | The area is not present in the monthly area references. |
| `ERR_INVALID_STATUS` | The status is not one of the supported ticket states. |
| `ERR_DUPLICATE_TICKET_ID` | The ticket ID has already been accepted from an earlier row. |
| `ERR_INVALID_DATE_SEQUENCE` | The closing date is earlier than the creation date. |

Rejected rows retain their source filename and original row payload. The category
references are built from `TB_tickets_targets.csv` and monthly files; area
references are built from monthly files.

6. Privacy

Customer information must be handled carefully.

Personally identifiable customer information should not be unnecessarily exposed in analytical outputs.

7. Reproducibility

The pipeline should produce consistent results when executed repeatedly using the same input data and configuration.

⸻

Status: Initial proposed design – pending validation against the actual source data and team approval.
