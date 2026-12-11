import os, sqlite3
import streamlit as st
import lifecycle as lc
from triage import CATEGORIES
st.set_page_config(page_title="Support Operations")
st.title("Support Operations — local pilot")
db=os.environ.get("FDE_DB","tickets.sqlite")
st.caption("Single trusted operator. No public access or external notification delivery.")
with st.form("intake"):
    key=st.text_input("Ticket ID")
    message=st.text_area("Customer request")
    if st.form_submit_button("Submit ticket"):
        try: st.write(lc.intake(db,key,message))
        except (ValueError,sqlite3.IntegrityError) as e: st.error(str(e))
with lc.connect(db) as c:
    rows=[dict(r) for r in c.execute("SELECT * FROM cases ORDER BY created DESC")]
for row in rows:
    with st.expander(row["id"]+" — "+row["status"]):
        st.write(row["message"])
        st.write("Suggested category:",row["prediction"])
        if row["status"]=="pending":
            category=st.selectbox("Route to",CATEGORIES,index=CATEGORIES.index(row["prediction"]),key="cat"+row["id"])
            if st.button("Approve routing",key="approve"+row["id"]):
                lc.approve(db,row["id"],category); st.rerun()
        elif row["status"]=="routed":
            answer=st.text_area("Resolution",key="answer"+row["id"])
            if st.button("Resolve",key="resolve"+row["id"]):
                try: lc.resolve(db,row["id"],answer); st.rerun()
                except ValueError as e: st.error(str(e))
        else: st.write(row["resolution"])
st.subheader("Outcomes")
st.json(lc.summary(db))
st.subheader("Notification outbox — manual delivery")
with lc.connect(db) as c:
    st.dataframe([dict(r) for r in c.execute("SELECT * FROM notification_outbox")])
