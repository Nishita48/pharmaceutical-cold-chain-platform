
# Number of shipments to generate
NUM_SHIPMENTS = 5

# Number of sensor readings per shipment
READINGS_PER_SHIPMENT = 10


# Temperature configuration (Celsius)
MIN_TEMPERATURE = 2.0
MAX_TEMPERATURE = 8.0

# Temperature breach range
BREACH_MIN_TEMPERATURE = 8.1
BREACH_MAX_TEMPERATURE = 15.0

# Humidity configuration (Percentage)
MIN_HUMIDITY = 40.0
MAX_HUMIDITY = 70.0


# Medicine details and their permitted temperature ranges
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


# Shipment routes with geographical coordinates
ROUTES = [
    {
        "origin": "Chennai",
        "destination": "Bengaluru",
        "start_lat": 13.0827,
        "start_lon": 80.2707,
        "end_lat": 12.9716,
        "end_lon": 77.5946
    },
    {
        "origin": "Chennai",
        "destination": "Coimbatore",
        "start_lat": 13.0827,
        "start_lon": 80.2707,
        "end_lat": 11.0168,
        "end_lon": 76.9558
    },
    {
        "origin": "Bengaluru",
        "destination": "Hyderabad",
        "start_lat": 12.9716,
        "start_lon": 77.5946,
        "end_lat": 17.3850,
        "end_lon": 78.4867
    }
]
