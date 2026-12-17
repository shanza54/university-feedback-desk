import pandas as pd
from models import OPEN


class ReportGenerator:
    def __init__(self, rows):
        self.data = pd.DataFrame(rows)

    def period(self, start, end, department="All", category="All"):
        data = self.data.copy()
        if department != "All":
            data = data[data.department == department]
        if category != "All":
            data = data[data.category.fillna("Unclassified") == category]
        created = pd.to_datetime(data.created)
        resolved = pd.to_datetime(data.resolved)
        received = data[created.dt.date.between(start, end)].copy()
        closed = data[resolved.dt.normalize().between(pd.Timestamp(start), pd.Timestamp(end))].copy()
        return received, closed

    def metrics(self, received, closed):
        duration = pd.to_datetime(closed.resolved) - pd.to_datetime(closed.created)
        return {
            "Received": len(received),
            "Resolved": int((received.status == "Resolved").sum()),
            "Unresolved": int(received.status.isin(OPEN).sum()),
            "Pending review": int((received.status == "Submitted").sum()),
            "Rejected": int((received.status == "Rejected").sum()),
            "Avg. days to resolve": round(duration.dt.total_seconds().mean() / 86400, 1) if len(closed) else "—",
        }
