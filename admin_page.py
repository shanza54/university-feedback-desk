import streamlit as st
from models import DEPARTMENTS, Staff, Student


def show(db):
    st.header("Administration")
    st.subheader("Accounts")
    st.table(db.rows("SELECT username,role,department FROM users ORDER BY role,username"))
    with st.form("new-account"):
        username = st.text_input("New username or student ID")
        role = st.selectbox("Account role", ["student", "staff", "admin"])
        department = st.selectbox("Home department", DEPARTMENTS)
        password = st.text_input("Initial password", type="password")
        if st.form_submit_button("Create account"):
            person = Student(username.strip(), department) if role == "student" else Staff(username.strip(), department)
            db.add_user(person, role, password)
            st.session_state.notice = "Account created."
            st.rerun()
    st.subheader("Service categories")
    st.table([vars(c) for c in db.categories()])
    with st.form("category-editor"):
        name = st.text_input("Category name").strip()
        keywords = st.text_input("Keywords separated by spaces").strip().lower()
        save = st.form_submit_button("Add or update keywords")
        delete = st.form_submit_button("Delete unused category")
        if save:
            if not name or not keywords:
                raise ValueError("Enter a category name and keywords.")
            with db.conn:
                db.conn.execute("""INSERT INTO categories VALUES(?,?) ON CONFLICT(name)
                    DO UPDATE SET keywords=excluded.keywords""", (name, keywords))
        if delete:
            used = db.rows("""SELECT id FROM history WHERE category=? UNION ALL
                SELECT id FROM complaints WHERE service=? OR category=? LIMIT 1""", (name, name, name))
            if used:
                raise ValueError("This category is linked to a submission or its history.")
            with db.conn:
                if not db.conn.execute("DELETE FROM categories WHERE name=?", (name,)).rowcount:
                    raise ValueError("Enter an existing category name.")
        if save or delete:
            st.session_state.notice = "Categories updated."
            st.rerun()
