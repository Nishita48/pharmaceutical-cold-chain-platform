# Data Validation and Cleaning Module

## 1. Overview

The Data Validation and Cleaning module checks the sensor readings received from the Python API ingestion module.

It ensures that incoming shipment sensor data contains valid values and identifies temperature breaches during pharmaceutical transportation.

## 2. Objectives

- Identify missing or incomplete sensor data.
- Validate temperature and humidity values.
- Verify GPS coordinates.
- Validate timestamp formats.
- Identify unknown medicine codes.
- Detect temperature breaches using medicine-specific temperature limits.
- Separate invalid readings from valid readings with temperature breaches.

## 3. Module Location

```text
ingestion/
├── fetch_shipments.py
└── validate_data.py

tests/
└── test_validation.py
```

## 4. Data Validation Workflow

1. Fetch shipment information from the FastAPI mock endpoint.
2. Extract individual sensor readings using the ingestion module.
3. Check whether all required fields are available.
4. Validate numeric sensor values.
5. Check humidity and GPS coordinate ranges.
6. Validate the timestamp format.
7. Verify the medicine code and retrieve its temperature limits.
8. Classify valid readings as NORMAL or BREACH.
9. Separate invalid readings and record their validation errors.

## 5. Validation Rules

| Field | Validation rule |
|---|---|
| shipment_code | Must be present and non-empty |
| medicine_code | Must exist in the medicine configuration |
| vehicle_code | Must be present and non-empty |
| temperature_c | Must be numeric and finite |
| humidity_percent | Must be between 0 and 100 |
| latitude | Must be between -90 and 90 |
| longitude | Must be between -180 and 180 |
| recorded_at | Must have a valid ISO 8601 timestamp |

### Temperature Breach Detection

The module checks the recorded temperature against the permitted temperature range configured for each medicine.

- NORMAL: Temperature is within the permitted range.
- BREACH: Temperature is outside the permitted range.

A temperature breach is treated as a valid sensor observation, not invalid data. This is important because genuine temperature excursions must be retained for shipment monitoring and alert generation.

## 6. Execution Instructions

### Prerequisites

- Python installed.
- Required dependencies installed.
- Shipment data generated.
- FastAPI mock server running.

Install the required package if not already installed:

```powershell
python -m pip install requests
```

### Start FastAPI

From the project root:

```powershell
python -m uvicorn api.main:app --reload
```

### Configure Python module paths

Open another terminal at the project root:

```powershell
$env:PYTHONPATH = "data-generator;ingestion"
```

### Run data validation

```powershell
python ingestion/validate_data.py
```

## 7. Automated Testing

The validation module is tested using Python's built-in `unittest` framework.

Run the tests using:

```powershell
python -m unittest discover -s tests -v
```

The test cases cover:

1. Normal temperature readings.
2. Temperature breach detection.
3. Invalid humidity values.
4. Missing temperature values.
5. Invalid latitude.
6. Invalid longitude.
7. Unknown medicine codes.
8. Invalid timestamps.

## 8. Execution Results

During a sample execution with generated shipment data, the module processed 50 sensor readings.

| Metric | Result |
|---|---:|
| Total readings | 50 |
| Valid readings | 50 |
| Invalid readings | 0 |
| Normal temperature readings | 38 |
| Temperature breaches | 12 |

*Note: These results are from one sample execution. Since sensor data is randomly generated, the counts may vary between executions.*

## 9. Error Handling

Invalid readings are separated from valid readings and their associated validation errors are recorded.

Temperature breach readings are retained as valid observations and marked with their temperature status.

## 10. Next Development Stage

The next stage is **Database Integration and Storage**.

The validated sensor readings will be prepared for storage in PostgreSQL, allowing shipment information and sensor observations to be maintained for monitoring and further analysis.

---

**Module Status:** Implemented and tested.

**Related Files:**
- `ingestion/validate_data.py`
- `tests/test_validation.py`
