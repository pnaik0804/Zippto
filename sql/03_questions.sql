-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv - refund), 2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0 * avg(is_night::INT), 3) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv), 2) AS aov FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
-- Q5
SELECT is_night, round(100.0 * avg(on_time::INT), 3) AS on_time_pct FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
-- Q6
SELECT is_night, round(sum(cm_per_order * orders) / sum(orders), 3) AS cm_per_order FROM economics GROUP BY is_night ORDER BY is_night DESC;
-- Q7
SELECT city, round(cm_per_order, 3) AS night_cm_per_order FROM economics WHERE is_night ORDER BY cm_per_order;
-- Q8
SELECT round(100.0 * avg((n >= 2)::INT), 3) AS night_repeat_pct
FROM (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND is_night GROUP BY customer_id);
-- Q9
SELECT is_night, round(100.0 * sum(refund) / sum(gmv), 4) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
-- Q10
SELECT (SELECT count(*) FROM stg) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS raw_utc_rows FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'}) WHERE created_at LIKE '%Z';
-- Q12
WITH per_user AS (
  SELECT e.customer_id, e.experiment_group, count(o.order_id) AS night_orders
  FROM read_csv_auto('data/experiment_assignment.csv') e
  LEFT JOIN orders o ON o.customer_id = e.customer_id AND o.is_night AND o.since_launch
  GROUP BY ALL
), g AS (SELECT experiment_group, avg(night_orders) AS per_user FROM per_user GROUP BY 1)
SELECT f.per_user AS free_delivery, c.per_user AS control, 100 * (f.per_user / c.per_user - 1) AS lift_pct
FROM g f, g c WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control';
