import pandas as pd
from data_loader import load_complaints

def get_complaints_kpis():
    df = load_complaints()
    return {
        "total":       int(len(df)),
        "resolved":    int((df["current_status"] == "resolved").sum()),
        "open":        int((df["current_status"] == "open").sum()),
        "in_progress": int((df["current_status"] == "in_progress").sum()),
        "rejected":    int((df["current_status"] == "rejected").sum()),
    }

def get_status_distribution():
    df   = load_complaints()
    dist = df["current_status"].value_counts()
    return {
        "labels": [str(l) for l in dist.index],
        "values": [int(v) for v in dist.values],
    }

def get_type_distribution():
    df   = load_complaints()
    dist = df["complaint_type_id"].value_counts().sort_index()
    return {
        "labels": ["Type " + str(i) for i in dist.index],
        "values": [int(v) for v in dist.values],
    }
