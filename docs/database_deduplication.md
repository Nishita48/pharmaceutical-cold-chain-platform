# Database Deduplication Migration

## Objective
Remove duplicate sensor readings from the raw and cleaned
sensor reading tables and enforce uniqueness.

## Problem Identified
- Duplicate groups: 28,700
- Extra raw records: 54,764
- Extra cleaned records: 54,764
- Duplicate measurement groups had identical values.

## Migration Performed
1. Created a database backup before cleanup.
2. Identified canonical records using ROW_NUMBER().
3. Retained one record per shipment and timestamp.
4. Deleted corresponding duplicate cleaned records.
5. Deleted duplicate raw records.
6. Added a unique constraint on shipment_id and recorded_at.

## Final Results
- Raw records: 28,851
- Cleaned records: 28,851
- Duplicate groups: 0
- Raw records without cleaned records: 0
- Mismatched records: 0

## Database Constraint

UNIQUE (shipment_id, recorded_at)

Constraint name:
uq_raw_shipment_recorded_at

## Verification
The migration was verified using:
- 001_analyze_duplicate_readings.py
- PostgreSQL constraint inspection.

All verification checks passed.

## Design Consideration
The uniqueness rule assumes one combined sensor observation
per shipment at each timestamp. If the data model later
supports separate sensor observations, this constraint
must be reviewed.