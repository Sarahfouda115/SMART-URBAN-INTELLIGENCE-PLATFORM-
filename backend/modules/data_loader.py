import pandas as pd
import os

# المسار بتاع الـ data folder
# __file__ = backend/modules/data_loader.py
# أول .. = backend/
# تاني .. = project root
# data = project_root/data/
DATA_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', '..', 'data')
)

def load_traffic():
    return pd.read_csv(os.path.join(DATA_PATH, 'traffic.csv'))

def load_air_quality():
    return pd.read_csv(os.path.join(DATA_PATH, 'air_quality.csv'))

def load_energy():
    return pd.read_csv(os.path.join(DATA_PATH, 'energy.csv'))

def load_complaints():
    return pd.read_csv(os.path.join(DATA_PATH, 'complaints.csv'))

def load_locations():
    return pd.read_csv(os.path.join(DATA_PATH, 'locations.csv'))

def load_sensors():
    return pd.read_csv(os.path.join(DATA_PATH, 'sensors_scd2.csv'))

def load_time():
    return pd.read_csv(os.path.join(DATA_PATH, 'time_dimension.csv'))

def load_weather():
    return pd.read_csv(os.path.join(DATA_PATH, 'weather.csv'))
