"""4-week night demand forecast."""
import numpy as np, pandas as pd
o = pd.read_parquet("data/orders_clean.parquet")
post = o[o.since_launch]
night = post[post.period=="night"]
# 4-week night forecast: recent weekday average (flat level), 80% band from residuals
daily = night.groupby(night.ts.dt.normalize()).size()
recent = daily.iloc[-28:]
dow = recent.groupby(recent.index.dayofweek).mean()
sd = (recent - dow.reindex(recent.index.dayofweek).to_numpy()).std()
fut = pd.date_range(daily.index.max()+pd.Timedelta(days=1), periods=28)
fc = pd.DataFrame({"date":fut, "forecast":dow.reindex(fut.dayofweek).to_numpy()})
fc["lo80"], fc["hi80"] = fc.forecast-1.28*sd, fc.forecast+1.28*sd

fc.to_csv("outputs/forecast.csv", index=False)
print("night orders per day", round(fc.forecast.mean()))
