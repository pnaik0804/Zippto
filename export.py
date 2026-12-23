"""Write the small files the dashboard reads. Run after run.py, then commit data/*.parquet."""
import duckdb

con = duckdb.connect("zippto.duckdb", read_only=True)
con.execute("""
COPY (
  WITH per_night AS (          -- night orders in each store-night
    SELECT store_id, ts_ist::DATE AS night, count(*) AS n FROM orders WHERE is_night GROUP BY ALL
  )
  SELECT o.order_id, o.customer_id, o.city, o.store_id, o.ts_ist, o.week,
         CASE WHEN hour(o.ts_ist) < 4 THEN '00-04 (night)' WHEN hour(o.ts_ist) < 12 THEN '06-12'
              WHEN hour(o.ts_ist) < 18 THEN '12-18' ELSE '18-24' END AS hour_band,
         e.experiment_group, o.gmv, o.refund, o.on_time,
         -- each night order carries an equal share of its store-night cost
         o.cm_before_store - coalesce(s.cost / p.n, 0) AS margin
  FROM order_margin o
  JOIN read_csv_auto('data/experiment_assignment.csv') e USING (customer_id)
  LEFT JOIN per_night p ON o.is_night AND p.store_id = o.store_id AND p.night = o.ts_ist::DATE
  LEFT JOIN store_nights s ON s.store_id = p.store_id AND s.night = p.night
) TO 'data/dashboard.parquet' (FORMAT parquet, COMPRESSION zstd)
""")

# Sharing cost across orders only works if no store-night is empty. Stop if that ever changes.
empty = con.execute("""
SELECT count(*) FROM store_nights s WHERE NOT EXISTS (
  SELECT 1 FROM orders o WHERE o.is_night AND o.store_id = s.store_id AND o.ts_ist::DATE = s.night)
""").fetchone()[0]
assert empty == 0, f"{empty} store-nights have no orders: their cost would be lost"
print("wrote data/dashboard.parquet")
