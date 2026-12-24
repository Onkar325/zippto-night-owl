"""Margin build-up by city and hour band."""
import numpy as np, pandas as pd
o = pd.read_parquet("data/orders_clean.parquet")
post = o[o.since_launch]
band = o[o.since_launch].groupby(["city","hour_band"]).agg(orders=("cm","size"), gmv=("gmv","mean"),
   net_revenue=("net_revenue","mean"), rider=("rider_cost","mean"), packaging=("packaging","mean"),
   store=("store_cost","mean"), refund=("refund","mean"), cm=("cm","mean")).round(2).reset_index()
tot = post.groupby("period")[["gmv","discount","net_revenue","delivery_fee","rider_cost","packaging","store_cost","refund","cm"]].mean()

band.to_csv("outputs/unit_economics.csv", index=False)
print(band.to_string(index=False))
print(tot.round(2).T)
