from traffic_analysis import get_zone_congestion
from air_analysis import get_aqi_kpis

def get_alerts():
    alerts = []

    # Traffic alerts
    zones = get_zone_congestion()
    for zone, val in zip(zones["zones"], zones["values"]):
        if val > 80:
            alerts.append({
                "type":    "danger",
                "module":  "Traffic",
                "title":   f"HIGH CONGESTION — {zone.upper()}",
                "message": f"Congestion at {val}%",
            })
        elif val > 65:
            alerts.append({
                "type":    "warning",
                "module":  "Traffic",
                "title":   f"MODERATE CONGESTION — {zone.upper()}",
                "message": f"Congestion at {val}%",
            })

    # AQI alerts
    aqi = get_aqi_kpis()
    if aqi["avg_aqi"] > 100:
        alerts.append({
            "type":    "danger",
            "module":  "Air Quality",
            "title":   "UNHEALTHY AQI",
            "message": f"AQI at {aqi['avg_aqi']}",
        })
    elif aqi["avg_aqi"] > 75:
        alerts.append({
            "type":    "warning",
            "module":  "Air Quality",
            "title":   "MODERATE AQI",
            "message": f"AQI at {aqi['avg_aqi']}",
        })

    return alerts
