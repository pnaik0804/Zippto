"""Experiment readout: free delivery vs control. Run after run.py."""
import duckdb
import numpy as np
from scipy import stats

con = duckdb.connect("zippto.duckdb", read_only=True)

# One row per ASSIGNED user, including users with zero orders.
users = con.execute("""
SELECT e.customer_id, e.experiment_group AS grp,
  count(o.order_id) FILTER (since_launch AND is_night)                      AS night_orders,
  count(o.order_id) FILTER (since_launch AND NOT is_night)                  AS day_orders,
  count(o.order_id) FILTER (since_launch)                                   AS all_orders,
  coalesce(sum(gmv) FILTER (since_launch), 0)                               AS gmv,
  coalesce(sum(gmv) FILTER (since_launch AND is_night), 0)                  AS night_gmv,
  coalesce(sum(cm_before_store) FILTER (since_launch), 0)                   AS margin,
  coalesce(sum(cm_before_store - refund) FILTER (since_launch), 0)          AS margin_after_refunds,
  count(o.order_id) FILTER (NOT since_launch)                               AS pre_orders,
  coalesce(sum(gmv) FILTER (NOT since_launch), 0)                           AS pre_gmv
FROM read_csv_auto('data/experiment_assignment.csv') e
LEFT JOIN order_margin o USING (customer_id)
GROUP BY ALL
""").df()
users["any_night"] = (users.night_orders > 0).astype(float)
users["any_order"] = (users.all_orders > 0).astype(float)
t = users[users.grp == "free_delivery"]
c = users[users.grp == "control"]


def compare(name, a, b):
    """Difference in per-user means, 95% CI and Welch p-value."""
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    p = stats.ttest_ind(a, b, equal_var=False).pvalue
    print(f"{name:34s} T={a.mean():9.4f} C={b.mean():9.4f} diff={diff:+9.4f} "
          f"CI=[{diff-1.96*se:+.4f}, {diff+1.96*se:+.4f}] p={p:.3g}")


def compare_ratio(name, num, den):
    """Ratio metrics such as AOV. Users are the random unit, so use the delta method."""
    out = []
    for g in (t, c):
        x, y = g[num], g[den]
        r = x.sum() / y.sum()
        out.append((r, (x - r * y).var() / (len(g) * y.mean() ** 2)))
    diff = out[0][0] - out[1][0]
    se = np.sqrt(out[0][1] + out[1][1])
    p = 2 * stats.norm.sf(abs(diff / se))
    print(f"{name:34s} T={out[0][0]:9.4f} C={out[1][0]:9.4f} diff={diff:+9.4f} "
          f"CI=[{diff-1.96*se:+.4f}, {diff+1.96*se:+.4f}] p={p:.3g}")


print("RANDOMISATION: sample ratio p =", round(stats.binomtest(len(t), len(users)).pvalue, 3))
compare("pre-launch orders per user", t.pre_orders, c.pre_orders)
compare("pre-launch GMV per user", t.pre_gmv, c.pre_gmv)
cust = users.merge(con.execute("SELECT * FROM read_csv_auto('data/customers.csv')").df())
cust["tenure"] = (np.datetime64("2026-09-28") - cust.signup_date.values.astype("datetime64[D]")).astype("timedelta64[D]").astype(int)
print("city balance chi-square p =", round(stats.chi2_contingency(__import__("pandas").crosstab(cust.city, cust.grp))[1], 3))
compare("tenure days", cust[cust.grp == "free_delivery"].tenure, cust[cust.grp == "control"].tenure)

print("\nEFFECTS since launch (per assigned user)")
for m in ["any_night", "any_order", "night_orders", "day_orders", "all_orders", "gmv", "margin", "margin_after_refunds"]:
    compare(m, t[m], c[m])
compare_ratio("night AOV", "night_gmv", "night_orders")
compare_ratio("overall AOV", "gmv", "all_orders")
compare_ratio("margin per order", "margin", "all_orders")

print("\nWEEKLY night orders per assigned user (novelty check)")
weekly = con.execute("""
SELECT o.week, e.experiment_group AS grp, o.customer_id, count(*) AS n
FROM orders o JOIN read_csv_auto('data/experiment_assignment.csv') e USING (customer_id)
WHERE o.since_launch AND o.is_night GROUP BY ALL
""").df()
for i, (week, w) in enumerate(weekly.groupby("week"), 1):
    vals = {}
    for name, g in (("free_delivery", t), ("control", c)):
        counts = w[w.grp == name].set_index("customer_id").n
        vals[name] = g.customer_id.map(counts).fillna(0)
    a, b = vals["free_delivery"], vals["control"]
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    d = a.mean() - b.mean()
    print(f"week {i} {str(week)[:10]} T={a.mean():.4f} C={b.mean():.4f} lift={100*d/b.mean():+.1f}% "
          f"diff CI=[{d-1.96*se:+.4f}, {d+1.96*se:+.4f}]")
