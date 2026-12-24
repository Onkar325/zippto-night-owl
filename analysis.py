"""Run: python analysis.py  -> cleans data, answers the 12 questions, writes outputs/."""
import json, duckdb, pandas as pd

C = json.load(open("data/cost_sheet.json"))
db = duckdb.connect()
for t in ["orders", "customers", "stores", "experiment_assignment", "cost_rider_by_hour"]:
    db.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('data/{t}.csv', sample_size=-1, all_varchar={t=='orders'})")

# ---------- Cleaning ----------
db.execute("""
CREATE TABLE typed AS SELECT order_id, customer_id, store_id, rider_id, city AS raw_city, status, source_system,
  CASE WHEN created_at LIKE '%Z' THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts,
  gmv::DOUBLE gmv, discount::DOUBLE discount, delivery_fee::DOUBLE delivery_fee, promo_code,
  promised_minutes::DOUBLE promised_minutes, TRY_CAST(delivered_minutes AS DOUBLE) delivered_minutes,
  lower(is_test)='true' AS is_test FROM orders;
-- one row per order_id (refunds have their own id ending -R); prefer the app (IST) copy
CREATE TABLE dedup AS SELECT * FROM typed
  QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;
CREATE TABLE valid AS SELECT * FROM dedup WHERE NOT is_test;
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') order_id, -sum(gmv) refund FROM valid WHERE status='REFUNDED' GROUP BY 1;
""")
db.execute(f"""
CREATE TABLE base AS
SELECT v.order_id, v.customer_id, v.store_id, s.city, v.ts, v.gmv, v.discount, v.delivery_fee, v.promo_code,
  coalesce(r.refund,0) refund, (v.delivered_minutes<=v.promised_minutes)::INT on_time,
  CASE WHEN hour(v.ts)<4 THEN 'night' ELSE 'day' END period,
  CASE WHEN hour(v.ts)<4 THEN '00-04 night' WHEN hour(v.ts)<12 THEN '04-12 morning'
       WHEN hour(v.ts)<18 THEN '12-18 afternoon' ELSE '18-24 evening' END hour_band,
  date_trunc('week', v.ts)::DATE AS week, v.ts >= TIMESTAMP '2026-09-28' since_launch, e.experiment_group,
  {C['gross_margin_on_goods']}*(v.gmv-v.discount)+v.delivery_fee net_revenue,
  h.rider_cost_per_order rider_cost, {C['packaging_cost_per_order']}::DOUBLE packaging
FROM valid v JOIN stores s USING(store_id) LEFT JOIN refunds r USING(order_id)
LEFT JOIN experiment_assignment e USING(customer_id)
JOIN cost_rider_by_hour h ON h.hour=hour(v.ts)
WHERE v.status='DELIVERED';
-- night store cost: every night-enabled store, every night since launch, including empty ones
CREATE TABLE store_nights AS SELECT s.store_id, s.city, d::DATE d FROM stores s,
  generate_series(TIMESTAMP '2026-09-28', (SELECT date_trunc('day',max(ts)) FROM base), INTERVAL 1 DAY) g(d)
  WHERE s.night_enabled;
-- spread per store-week so empty nights stay in the total
CREATE TABLE clean AS
WITH cost AS (SELECT store_id, date_trunc('week',d)::DATE AS week, count(*)*{C['night_store_cost_per_store_per_night_inr']} cost FROM store_nights GROUP BY 1,2),
n AS (SELECT store_id, week, count(*) n FROM base WHERE period='night' AND since_launch GROUP BY 1,2)
SELECT b.*, CASE WHEN period='night' AND since_launch THEN cost/n ELSE 0 END store_cost,
  net_revenue-rider_cost-packaging-(CASE WHEN period='night' AND since_launch THEN cost/n ELSE 0 END) cm
FROM base b LEFT JOIN cost USING(store_id,week) LEFT JOIN n USING(store_id,week);
""")

# ---------- The 12 questions ----------
S = "FROM clean WHERE since_launch"
NSTORE = f"(SELECT count(*)*{C['night_store_cost_per_store_per_night_inr']} FROM store_nights)"
Q = [
("Delivered orders after cleaning", "SELECT count(*) orders FROM clean"),
("Net GMV by city since launch", f"SELECT city, round(sum(gmv-refund),2) net_gmv {S} GROUP BY 1 ORDER BY 2 DESC"),
("Night share of orders %", f"SELECT round(100*avg((period='night')::INT),2) pct {S}"),
("AOV (GMV)", f"SELECT period, round(avg(gmv),2) aov {S} GROUP BY 1 ORDER BY 1 DESC"),
("On-time %", f"SELECT period, round(100*avg(on_time),2) on_time_pct {S} GROUP BY 1 ORDER BY 1 DESC"),
("Contribution margin per order (INR)", f"""SELECT period, round((sum(net_revenue-rider_cost-packaging)
  - CASE WHEN period='night' THEN {NSTORE} ELSE 0 END)/count(*),2) cm_per_order {S} GROUP BY period ORDER BY 1 DESC"""),
("City with most negative night margin per order", f"""WITH o AS (SELECT city, sum(net_revenue-rider_cost-packaging) v, count(*) n {S} AND period='night' GROUP BY 1),
  s AS (SELECT city, count(*)*{C['night_store_cost_per_store_per_night_inr']} cost FROM store_nights GROUP BY 1)
  SELECT city, round((v-cost)/n,2) night_cm_per_order FROM o JOIN s USING(city) ORDER BY 2"""),
("Night repeat rate %", f"SELECT round(100*avg((n>=2)::INT),2) pct FROM (SELECT customer_id, count(*) n {S} AND period='night' GROUP BY 1)"),
("Refund rate %", f"SELECT period, round(100*sum(refund)/sum(gmv),3) refund_pct {S} GROUP BY 1 ORDER BY 1 DESC"),
("Duplicate rows removed", "SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) removed"),
("Raw rows stamped in UTC", "SELECT count(*) utc_rows FROM orders WHERE created_at LIKE '%Z'"),
("Night orders per assigned user, and lift", f"""WITH u AS (SELECT experiment_group g, count(*) users FROM experiment_assignment GROUP BY 1),
  o AS (SELECT experiment_group g, count(*) n {S} AND period='night' GROUP BY 1),
  r AS (SELECT g, users, n, n*1.0/users per_user FROM u JOIN o USING(g))
  SELECT g, users, n, round(per_user,4) per_user,
  round(100*(per_user/max(per_user) FILTER (WHERE g='control') OVER ()-1),2) lift_pct FROM r ORDER BY g"""),
]
md = ["# Answer table\nCleaning SQL is in `analysis.py`; queries run on the `clean` table it builds.\n"]
for i,(title,sql) in enumerate(Q,1):
    res = db.execute(sql).df()
    print(f"Q{i} {title}\n{res.to_string(index=False)}\n")
    md.append(f"## Q{i}. {title}\n```\n{res.to_string(index=False)}\n```\n```sql\n{sql}\n```\n")
open("outputs/answers.md","w").write("\n".join(md))
db.execute("COPY clean TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
