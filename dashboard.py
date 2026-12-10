"""Local-only Streamlit demo. Do not expose publicly without authentication."""
import os
import streamlit as st
from triage import tickets,metrics,review,ingest,CATEGORIES,evaluate
from reliability import suggest
st.set_page_config(page_title="FDE Support Operations",layout="wide")
st.title("Support Operations Lab")
st.caption("Synthetic demo only. Human review required. No automatic CRM actions.")
db=os.environ.get("FDE_DB","tickets.sqlite")
if st.button("Load synthetic sample"):
    st.write(ingest(db,"sample.csv"))
m=metrics(db)
a,b,c=st.columns(3)
a.metric("Tickets",m["total"]);b.metric("Pending",m["pending"]);c.metric("Reviewed",m["reviewed"])
st.write("Reviewed accuracy:",m["accuracy"] if m["accuracy"] is not None else "Not measured")
st.dataframe(tickets(db))
pending=[r for r in tickets(db) if r["review"] is None]
if pending:
    key=st.selectbox("Review ticket",[r["id"] for r in pending])
    row=next(r for r in pending if r["id"]==key)
    st.text(row["message"])
    st.write("Rule prediction:",row["prediction"])
    category=st.selectbox("Final category",CATEGORIES,key="category_"+key)
    if st.button("Record human review"):
        review(db,key,category);st.rerun()
st.subheader("Model comparison")
st.write("Synthetic baseline:",evaluate("evaluation.csv"))
message=st.text_area("Synthetic ticket for optional AI classification")
consent=st.checkbox("I authorize sending this synthetic text to the configured AI provider")
if st.button("Classify with AI",disabled=not consent or not message.strip()):
    try: st.write("Classification suggestion:",suggest(message))
    except Exception: st.error("AI request failed. Check model, credentials and connectivity.")
