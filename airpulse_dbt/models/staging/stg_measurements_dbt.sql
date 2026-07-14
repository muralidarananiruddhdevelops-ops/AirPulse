SELECT
    id,
    LOWER(city) AS city,
    location_id,
    sensor_id,
    LOWER(parameter) AS parameter,
    value,
    unit,
    datetime_utc,
    ingestion_date
FROM {{ source('raw', 'stg_measurements') }}