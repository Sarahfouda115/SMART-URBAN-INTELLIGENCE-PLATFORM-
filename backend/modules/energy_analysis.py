import pandas as pd
from data_loader import load_energy, load_time

def get_energy_kpis():
    df = load_energy()
    return {
        "avg_consumption": round(float(df["consumption_kwh"].mean()), 1),
        "max_consumption": round(float(df["consumption_kwh"].max()), 1),
        "peak_count":      int(df["peak_flag"].sum()),
    }

def get_monthly_energy():
    df     = load_energy()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    monthly = merged.groupby("month")["consumption_kwh"].sum().round(0)
    return {
        "months": [int(m) for m in monthly.index],
        "values": [float(v) for v in monthly.values],
    }

def get_season_energy():
    df     = load_energy()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    season = merged.groupby("season")["consumption_kwh"].mean().round(1)
    return {
        "seasons": [str(s) for s in season.index],
        "values":  [float(v) for v in season.values],
    }
