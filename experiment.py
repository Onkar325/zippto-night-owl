"""Experiment readout. Run after analysis.py."""
import numpy as np, pandas as pd
from scipy import stats

o = pd.read_parquet("data/orders_clean.parquet")
a = pd.read_csv("data/experiment_assignment.csv").merge(pd.read_csv("data/customers.csv"), on="customer_id")
post, pre = o[o.since_launch], o[~o.since_launch]
night = post[post.period=="night"]

def per_user(df, col=None):
    g = df.groupby("customer_id")
    s = g.size() if col is None else g[col].sum()
    return a.customer_id.map(s).fillna(0).to_numpy()

t = (a.experiment_group=="free_delivery").to_numpy()
def compare(name, x):
    x1, x0 = x[t], x[~t]; d = x1.mean()-x0.mean()
    se = np.sqrt(x1.var(ddof=1)/len(x1)+x0.var(ddof=1)/len(x0))
    return dict(metric=name, control=x0.mean(), free=x1.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se, p=2*stats.norm.sf(abs(d/se)))

# AOV and margin per order are ratios: delta method, clustered by user
def ratio(name, df, col):
    y, n = per_user(df, col), per_user(df)
    est, var = [], []
    for m in (~t, t):
        r = y[m].sum()/n[m].sum(); e = y[m]-r*n[m]
        est.append(r); var.append(e.var(ddof=1)/m.sum()/n[m].mean()**2)
    d = est[1]-est[0]; se = np.sqrt(sum(var))
    return dict(metric=name, control=est[0], free=est[1], diff=d, lo=d-1.96*se, hi=d+1.96*se, p=2*stats.norm.sf(abs(d/se)))

var_cm = night.assign(v=night.net_revenue-night.rider_cost-night.packaging)
allv = post.assign(v=post.net_revenue-post.rider_cost-post.packaging)
res = pd.DataFrame([
  compare("conversion: any night order", (per_user(night)>0).astype(float)),
  compare("night orders per user", per_user(night)),
  compare("day orders per user", per_user(post[post.period=="day"])),
  compare("all orders per user", per_user(post)),
  ratio("night AOV", night, "gmv"),
  ratio("night variable margin per order", var_cm, "v"),
  compare("night variable margin per user", per_user(var_cm,"v")),
  compare("total variable margin per user", per_user(allv,"v")),
])
balance = pd.DataFrame([
  compare("pre-launch orders per user", per_user(pre)),
  compare("pre-launch GMV per user", per_user(pre,"gmv")),
])
share = a.groupby("experiment_group").size()
srm_p = stats.chisquare(share).pvalue
city_p = stats.chi2_contingency(pd.crosstab(a.city, a.experiment_group)).pvalue

weekly = []
for w, df in night.groupby("week"):
    r = compare(str(w)[:10], per_user(df)); r["lift_pct"] = 100*r["diff"]/r["control"]
    r["lift_lo"] = 100*r["lo"]/r["control"]; r["lift_hi"] = 100*r["hi"]/r["control"]
    weekly.append(r)
weekly = pd.DataFrame(weekly)[["metric","control","free","lift_pct","lift_lo","lift_hi"]]

for name, df in dict(experiment=res, balance=balance, weekly_lift=weekly).items():
    df.to_csv(f"outputs/{name}.csv", index=False)
    print(df.round(4).to_string(index=False))
print("sample ratio p", srm_p, "city mix p", city_p)
