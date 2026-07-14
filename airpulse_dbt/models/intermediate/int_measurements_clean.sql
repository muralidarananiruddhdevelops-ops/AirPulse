WITH measurements AS (

    SELECT *
    FROM {{ ref('stg_measurements_dbt') }}

)

SELECT
    *
FROM measurements
WHERE value IS NOT NULL
  AND parameter IS NOT NULL
  AND datetime_utc IS NOT NULL