import numpy as np
import pandas as pd
from data_loader import load_traffic, load_air_quality, load_time

def _linear_regression(x, y):
    n  = len(x)
    m  = (n * np.dot(x, y) - x.sum() * y.sum()) / (n * np.dot(x, x) - x.sum()**2)
    b  = (y.sum() - m * x.sum()) / n
    return float(m), float(b)

def predict_traffic(hours_ahead=7):
    df     = load_traffic()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    hourly = merged.groupby("hour")["vehicle_count"].mean().reset_index()

    x = hourly["hour"].values.astype(float)
    y = hourly["vehicle_count"].values.astype(float)
    m, b = _linear_regression(x, y)

    current_hour = pd.Timestamp.now().hour
    future_hours = [int((current_hour + i) % 24) for i in range(hours_ahead)]
    predictions  = [round(float(m * h + b), 1) for h in future_hours]
    return {"hours": future_hours, "predictions": predictions}

def predict_aqi(hours_ahead=7):
    df     = load_air_quality()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    hourly = merged.groupby("hour")["aqi"].mean().reset_index()

    x = hourly["hour"].values.astype(float)
    y = hourly["aqi"].values.astype(float)
    m, b = _linear_regression(x, y)

    current_hour = pd.Timestamp.now().hour
    future_hours = [int((current_hour + i) % 24) for i in range(hours_ahead)]
    predictions  = [round(float(m * h + b), 1) for h in future_hours]
    return {"hours": future_hours, "predictions": predictions}
