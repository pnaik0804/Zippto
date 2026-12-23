-- Night store cost: every night-enabled store x every night since launch, orders or not.
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d.night::DATE AS night,
       (SELECT night_store_cost_per_store_per_night_inr FROM read_json_auto('data/cost_sheet.json')) AS cost
FROM read_csv_auto('data/stores.csv') s
CROSS JOIN range(DATE '2026-09-28', (SELECT max(ts_ist)::DATE + 1 FROM orders), INTERVAL 1 DAY) d(night)
WHERE s.night_enabled;

-- Per-order margin before night store cost.
CREATE OR REPLACE TABLE order_margin AS
SELECT o.*,
       k.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
       h.rider_cost_per_order AS rider_cost,
       k.packaging_cost_per_order AS packaging_cost,
       k.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee
         - h.rider_cost_per_order - k.packaging_cost_per_order AS cm_before_store
FROM orders o
JOIN read_csv_auto('data/cost_rider_by_hour.csv') h ON h.hour = hour(o.ts_ist)
CROSS JOIN read_json_auto('data/cost_sheet.json') k;

-- City x night/day since launch. Store cost is subtracted in total, so empty nights count.
CREATE OR REPLACE VIEW economics AS
WITH o AS (
  SELECT city, is_night, count(*) AS orders, sum(gmv) AS gmv, sum(net_revenue) AS net_revenue,
         sum(rider_cost) AS rider, sum(packaging_cost) AS packaging, sum(refund) AS refunds
  FROM order_margin WHERE since_launch GROUP BY ALL
), s AS (SELECT city, true AS is_night, sum(cost) AS store_cost FROM store_nights GROUP BY city)
SELECT o.*, coalesce(s.store_cost, 0) AS store_cost,
       (net_revenue - rider - packaging - coalesce(s.store_cost, 0)) / orders AS cm_per_order
FROM o LEFT JOIN s USING (city, is_night);
