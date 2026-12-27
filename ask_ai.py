"""Ask-the-data chat: Groq writes SQL, DuckDB runs it read-only, Groq explains the result."""
import json, re, duckdb, requests, pandas as pd

URL = "https://api.groq.com/openai/v1/chat/completions"
SCHEMA = """Table clean: one row per delivered order (cleaned, IST). Columns:
order_id, customer_id, store_id, city (Bengaluru|Mumbai|Gurugram|Hyderabad), ts (IST timestamp),
gmv, discount, delivery_fee, promo_code, refund (positive INR refunded), on_time (1/0),
period ('night' = 00:00-04:00 IST, else 'day'), hour_band ('00-04 night','04-12 morning','12-18 afternoon','18-24 evening'),
week (Monday date), since_launch (true for orders on/after 2026-09-28), experiment_group ('free_delivery'|'control'|NULL),
net_revenue (22% of gmv-discount + delivery_fee), rider_cost, packaging, store_cost (night store cost per order),
cm (contribution margin per order, INR)."""

def chat(key, model, messages, max_tokens=500):
    r = requests.post(URL, headers={"Authorization": f"Bearer {key}"}, timeout=40,
                      json={"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def check_sql(sql):
    s = sql.strip().rstrip(";")
    if not re.match(r"^(select|with)\b", s, re.I) or ";" in s:
        raise ValueError("Only a single SELECT query is allowed.")
    if re.search(r"\b(read_\w*|copy|attach|install|load|pragma|export|create|drop|insert|update|delete)\b", s, re.I):
        raise ValueError("That query uses a keyword that is not allowed.")
    return s

def run_sql(df, sql):
    con = duckdb.connect()
    con.register("src", df); con.execute("CREATE TABLE clean AS SELECT * FROM src")
    con.execute("SET enable_external_access=false")
    return con.execute(f"SELECT * FROM ({check_sql(sql)}) LIMIT 200").df()

def ask(df, question, key, model="llama-3.3-70b-versatile"):
    sys = ("You write one DuckDB SQL SELECT query over table clean to answer the question. "
           "Return only JSON: {\"sql\": \"...\"}. No other text.\n" + SCHEMA)
    raw = chat(key, model, [{"role": "system", "content": sys}, {"role": "user", "content": question}])
    sql = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))["sql"]
    result = run_sql(df, sql)
    summary = chat(key, model, [
        {"role": "system", "content": "Answer the question in 2-3 sentences using only the result table. Give INR amounts as numbers. If the result is empty or does not answer the question, say so. Do not invent numbers."},
        {"role": "user", "content": f"Question: {question}\nSQL: {sql}\nResult:\n{result.head(30).to_string(index=False)}"}], 300)
    return sql, result, summary
