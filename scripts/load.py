import os
import json
import psycopg2
import logging
from datetime import datetime
from dotenv import load_dotenv

# -----------------------------
# LOGGING
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger()

# -----------------------------
# ENV
# -----------------------------
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST"),
    "database": os.getenv("POSTGRES_DB"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "port": os.getenv("POSTGRES_PORT"),
}

DATA_DIR = "data/raw"

# -----------------------------
# DB CONNECTION
# -----------------------------
def get_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        logger.info("Connected to PostgreSQL")
        return conn
    except Exception as e:
        logger.error(f"Connection failed: {e}")
        return None


# -----------------------------
# CREATE TABLE
# -----------------------------
def create_table(conn):
    query = """
    CREATE TABLE IF NOT EXISTS stg_measurements (
        id SERIAL PRIMARY KEY,
        city TEXT NOT NULL,
        location_id INT NOT NULL,
        sensor_id INT NOT NULL,
        parameter TEXT NOT NULL,
        value FLOAT,
        unit TEXT,
        datetime_utc TIMESTAMP NOT NULL,
        ingestion_date DATE
    );
    """
    with conn.cursor() as cur:
        cur.execute(query)
    conn.commit()
    logger.info("Table ready")


# -----------------------------
# PARSE FILE
# -----------------------------
def parse_file(file_path):
    try:
        with open(file_path, "r") as f:
            data = json.load(f)
    except Exception as e:
        logger.error(f"Failed reading {file_path}: {e}")
        return []

    if not isinstance(data, list):
        logger.error(f"Invalid JSON format in {file_path}")
        return []

    records = []
    ingestion_date = datetime.utcnow().date()

    for row in data:
        if not isinstance(row, dict):
            continue

        try:
            # 🔥 strict validation
            if not all([
                row.get("sensor_id"),
                row.get("location_id"),
                row.get("parameter"),
                row.get("datetime_utc")
            ]):
                continue

            record = (
                row["city"],
                row["location_id"],
                row["sensor_id"],
                row["parameter"],
                row.get("value"),
                row.get("unit"),
                row["datetime_utc"],
                ingestion_date
            )

            records.append(record)

        except Exception as e:
            logger.warning(f"Skipping bad record: {e}")

    return records


# -----------------------------
# INSERT DATA (NO CONFLICT LOGIC)
# -----------------------------
def insert_data(conn, records):
    query = """
    INSERT INTO stg_measurements (
        city, location_id, sensor_id,
        parameter, value, unit,
        datetime_utc, ingestion_date
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
    """

    try:
        with conn.cursor() as cur:
            cur.executemany(query, records)
            logger.info(f"Inserted rows: {cur.rowcount}")

        conn.commit()

    except Exception as e:
        conn.rollback()
        logger.error(f"Insert failed: {e}")


# -----------------------------
# MAIN PIPELINE
# -----------------------------
def load_all_data():
    conn = get_connection()

    if not conn:
        return

    create_table(conn)

    total = 0

    for city in os.listdir(DATA_DIR):
        city_path = os.path.join(DATA_DIR, city)

        if not os.path.isdir(city_path):
            continue

        for file in os.listdir(city_path):
            if not file.endswith(".json"):
                continue

            file_path = os.path.join(city_path, file)

            logger.info(f"Processing {file_path}")

            records = parse_file(file_path)

            if not records:
                logger.warning(f"No valid data in {file_path}")
                continue

            insert_data(conn, records)
            total += len(records)

    logger.info(f"Pipeline complete. Total rows processed: {total}")

    conn.close()


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    load_all_data()