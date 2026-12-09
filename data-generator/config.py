
# Number of shipments to generate
NUM_SHIPMENTS = 5

# Number of sensor readings per shipment
READINGS_PER_SHIPMENT = 10

# Normal pharmaceutical storage temperature range
MIN_TEMPERATURE = 2.0
MAX_TEMPERATURE = 8.0

# Temperature breach simulation range
BREACH_MIN_TEMPERATURE = 8.1
BREACH_MAX_TEMPERATURE = 15.0

# Normal humidity range
MIN_HUMIDITY = 40.0
MAX_HUMIDITY = 70.0

# Sample pharmaceutical products
MEDICINES = [
    {
        "medicine_code": "MED001",
        "medicine_name": "Insulin",
        "min_temperature": 2.0,
        "max_temperature": 8.0
    },
    {
        "medicine_code": "MED002",
        "medicine_name": "COVID-19 Vaccine",
        "min_temperature": 2.0,
        "max_temperature": 8.0
    },
    {
        "medicine_code": "MED003",
        "medicine_name": "Antibiotic Injection",
        "min_temperature": 2.0,
        "max_temperature": 8.0
    }
]

# Simulated transportation routes
ROUTES = [
    {
        "origin": "Chennai",
        "destination": "Bengaluru"
    },
    {
        "origin": "Chennai",
        "destination": "Coimbatore"
    },
    {
        "origin": "Bengaluru",
        "destination": "Hyderabad"
    }
]
