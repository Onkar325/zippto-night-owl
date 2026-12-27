import re, duckdb, pandas as pd, streamlit as st
import ask_ai

st.set_page_config("Zippto Night Owl", "🦉", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet("data/orders_clean.parquet")

o = load()
st.title("🦉 Zippto Night Owl")
f = st.sidebar
since = f.toggle("Since launch only (28 Sep)", True)
if since: o = o[o.since_launch]
for col, label in [("city","City"), ("hour_band","Hour band (IST)"), ("week","Week starting"), ("experiment_group","Experiment group")]:
    pick = f.multiselect(label, sorted(o[col].unique()), format_func=lambda v: str(v)[:10])
    if pick: o = o[o[col].isin(pick)]
if o.empty:
    st.warning("No orders match these filters."); st.stop()

n = o.groupby("customer_id").size()
kpi = [("Orders", f"{len(o):,}"), ("GMV (₹ lakh)", f"{o.gmv.sum()/1e5:,.1f}"), ("AOV (₹)", f"{o.gmv.mean():,.0f}"),
       ("Margin / order (₹)", f"{o.cm.mean():,.2f}"), ("Repeat rate", f"{(n>=2).mean():.1%}"), ("On-time", f"{o.on_time.mean():.1%}")]
for c, (label, value) in zip(st.columns(6), kpi):
    c.metric(label, value)
st.caption("Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost (spread per store-week). "
           "Repeat rate = customers with 2+ orders within the current selection.")

def summary(by):
    g = o.groupby(by).agg(orders=("cm","size"), gmv=("gmv","sum"), aov=("gmv","mean"), margin_per_order=("cm","mean"),
                          total_margin=("cm","sum"), on_time=("on_time","mean"))
    g["on_time"] *= 100
    return g.round(1)

t1, t2, t3, t4, t5, t6, t7, t8 = st.tabs(["Trends", "Drill-down", "Experiment", "Forecast", "Unit economics", "Data quality", "Ask the data", "Ask AI"])
with t1:
    for metric, title in [("orders","Orders per week"), ("margin_per_order","Margin per order (₹)")]:
        st.subheader(title)
        st.line_chart(o.groupby(["week", o.period])["cm"].agg("size" if metric=="orders" else "mean").unstack())
    st.subheader("Hour band × city: margin per order (₹)")
    st.dataframe(o.pivot_table(index="hour_band", columns="city", values="cm").round(2), width="stretch")
with t2:
    st.dataframe(summary("city"), width="stretch")
    city = st.selectbox("City → stores", sorted(o.city.unique()))
    sub = o[o.city==city]
    st.dataframe(summary("store_id").loc[sorted(sub.store_id.unique())], width="stretch")
    store = st.selectbox("Store → orders (latest 500)", sorted(sub.store_id.unique()))
    st.dataframe(sub[sub.store_id==store].nlargest(500,"ts")[["order_id","ts","gmv","discount","delivery_fee","rider_cost","store_cost","cm","on_time"]], hide_index=True)
with t3:
    st.info("Full since-launch experiment. The sidebar filters do not apply to this tab.")
    st.dataframe(pd.read_csv("outputs/experiment.csv").round(4), hide_index=True, width="stretch")
    w = pd.read_csv("outputs/weekly_lift.csv").rename(columns={"metric":"week"}).set_index("week")
    st.subheader("Night-order lift by week (%, with 95% CI): novelty wears off")
    st.line_chart(w[["lift_pct","lift_lo","lift_hi"]])
with t4:
    st.caption("Night orders per day, all cities: recent weekday average with an 80% band. Assumes no policy change.")
    st.line_chart(pd.read_csv("outputs/forecast.csv").set_index("date"))

with t5:
    st.caption("Per-order margin build-up since launch (all cities, ignores sidebar filters). Night store cost is spread over night orders.")
    p = load(); p = p[p.since_launch]
    cols = ["gmv","discount","delivery_fee","net_revenue","rider_cost","packaging","store_cost","cm"]
    ue = p.groupby("period")[cols].mean().T.round(2)
    st.dataframe(ue, width="stretch")
    st.bar_chart(ue.loc[["net_revenue","rider_cost","packaging","store_cost","cm"]])
    st.success("Are night orders margin-positive? No: " + f"{ue.loc['cm','night']:.2f} per order against {ue.loc['cm','day']:.2f} for day.")
    st.subheader("City × hour band")
    st.dataframe(pd.read_csv("outputs/unit_economics.csv"), hide_index=True, width="stretch")
with t6:
    st.caption("Every data issue found, rows affected, the fix and counts before and after.")
    st.dataframe(pd.read_csv("outputs/data_quality.csv").fillna(""), hide_index=True, width="stretch")
with t7:
    blocks = re.split(r"\n(?=## Q)", open("outputs/answers.md").read())[1:]
    st.subheader("The 12 questions, with the query behind each answer")
    pick = st.selectbox("Question", blocks, format_func=lambda b: b.splitlines()[0][3:])
    st.markdown(pick)
    st.subheader("Run your own SQL")
    st.caption("Read-only, on table `clean` (one row per delivered order). Columns: " + ", ".join(o.columns))
    q = st.text_area("SQL", "SELECT city, period, count(*) orders, round(avg(cm),2) margin FROM clean WHERE since_launch GROUP BY 1,2 ORDER BY 1,2")
    if st.button("Run"):
        if not re.match(r"^\s*(select|with)\b", q, re.I) or ";" in q.strip().rstrip(";"):
            st.error("Only a single SELECT query is allowed.")
        else:
            try:
                con = duckdb.connect(); con.register("src", load()); con.execute("CREATE TABLE clean AS SELECT * FROM src")
                con.execute("SET enable_external_access=false")
                st.dataframe(con.execute(f"SELECT * FROM ({q.strip().rstrip(';')}) LIMIT 1000").df(), width="stretch")
            except Exception as e:
                st.error(str(e))

with t8:
    st.caption("Ask a question in plain English. Groq writes the SQL, the app runs it read-only on the cleaned data, and the SQL is always shown so you can check it.")
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        key = None
    if not key:
        st.info("Add GROQ_API_KEY to the app's secrets to turn this on (see README).")
    else:
        st.session_state.setdefault("asked", 0)
        q = st.text_input("Question", "Which city loses the most money per night order?")
        if st.button("Ask") and q.strip():
            if st.session_state.asked >= 20:
                st.warning("Question limit reached for this session. Refresh the page to reset.")
            else:
                st.session_state.asked += 1
                try:
                    sql, res, text = ask_ai.ask(load(), q, key, st.secrets.get("GROQ_MODEL", "llama-3.3-70b-versatile"))
                    st.write(text); st.code(sql, language="sql"); st.dataframe(res, width="stretch")
                except Exception as e:
                    st.error(f"Could not answer that: {str(e)[:200]}")
        st.caption("AI answers can be wrong. Check the SQL before relying on a number.")
