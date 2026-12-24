"""Ask the data: Gemini writes one SQL query, DuckDB runs it, the app shows both."""
import json
import urllib.request

import duckdb
import streamlit as st

MODEL = "gemini-3.1-flash-lite"

SCHEMA = """Table orders: one row per cleaned, delivered order.
Columns: order_id, customer_id, city (Bengaluru, Mumbai, Gurugram, Hyderabad), store_id,
ts_ist (timestamp, IST), week (Monday date), hour_band ('00-04 (night)', '06-12', '12-18', '18-24'),
experiment_group ('free_delivery', 'control'), gmv, refund (rupees), on_time (boolean),
margin (rupees, after rider, packaging and night store cost; refunds not deducted).
'Since launch' means ts_ist >= '2026-09-28'. Night means hour_band = '00-04 (night)'.
AOV is avg(gmv). Net GMV is sum(gmv - refund). Data runs from 2026-08-03 to 2026-11-22."""


def write_sql(question, key):
    prompt = (f"{SCHEMA}\n\nWrite one DuckDB SELECT query that answers the question. "
              f"Reply with SQL only, no explanation.\nQuestion: {question}")
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    text = reply["candidates"][0]["content"]["parts"][0]["text"]
    return text.replace("```sql", "").replace("```", "").strip()


def run_safely(sql, data):
    """The SQL comes from a model and a public user, so treat it as untrusted."""
    con = duckdb.connect()
    con.register("orders", data)
    con.execute("SET enable_external_access = false")   # no reading files or URLs
    con.execute("SET memory_limit = '500MB'")
    con.execute("SET lock_configuration = true")         # the query cannot undo these
    statements = con.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed.")
    return con.execute(sql).fetchmany(200), [column[0] for column in con.description]


def show_chat(data):
    st.subheader("Ask the data")
    st.caption("An AI model writes the SQL, so check the query before trusting the answer. "
               "Sidebar filters do not apply.")
    question = st.text_input("Question", placeholder="Night on-time % by city since launch", max_chars=300)
    if not st.button("Ask") or not question:
        return
    used = st.session_state.get("asked", 0)
    if used >= 10:
        st.warning("Limit of 10 questions per session reached.")
        return
    st.session_state["asked"] = used + 1
    try:
        sql = write_sql(question, st.secrets["GEMINI_API_KEY"])
        st.code(sql, language="sql")
        rows, columns = run_safely(sql, data)
        st.dataframe([dict(zip(columns, row)) for row in rows])
    except KeyError:
        st.error("The chat is not set up: no API key, or the model returned no answer.")
    except Exception as error:
        st.error(f"Could not answer that: {error}")
