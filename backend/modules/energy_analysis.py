import pandas as pd
from data_loader import load_energy, load_time

def get_energy_kpis():
    df = load_energy()
    return {
        "avg_consumption": round(df["consumption_kwh"].mean(), 1),
        "max_consumption": round(df["consumption_kwh"].max(), 1),
        "peak_count":      int(df["peak_flag"].sum()),
    }

def get_monthly_energy():
    df     = load_energy()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    monthly = merged.groupby("month")["consumption_kwh"].sum().round(0)
    return {"months": list(monthly.index), "values": list(monthly.values)}

def get_season_energy():
    df     = load_energy()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    season = merged.groupby("season")["consumption_kwh"].mean().round(1)
    return {"seasons": list(season.index), "values": list(season.values)}