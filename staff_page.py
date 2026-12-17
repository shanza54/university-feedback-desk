from datetime import date, datetime, timedelta
import streamlit as st
from analysis import TextAnalyzer
from models import DEPARTMENTS, STATUSES, OPEN


def show(db, user):
    st.header("Complaint management")
    rows = db.rows("SELECT * FROM complaints ORDER BY id DESC")
    categories = [c.name for c in db.categories()]
    query = st.text_input("Find reference, subject or student ID").lower()
    a, b, c = st.columns(3)
    department = a.selectbox("Department filter", ["All"] + DEPARTMENTS)
    status = b.selectbox("Status filter", ["All"] + STATUSES)
    category = c.selectbox("Category filter", ["All", "Unclassified"] + categories)
    start = st.date_input("Received from", value=None)
    end = st.date_input("Received through", value=None)
    overdue = st.checkbox("Only open submissions older than 14 days")
    matches = {}
    for row in rows:
        received = date.fromisoformat(row["created"][:10])
        if (start and received < start) or (end and received > end):
            continue
        if department not in ("All", row["department"]) or status not in ("All", row["status"]):
            continue
        if category not in ("All", row["category"] or "Unclassified"):
            continue
        old = row["status"] in OPEN and datetime.now() - datetime.fromisoformat(row["created"]) > timedelta(days=14)
        if overdue and not old:
            continue
        if query in " ".join([row["ref"], row["subject"], row["student"]]).lower():
            label = f"{row['ref']} · {row['subject']}" + (" · Overdue" if old else "")
            matches[label] = row
    if not matches:
        st.info("No matching submissions.")
        return
    row = matches[st.selectbox("Open a submission", list(matches))]
    st.table([{k: row[k] for k in ("student","kind","service","created","status","department","assignee","category")}])
    st.text(row["description"])
    analyzer = TextAnalyzer()
    suggested, words = analyzer.suggest(row["description"], db.categories())
    st.write("Suggested category", suggested or "No keyword match")
    st.write("Matched keywords", ", ".join(words) or "None")
    with st.expander("Similar complaints"):
        similar = []
        for other in rows:
            score = analyzer.similarity(row["description"], other["description"])
            if other["id"] != row["id"] and score > 0.3:
                similar.append({"reference": other["ref"], "subject": other["subject"], "similarity": round(score, 3)})
        st.write(sorted(similar, key=lambda item: item["similarity"], reverse=True) or "No similar complaints.")
    staff = [""] + [r["username"] for r in db.rows("SELECT username FROM users WHERE role!='student'")]
    choices = [""] + categories
    with st.form(f"edit-{row['id']}"):
        dest = st.selectbox("Assigned department", DEPARTMENTS, index=DEPARTMENTS.index(row["department"]))
        owner = st.selectbox("Responsible staff", staff, index=staff.index(row["assignee"] or ""))
        final = st.selectbox("Reviewed category", choices, index=choices.index(row["category"] or suggested))
        state = st.selectbox("Current status", STATUSES, index=STATUSES.index(row["status"]))
        note = st.text_area("Response to student")
        if st.form_submit_button("Save update"):
            db.update(row["id"], user["username"], state, note, dest, owner or None, final or None)
            st.session_state.notice = "Update saved."
            st.rerun()
    st.subheader("Action history")
    st.table(db.rows("SELECT time,author,status,comment,department,assignee,category FROM history WHERE complaint=? ORDER BY id", (row["id"],)))

