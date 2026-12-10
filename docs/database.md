# PostgreSQL Database Design

## 1. Overview

The PostgreSQL database is the central storage layer of the Pharmaceutical Cold Chain & Shipment Integrity Platform.

It stores information about medicines, vehicles, sensors, shipments, sensor readings, shipment events, machine learning predictions, alerts, and pipeline execution logs.

The database is designed to maintain structured shipment information and sensor observations while supporting temperature monitoring, data processing, and future analytics.

## 2. Database Objectives

- Maintain medicine and vehicle information.
- Store shipment details and transportation routes.
- Maintain sensor information associated with vehicles.
- Store raw sensor readings received from the ingestion pipeline.
- Store validated and cleaned sensor readings.
- Record shipment events and temperature-related alerts.
- Store machine learning predictions.
- Maintain pipeline execution logs.
- Ensure data consistency using primary keys, foreign keys, unique constraints, and check constraints.

## 3. Database Technologies

| Component | Technology |
|---|---|
| Database | PostgreSQL |
| Database Version | PostgreSQL 18 |
| Database Management Tool | DBeaver Community |
| Database Name | life_sciences_db |
| Host | localhost |
| Port | 5432 |

## 4. Database Schema

The database consists of 10 tables.

| No. | Table Name | Purpose |
|---|---|---|
| 1 | medicines | Stores pharmaceutical medicine information and temperature limits. |
| 2 | vehicles | Stores transportation vehicle details. |
| 3 | sensors | Stores sensor information and vehicle associations. |
| 4 | shipments | Stores shipment details, medicine associations, routes, and delivery information. |
| 5 | sensor_readings_raw | Stores incoming raw sensor readings. |
| 6 | sensor_readings_cleaned | Stores validated and cleaned sensor readings. |
| 7 | shipment_events | Stores events associated with shipments. |
| 8 | ml_predictions | Stores machine learning prediction results. |
| 9 | alerts | Stores shipment monitoring alerts and their statuses. |
| 10 | pipeline_logs | Stores data pipeline execution information. |

## 5. Table Descriptions

### 5.1 Medicines

Stores information about pharmaceutical products.

Important columns:

- medicine_id – Primary key.
- medicine_code – Unique medicine identifier.
- medicine_name – Name of the medicine.
- medicine_category – Medicine category.
- min_temperature_c – Minimum permitted storage temperature.
- max_temperature_c – Maximum permitted storage temperature.
- created_at – Record creation timestamp.

The temperature limits are used to identify temperature excursions during transportation.

### 5.2 Vehicles

Stores information about vehicles used for pharmaceutical transportation.

Important columns:

- vehicle_id – Primary key.
- vehicle_code – Unique vehicle identifier.
- vehicle_type – Type of vehicle.
- registration_number – Vehicle registration number.
- capacity_kg – Vehicle carrying capacity.
- created_at – Record creation timestamp.

### 5.3 Sensors

Stores information about sensors installed in transportation vehicles.

Important columns:

- sensor_id – Primary key.
- sensor_code – Unique sensor identifier.
- sensor_type – Type of sensor.
- manufacturer – Sensor manufacturer.
- vehicle_id – Associated vehicle identifier.
- installation_date – Sensor installation date.
- sensor_status – Current sensor status.

The vehicle_id column references the vehicles table.

### 5.4 Shipments

Stores pharmaceutical shipment information.

Important columns:

- shipment_id – Primary key.
- shipment_code – Unique shipment identifier.
- medicine_id – Associated medicine identifier.
- vehicle_id – Associated vehicle identifier.
- origin – Shipment starting location.
- destination – Shipment destination.
- dispatch_time – Shipment dispatch timestamp.
- expected_delivery_time – Expected delivery timestamp.
- actual_delivery_time – Actual delivery timestamp.
- shipment_status – Current shipment status.
- created_at – Record creation timestamp.
- updated_at – Last update timestamp.

The medicine_id and vehicle_id columns connect shipments with their corresponding medicine and transportation vehicle.

### 5.5 Sensor Readings Raw

Stores incoming sensor readings before validation and cleaning.

Important columns:

- raw_reading_id – Primary key.
- shipment_id – Associated shipment identifier.
- sensor_id – Associated sensor identifier.
- temperature_c – Recorded temperature.
- humidity_percent – Recorded humidity.
- latitude – GPS latitude.
- longitude – GPS longitude.
- recorded_at – Time when the sensor recorded the reading.
- received_at – Time when the reading was received.
- raw_payload – Original JSON sensor payload.
- processing_status – Current processing status.

This table preserves incoming sensor information for further processing.

### 5.6 Sensor Readings Cleaned

Stores validated and cleaned sensor readings.

Important columns:

- reading_id – Primary key.
- raw_reading_id – Reference to the original raw reading.
- shipment_id – Associated shipment identifier.
- sensor_id – Associated sensor identifier.
- temperature_c – Validated temperature.
- humidity_percent – Validated humidity.
- latitude – Validated GPS latitude.
- longitude – Validated GPS longitude.
- recorded_at – Sensor reading timestamp.
- processed_at – Processing timestamp.

This table maintains the processed sensor readings for monitoring and analysis.

### 5.7 Shipment Events

Stores events associated with pharmaceutical shipments.

Important columns:

- event_id – Primary key.
- shipment_id – Associated shipment identifier.
- event_type – Type of shipment event.
- event_description – Description of the event.
- event_location – Location where the event occurred.
- event_time – Event timestamp.
- created_at – Record creation timestamp.

It helps maintain the shipment's event history.

### 5.8 ML Predictions

Stores machine learning prediction results.

Important columns:

- prediction_id – Primary key.
- shipment_id – Associated shipment identifier.
- prediction_type – Type of prediction.
- predicted_breach – Indicates whether a breach is predicted.
- risk_score – Predicted risk score.
- predicted_temperature – Predicted temperature.
- model_name – Machine learning model name.
- model_version – Model version.
- prediction_time – Prediction timestamp.

This table supports future temperature-breach prediction and shipment risk analysis.

### 5.9 Alerts

Stores alerts generated for shipment monitoring.

Important columns:

- alert_id – Primary key.
- shipment_id – Associated shipment identifier.
- reading_id – Related cleaned sensor reading.
- alert_type – Type of alert.
- severity – Alert severity.
- alert_message – Alert description.
- triggered_temperature – Temperature associated with the alert.
- alert_status – Current alert status.
- triggered_at – Alert generation timestamp.
- resolved_at – Alert resolution timestamp.

This table supports monitoring and tracking of shipment-related issues.

### 5.10 Pipeline Logs

Stores information about data pipeline execution.

Important columns:

- log_id – Primary key.
- dag_id – Airflow DAG identifier.
- task_id – Airflow task identifier.
- run_id – Pipeline execution identifier.
- execution_status – Execution status.
- records_processed – Number of processed records.
- error_message – Error details, if any.
- started_at – Execution start time.
- completed_at – Execution completion time.
- created_at – Log creation timestamp.

This table helps monitor pipeline execution and troubleshoot processing failures.

## 6. Entity Relationships

The database uses primary keys and foreign keys to maintain relationships between tables.

### Main relationships

1. Medicines and Shipments: One medicine can be associated with multiple shipments.
2. Vehicles and Sensors: One vehicle can have multiple sensors.
3. Vehicles and Shipments: One vehicle can be associated with multiple shipments.
4. Shipments and Sensor Readings Raw: One shipment can have multiple raw sensor readings.
5. Sensors and Sensor Readings Raw: One sensor can generate multiple raw readings.
6. Sensor Readings Raw and Sensor Readings Cleaned: A raw reading can have at most one corresponding cleaned reading.
7. Shipments and Shipment Events: One shipment can have multiple events.
8. Shipments and ML Predictions: One shipment can have multiple predictions.
9. Shipments and Alerts: One shipment can have multiple alerts.
10. Sensor Readings Cleaned and Alerts: A cleaned reading can be associated with multiple alerts.

### Relationship flow

```text
MEDICINES ───────┐
                 |
                 v
              SHIPMENTS <──── VEHICLES
                 |                 |
                 |                 v
                 |              SENSORS
                 |                 |
                 v                 |
        SENSOR_READINGS_RAW <──────┘
                 |
                 v
      SENSOR_READINGS_CLEANED
                 |
                 v
               ALERTS

SHIPMENTS ───── SHIPMENT_EVENTS
SHIPMENTS ───── ML_PREDICTIONS

PIPELINE_LOGS (Pipeline execution records)
```

## 7. Constraints and Data Integrity

The database uses several constraints to maintain data consistency.

### Primary Keys

Each table has a unique primary key to identify its records.

### Foreign Keys

Foreign keys maintain relationships between related tables and prevent references to nonexistent parent records.

### Unique Constraints

Examples include:

- medicine_code in medicines.
- vehicle_code in vehicles.
- sensor_code in sensors.
- shipment_code in shipments.
- raw_reading_id in sensor_readings_cleaned.

### Check Constraints

The database includes validation constraints such as:

- Medicine minimum temperature must be lower than maximum temperature.
- Humidity must be between 0 and 100 in cleaned readings.
- Latitude must be between -90 and 90.
- Longitude must be between -180 and 180.
- Risk scores must be between 0 and 100.
- Shipment and alert statuses must belong to their configured values.
- Processed record counts cannot be negative.

## 8. Indexing

Indexes are created on frequently queried columns to improve retrieval performance.

Examples include:

- Shipment medicine identifier.
- Shipment vehicle identifier.
- Shipment status.
- Raw sensor reading shipment identifier.
- Raw sensor reading timestamp.
- Cleaned sensor reading shipment identifier.
- Cleaned sensor reading timestamp.
- Alert shipment identifier.
- Alert status.
- ML prediction shipment identifier.
- Shipment event shipment identifier.

## 9. Database File Structure

The database schema is maintained in the project repository.

```text
database/
└── schema.sql
```

The `schema.sql` file contains the SQL definitions for the database tables, constraints, relationships, and indexes.

## 10. Database Setup

### Prerequisites

- PostgreSQL 18 installed.
- DBeaver Community or another PostgreSQL client.
- Access to the project SQL schema file.

### Create the database

Execute the following command in PostgreSQL:

```sql
CREATE DATABASE life_sciences_db;
```

Connect to the newly created database and execute the SQL statements from:

```text
database/schema.sql
```

Verify that all 10 tables have been created successfully.

**Note:** Execute the schema in a fresh database. The exported DDL contains table creation statements and is not intended to be blindly rerun against an existing database.

## 11. Role in the Project Architecture

The PostgreSQL database acts as the central storage layer.

The overall processing flow is:

1. Synthetic shipment data is generated.
2. FastAPI exposes the shipment information.
3. Python ingestion retrieves the data.
4. Data validation checks incoming sensor readings.
5. Raw and cleaned readings are stored in PostgreSQL.
6. Airflow orchestrates scheduled data processing.
7. Machine learning models can use stored data for breach prediction.
8. Alerts and monitoring components use the processed information.

## 12. Next Development Stage

The next stage is **Database Integration with Python**.

The Python ingestion and validation modules will be connected to PostgreSQL to store raw and validated sensor readings in their respective tables.

---

**Database:** life_sciences_db

**Database Technology:** PostgreSQL 18

**Total Tables:** 10

**Schema File:** `database/schema.sql`

**Documentation:** `docs/database.md`

**Status:** Database schema created and documented. 
