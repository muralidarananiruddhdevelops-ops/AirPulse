SELECT
    city,
    DATE(datetime_utc) AS measurement_date,
    parameter,

    AVG(value) AS avg_value,
    MAX(value) AS max_value,
    MIN(value) AS min_value,

    COUNT(*) AS observations

FROM {{ ref('int_measurements_clean') }}

GROUP BY
    city,
    DATE(datetime_utc),
    parameter