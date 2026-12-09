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

6. Privacy

Customer information must be handled carefully.

Personally identifiable customer information should not be unnecessarily exposed in analytical outputs.

7. Reproducibility

The pipeline should produce consistent results when executed repeatedly using the same input data and configuration.

⸻

Status: Initial proposed design – pending validation against the actual source data and team approval.
