-- 1. Parse timestamps: rows ending in 'Z' are UTC, so add 5h30m to get IST. Fix city names.
CREATE OR REPLACE TABLE stg AS
SELECT order_id, customer_id, store_id, rider_id, status, gmv, discount, delivery_fee,
       promo_code, promised_minutes, delivered_minutes, is_test,
       CASE lower(trim(city))
         WHEN 'bombay' THEN 'Mumbai'      WHEN 'mumbai' THEN 'Mumbai'
         WHEN 'blr' THEN 'Bengaluru'      WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
         WHEN 'gurgaon' THEN 'Gurugram'   WHEN 'gurugram' THEN 'Gurugram'
         WHEN 'hyd' THEN 'Hyderabad'      WHEN 'hyderabad' THEN 'Hyderabad'
       END AS city,
       CASE WHEN created_at LIKE '%Z'
            THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS ts_ist
FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'});

-- 2. Remove duplicates AFTER normalising, so an app row and its UTC legacy copy match.
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * FROM stg;

-- 3. Remove test orders.
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;

-- 4. One row per delivered order, with its refund attached.
--    Refunds take the ORIGINAL order's date and night flag, not the refund's own timestamp.
CREATE OR REPLACE TABLE orders AS
WITH refunds AS (
  SELECT replace(order_id, '-R', '') AS order_id, -sum(gmv) AS refund
  FROM clean WHERE status = 'REFUNDED' GROUP BY 1
)
SELECT c.*,
       coalesce(r.refund, 0)                    AS refund,
       hour(ts_ist) < 4                         AS is_night,
       ts_ist >= TIMESTAMP '2026-09-28'         AS since_launch,
       date_trunc('week', ts_ist)::DATE         AS week,
       (delivered_minutes <= promised_minutes)  AS on_time
FROM clean c LEFT JOIN refunds r USING (order_id)
WHERE c.status = 'DELIVERED';
