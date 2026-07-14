import os
import requests
import time
import json
import logging
from datetime import datetime
from dotenv import load_dotenv

# -----------------------------
# LOGGING
# -----------------------------
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

log_file = os.path.join(LOG_DIR, f"extract_{datetime.utcnow().date()}.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger()
# -----------------------------
# ENV
# -----------------------------
load_dotenv()

API_KEY = os.getenv("API_KEY")

BASE_LOCATIONS = "https://api.openaq.org/v3/locations"
BASE_MEASUREMENTS = "https://api.openaq.org/v3/sensors/{sensor_id}/measurements"

HEADERS = {
    "X-API-Key": API_KEY,
    "Accept": "application/json"
}

CITIES = ["Mumbai","Delhi","Bengaluru","Riga","Vilnius","Tallinn","London","Beijing","Berlin","Warsaw"]
TARGET_POLLUTANTS = ["pm25", "pm10", "no2", "o3", "co"]

OUTPUT_DIR = "data/raw"

# -----------------------------
# REQUEST HELPER
# -----------------------------
def make_request(url, params=None):
    for attempt in range(5):
        try:
            response = requests.get(url, headers=HEADERS, params=params, timeout=10)

            if response.status_code == 200:
                return response.json()

            elif response.status_code == 429:
                logger.warning("Rate limited. Sleeping 5s...")
                time.sleep(5)

            else:
                logger.error(f"Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            logger.error(f"Request failed: {e}")
            time.sleep(3)

    return None


# -----------------------------
# GET LOCATIONS
# -----------------------------
def get_locations(city):
    params = {"city": city, "limit": 100}

    data = make_request(BASE_LOCATIONS, params)

    if not data or "results" not in data:
        return []

    return data["results"]


# -----------------------------
# EXTRACT SENSORS + LOCATION
# -----------------------------
def get_sensors_with_location(locations):
    sensor_list = []

    for loc in locations:
        loc_id = loc["id"]

        for sensor in loc.get("sensors", []):
            param = sensor.get("parameter", {}).get("name")

            if param in TARGET_POLLUTANTS:
                sensor_list.append({
                    "sensor_id": sensor["id"],
                    "location_id": loc_id,
                    "parameter": param
                })

    return sensor_list


# -----------------------------
# FETCH + ENRICH DATA
# -----------------------------
def fetch_sensor_data(sensor_id, location_id, city):
    today = datetime.utcnow().strftime("%Y-%m-%d")

    start = f"{today}T00:00:00Z"
    end = f"{today}T23:59:59Z"

    url = BASE_MEASUREMENTS.format(sensor_id=sensor_id)

    params = {
        "datetime_from": start,
        "datetime_to": end,
        "limit": 100
    }

    data = make_request(url, params)

    if not data or "results" not in data:
        return []

    enriched = []

    for row in data["results"]:
        try:
            datetime_utc = row.get("period", {}).get("datetimeFrom", {}).get("utc")

            if not datetime_utc:
                continue  # skip bad records

            enriched_row = {
                "city": city.lower(),
                "location_id": location_id,
                "sensor_id": sensor_id,
                "parameter": row.get("parameter", {}).get("name"),
                "value": row.get("value"),
                "unit": row.get("parameter", {}).get("units"),
                "datetime_utc": datetime_utc
            }

            enriched.append(enriched_row)

        except Exception as e:
            logger.warning(f"Skipping bad record: {e}")

    return enriched


# -----------------------------
# PROCESS CITY
# -----------------------------
def process_city(city):
    logger.info(f"Processing {city}")

    locations = get_locations(city)
    logger.info(f"{city} | Locations found: {len(locations)}")

    sensors = get_sensors_with_location(locations)
    logger.info(f"{city} | Relevant sensors: {len(sensors)}")

    all_results = []

    for s in sensors:
        sensor_id = s["sensor_id"]
        location_id = s["location_id"]
        param = s["parameter"]

        logger.info(f"{city} | Sensor {sensor_id} ({param})")

        data = fetch_sensor_data(sensor_id, location_id, city)

        logger.info(f"{city} | Sensor {sensor_id} → {len(data)} records")

        all_results.extend(data)

    logger.info(f"{city} | Total records: {len(all_results)}")
    return all_results


# -----------------------------
# SAVE DATA
# -----------------------------
def save_data(city, data):
    today = datetime.utcnow().strftime("%Y-%m-%d")

    city_folder = os.path.join(OUTPUT_DIR, city.lower())
    os.makedirs(city_folder, exist_ok=True)

    file_path = os.path.join(city_folder, f"{today}.json")

    with open(file_path, "w") as f:
        json.dump(data, f, indent=2)

    logger.info(f"{city} | Saved → {file_path}")


# -----------------------------
# MAIN
# -----------------------------
def main():
    logger.info("===== START EXTRACTION =====")

    for city in CITIES:
        try:
            data = process_city(city)

            if data:
                save_data(city, data)
            else:
                logger.warning(f"{city} | No data")

        except Exception as e:
            logger.error(f"{city} failed: {e}")

    logger.info("===== DONE =====")


if __name__ == "__main__":
    main()