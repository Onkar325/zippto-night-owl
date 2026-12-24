# Answer table
Cleaning SQL is in `analysis.py`; queries run on the `clean` table it builds.

## Q1. Delivered orders after cleaning
```
 orders
 316981
```
```sql
SELECT count(*) orders FROM clean
```

## Q2. Net GMV by city since launch
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM clean WHERE since_launch GROUP BY 1 ORDER BY 2 DESC
```

## Q3. Night share of orders %
```
  pct
16.89
```
```sql
SELECT round(100*avg((period='night')::INT),2) pct FROM clean WHERE since_launch
```

## Q4. AOV (GMV)
```
period    aov
 night 475.08
   day 575.30
```
```sql
SELECT period, round(avg(gmv),2) aov FROM clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC
```

## Q5. On-time %
```
period  on_time_pct
 night        80.31
   day        66.58
```
```sql
SELECT period, round(100*avg(on_time),2) on_time_pct FROM clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC
```

## Q6. Contribution margin per order (INR)
```
period  cm_per_order
 night        -21.52
   day         97.17
```
```sql
SELECT period, round((sum(net_revenue-rider_cost-packaging)
  - CASE WHEN period='night' THEN (SELECT count(*)*2300.0 FROM store_nights) ELSE 0 END)/count(*),2) cm_per_order FROM clean WHERE since_launch GROUP BY period ORDER BY 1 DESC
```

## Q7. City with most negative night margin per order
```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```
```sql
WITH o AS (SELECT city, sum(net_revenue-rider_cost-packaging) v, count(*) n FROM clean WHERE since_launch AND period='night' GROUP BY 1),
  s AS (SELECT city, count(*)*2300.0 cost FROM store_nights GROUP BY 1)
  SELECT city, round((v-cost)/n,2) night_cm_per_order FROM o JOIN s USING(city) ORDER BY 2
```

## Q8. Night repeat rate %
```
  pct
85.72
```
```sql
SELECT round(100*avg((n>=2)::INT),2) pct FROM (SELECT customer_id, count(*) n FROM clean WHERE since_launch AND period='night' GROUP BY 1)
```

## Q9. Refund rate %
```
period  refund_pct
 night       2.719
   day       1.810
```
```sql
SELECT period, round(100*sum(refund)/sum(gmv),3) refund_pct FROM clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC
```

## Q10. Duplicate rows removed
```
 removed
    3702
```
```sql
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) removed
```

## Q11. Raw rows stamped in UTC
```
 utc_rows
   102224
```
```sql
SELECT count(*) utc_rows FROM orders WHERE created_at LIKE '%Z'
```

## Q12. Night orders per assigned user, and lift
```
            g  users     n  per_user  lift_pct
      control  20902 13589    0.6501      0.00
free_delivery  21098 15754    0.7467     14.85
```
```sql
WITH u AS (SELECT experiment_group g, count(*) users FROM experiment_assignment GROUP BY 1),
  o AS (SELECT experiment_group g, count(*) n FROM clean WHERE since_launch AND period='night' GROUP BY 1),
  r AS (SELECT g, users, n, n*1.0/users per_user FROM u JOIN o USING(g))
  SELECT g, users, n, round(per_user,4) per_user,
  round(100*(per_user/max(per_user) FILTER (WHERE g='control') OVER ()-1),2) lift_pct FROM r ORDER BY g
```
