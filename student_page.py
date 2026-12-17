import streamlit as st
from models import Complaint, TYPES


def show(db, user):
    st.header("Student portal")
    st.caption(f"{user['username']} · {user['department']}")
    with st.form("submission", clear_on_submit=False):
        kind = st.selectbox("Submission type", TYPES)
        subject = st.text_input("Subject")
        description = st.text_area("Description")
        service = st.selectbox("Related service (optional)", [""] + [c.name for c in db.categories()])
        if st.form_submit_button("Submit"):
            ref = db.submit(user["username"], Complaint(kind, subject, description, service))
            st.success(f"Submission saved. Reference number: {ref}")
    st.subheader("My submissions")
    search = st.text_input("Search my references or subjects").lower()
    rows = db.rows("SELECT * FROM complaints WHERE student=? ORDER BY id DESC", (user["username"],))
    for row in rows:
        if search in (row["ref"] + " " + row["subject"]).lower():
            with st.expander(f"{row['ref']} · {row['subject']} · {row['status']}"):
                st.text(row["description"])
                st.table(db.rows("SELECT time,status,comment FROM history WHERE complaint=? ORDER BY id", (row["id"],)))
