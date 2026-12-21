"""First look at the raw orders."""
import pandas as pd
o = pd.read_csv("data/orders.csv")
print(o.shape)
print("repeated order_id:", o.order_id.duplicated().sum())
print(o.city.value_counts())
print(o.source_system.value_counts())
print(o.status.value_counts())
print("test rows:", o.is_test.sum())
