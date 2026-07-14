SELECT
    city,
    DATE(datetime_utc) AS measurement_date,

    AVG(value) AS avg_pollution,

    COUNT(*) AS observations

FROM {{ ref('int_measurements_clean') }}

GROUP BY
    city,
    DATE(datetime_utc)