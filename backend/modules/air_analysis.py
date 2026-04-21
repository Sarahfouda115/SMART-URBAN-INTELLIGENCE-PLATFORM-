import pandas as pd
from data_loader import load_air_quality, load_time

def get_aqi_kpis():
    df = load_air_quality()
    return {
        "avg_aqi":  round(float(df["aqi"].mean()), 1),
        "max_aqi":  round(float(df["aqi"].max()), 1),
        "avg_pm25": round(float(df["pm25"].mean()), 1),
        "avg_co2":  round(float(df["co2"].mean()), 1),
    }

def get_hourly_aqi():
    df     = load_air_quality()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    hourly = merged.groupby("hour")["aqi"].mean().round(1)
    return {
        "hours":  [int(h) for h in hourly.index],
        "values": [float(v) for v in hourly.values],
    }

def get_monthly_aqi():
    df     = load_air_quality()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    monthly = merged.groupby("month")["aqi"].mean().round(1)
    return {
        "months": [int(m) for m in monthly.index],
        "values": [float(v) for v in monthly.values],
    }
