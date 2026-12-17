from datetime import date
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from analysis import TextAnalyzer
from reports import ReportGenerator


def chart(values, kind, title):
    if values.empty:
        return
    fig, ax = plt.subplots(figsize=(7, 3.5))
    values.plot(kind=kind, ax=ax)
    ax.set_title(title)
    ax.set_ylabel("")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def show(db):
    st.header("Service quality dashboard")
    rows = db.rows("SELECT * FROM complaints")
    if not rows:
        st.info("Reports appear after the first submission.")
        return
    report = ReportGenerator(rows)
    dates = [date.fromisoformat(r["created"][:10]) for r in rows]
    start = st.date_input("Start date", min(dates))
    end = st.date_input("End date", max(date.today(), max(dates)))
    department = st.selectbox("Department", ["All"] + sorted(set(report.data.department)))
    category = st.selectbox("Category", ["All"] + sorted(set(report.data.category.fillna("Unclassified"))))
    if end < start:
        st.warning("Choose an end date on or after the start date.")
        return
    received, closed = report.period(start, end, department, category)
    st.caption("Counts show submissions received in the period, including suggestions and feedback. Pending means Submitted. Unresolved includes Submitted, Under Review and In Progress.")
    for column, (name, value) in zip(st.columns(6), report.metrics(received, closed).items()):
        column.metric(name, value)
    st.caption("Resolution time uses cases resolved within the selected period.")
    chart(received.department.value_counts(), "barh", "Submissions by assigned department")
    chart(received.category.fillna("Unclassified").value_counts(), "barh", "Most reported service categories")
    chart(received.status.value_counts(), "pie", "Status of submissions")
    trend = pd.DataFrame({
        "Received": received.created.str[:7].value_counts(),
        "Resolved": closed.resolved.astype(str).str[:7].value_counts(),
    }).fillna(0).sort_index()
    if not trend.empty:
        fig, ax = plt.subplots()
        trend.plot(ax=ax, marker="o", title="Received and resolved by month")
        st.pyplot(fig)
        plt.close(fig)
    analyzer = TextAnalyzer()
    st.subheader("Frequent words in feedback")
    st.table(pd.DataFrame(analyzer.frequent(received.description), columns=["Word", "Occurrences"]))
    st.subheader("Recurring reported subjects")
    st.table(received.subject.value_counts().head(10).rename("Reports").reset_index())
    st.download_button("Export selected submissions", received.to_csv(index=False), "submissions.csv", "text/csv")
