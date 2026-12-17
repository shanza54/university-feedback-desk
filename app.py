import hmac
import sqlite3
from threading import Lock
import streamlit as st

import admin_page
import dashboard_page
import staff_page
import student_page
from database import Database
from sample_data import seed


@st.cache_resource
def seed_lock():
    return Lock()


def sign_in(db, username, password):
    if username in ("staff", "admin"):
        try:
            expected = st.secrets.get(username + "_password", "")
        except FileNotFoundError:
            return None
        if not expected or not hmac.compare_digest(password.encode(), expected.encode()):
            return None
        rows = db.rows("SELECT username, role, department FROM users WHERE username=? AND role=?", (username, username))
        return rows[0] if rows else None
    return db.login(username, password)


def main():
    st.set_page_config(page_title="University feedback desk", layout="wide")
    st.title("University feedback desk")
    db = Database()
    try:
        with seed_lock():
            seed(db)
        if "user" not in st.session_state:
            st.info("Shared fictional student account: 01-123456-001 / Student123. Please enter fictional information only.")
            with st.form("login"):
                username = st.text_input("Username or student ID")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign in"):
                    user = sign_in(db, username.strip(), password)
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    st.error("Check your username and password.")
            return
        user = st.session_state.user
        st.sidebar.write(f"{user['username']} · {user['role']}")
        if st.sidebar.button("Sign out"):
            st.session_state.clear()
            st.rerun()
        if "notice" in st.session_state:
            st.success(st.session_state.pop("notice"))
        if user["role"] == "student":
            student_page.show(db, user)
        else:
            options = ["Complaints", "Dashboard"]
            if user["role"] == "admin":
                options.append("Administration")
            page = st.sidebar.radio("Workspace", options)
            if page == "Complaints":
                staff_page.show(db, user)
            elif page == "Dashboard":
                dashboard_page.show(db)
            else:
                admin_page.show(db)
    except ValueError as error:
        st.error(str(error))
    except sqlite3.IntegrityError:
        st.error("This record already exists or is linked to another record.")
    finally:
        db.conn.close()


if __name__ == "__main__":
    main()
