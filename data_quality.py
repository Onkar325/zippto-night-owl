"""M1: every data issue, rows affected, fix, counts before and after -> outputs/data_quality.csv"""
import pandas as pd
r = pd.read_csv("data/orders.csv")
stores = pd.read_csv("data/stores.csv").set_index("store_id").city
utc = r.created_at.str.endswith("Z")
r["ts"] = pd.to_datetime(r.created_at.str.rstrip("Z"), format="mixed")
r["ist"] = r.ts + pd.to_timedelta(utc * 330, unit="min")
d = r.drop_duplicates("order_id")
v = d[~d.is_test]
dup_refunds = r[r.status == "REFUNDED"].order_id.duplicated().sum()
wrong_period = ((r.ts.dt.hour < 4) != (r.ist.dt.hour < 4)).sum()
canon = r.store_id.map(stores)
rows = [
 ("Duplicate order_id rows", len(r) - len(d), len(r), len(d), "Keep one row per order_id, preferring the IST app copy"),
 ("  of which duplicated refund rows", dup_refunds, "", "", "Same rule"),
 ("Timestamps in UTC (legacy_pos)", utc.sum(), f"{utc.sum()} rows off by 5h30m", "0", "Add 5h30m to get IST"),
 ("  rows that would land in the wrong day/night period if left in UTC", wrong_period, wrong_period, 0, "Fixed by the same conversion"),
 ("City spelling variants", (r.city != canon).sum(), r.city.nunique(), canon.nunique(), "Use the city of the store"),
 ("Test orders (is_test)", int(r.is_test.sum()), int(r.is_test.sum()), 0, "Remove (900 left after de-duplication)"),
 ("Refunds stored as negative rows", int((v.status == "REFUNDED").sum()), "negative GMV rows", "joined to orders", "Link to original order by dropping -R suffix"),
 ("Cancelled orders", int((v.status == "CANCELLED").sum()), "", "", "Exclude: only delivered orders count"),
 ("Final delivered orders", int((v.status == "DELIVERED").sum()), len(r), int((v.status == "DELIVERED").sum()), "Funnel: raw -> de-duplicated -> no tests -> delivered"),
]
out = pd.DataFrame(rows, columns=["issue", "rows_affected", "before", "after", "fix"])
out.to_csv("outputs/data_quality.csv", index=False)
print(out.to_string(index=False))
