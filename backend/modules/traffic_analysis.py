import pandas as pd
from data_loader import load_traffic, load_time, load_sensors, load_locations

def get_traffic_kpis():
    df = load_traffic()
    return {
        "avg_vehicle_count": round(float(df["vehicle_count"].mean()), 1),
        "max_vehicle_count": int(df["vehicle_count"].max()),
        "avg_congestion":    round(float(df["congestion_level"].mean()), 1),
        "max_congestion":    round(float(df["congestion_level"].max()), 1),
    }

def get_hourly_traffic():
    df     = load_traffic()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    hourly = merged.groupby("hour")["vehicle_count"].mean().round(1)
    return {
        "hours":  [int(h) for h in hourly.index],
        "values": [float(v) for v in hourly.values],
    }

def get_monthly_traffic():
    df     = load_traffic()
    time   = load_time()
    merged = df.merge(time, on="time_id")
    monthly = merged.groupby("month")["vehicle_count"].mean().round(1)
    return {
        "months": [int(m) for m in monthly.index],
        "values": [float(v) for v in monthly.values],
    }

def get_zone_congestion():
    df      = load_traffic()
    sensors = load_sensors()
    locs    = load_locations()
    merged  = df.merge(sensors[["sensor_id", "location_id"]], on="sensor_id")
    merged  = merged.merge(locs[["location_id", "zone_type"]], on="location_id")
    zone    = merged.groupby("zone_type")["congestion_level"].mean().round(1)
    return {
        "zones":  [str(z) for z in zone.index],
        "values": [float(v) for v in zone.values],
    }
