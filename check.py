"""Independent pandas recount of headline numbers, without the SQL."""
import pandas as pd
r = pd.read_csv("data/orders.csv")
u = r.created_at.str.endswith("Z")
r["ts"] = pd.to_datetime(r.created_at.str.rstrip("Z"), format="mixed") + pd.to_timedelta(u*330, unit="min")
d = r.drop_duplicates("order_id")
v = d[~d.is_test]
x = v[v.status=="DELIVERED"]
p = x[x.ts>="2026-09-28"]; night = p.ts.dt.hour<4
print("delivered", len(x), "| night share", round(100*night.mean(),2), "| AOV night", round(p[night].gmv.mean(),2))
print("dups", len(r)-len(d), "| utc", u.sum(), "| test", d.is_test.sum(), "| refunds", (v.status=="REFUNDED").sum(), "| cancelled", (v.status=="CANCELLED").sum())
# the two copies of a duplicated order must agree on the time once converted to IST
print("dup groups with different IST time:", (r.groupby("order_id").ts.nunique()>1).sum())
print("test rows raw", r.is_test.sum(), "| non-canonical city rows", (~r.city.isin(["Bengaluru","Mumbai","Gurugram","Hyderabad"])).sum())
