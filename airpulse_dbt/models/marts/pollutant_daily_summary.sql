SELECT
    parameter,
    DATE(datetime_utc) AS measurement_date,

    AVG(value) AS avg_value

FROM {{ ref('int_measurements_clean') }}

GROUP BY
    parameter,
    DATE(datetime_utc)