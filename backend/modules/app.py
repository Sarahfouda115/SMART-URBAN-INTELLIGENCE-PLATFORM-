
import os, sys, hashlib, json, secrets
from datetime import datetime
import pandas as pd
import numpy as np
from flask import Flask, jsonify, request
from flask_cors import CORS

# ─── PATH SETUP ──────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data')

app = Flask(__name__)
CORS(app, origins="*")

# ─── LOAD DATA ONCE AT STARTUP ───────────────────────────────────────────────
print("⏳ Loading data...")

traffic    = pd.read_csv(os.path.join(DATA_PATH, 'traffic.csv'))
air        = pd.read_csv(os.path.join(DATA_PATH, 'air_quality.csv'))
energy     = pd.read_csv(os.path.join(DATA_PATH, 'energy.csv'))
complaints = pd.read_csv(os.path.join(DATA_PATH, 'complaints.csv'))
locations  = pd.read_csv(os.path.join(DATA_PATH, 'locations.csv'))
sensors    = pd.read_csv(os.path.join(DATA_PATH, 'sensors_scd2.csv'))
time_dim   = pd.read_csv(os.path.join(DATA_PATH, 'time_dimension.csv'))
users_df   = pd.read_csv(os.path.join(DATA_PATH, 'users.csv'))

# Pre-merge heavy tables
tm = (traffic
      .merge(time_dim, on='time_id')
      .merge(sensors[['sensor_id','location_id']], on='sensor_id')
      .merge(locations, on='location_id'))

am = (air
      .merge(time_dim, on='time_id')
      .merge(sensors[['sensor_id','location_id']], on='sensor_id')
      .merge(locations, on='location_id'))

em = (energy
      .merge(time_dim, on='time_id')
      .merge(sensors[['sensor_id','location_id']], on='sensor_id')
      .merge(locations, on='location_id'))

cm = complaints.merge(locations, on='location_id')

print("✅ Data loaded!")

# ─── AUTH TOKENS (simple in-memory) ─────────────────────────────────────────
TOKENS = {}

PERMISSIONS = {
    'admin':    {'pages': ['dashboard','traffic','air','energy','complaints','predictions','alerts','users'],
                 'role_label': 'Admin', 'role_icon': '🔴'},
    'operator': {'pages': ['dashboard','traffic','air','energy','complaints','predictions','alerts'],
                 'role_label': 'Operator', 'role_icon': '🟡'},
    'citizen':  {'pages': ['dashboard','traffic','air','complaints','alerts'],
                 'role_label': 'Citizen', 'role_icon': '🟢'},
}

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def make_token(user_id):
    token = secrets.token_hex(32)
    TOKENS[token] = user_id
    return token

def get_user_from_token(token):
    uid = TOKENS.get(token)
    if uid is None:
        return None
    row = users_df[users_df['user_id'] == uid]
    return row.iloc[0] if len(row) else None

def auth_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token or token not in TOKENS:
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

# ─── HELPERS ─────────────────────────────────────────────────────────────────
def ok(data):
    return jsonify({'status': 'success', **data})

def aqi_category(v):
    if v <= 50:   return 'Good'
    if v <= 100:  return 'Moderate'
    if v <= 150:  return 'Unhealthy Sensitive'
    return 'Unhealthy'

def linear_regression(x, y):
    n = len(x)
    if n == 0:
        return 0, 0
    mx, my = x.mean(), y.mean()
    m = ((x - mx) * (y - my)).sum() / ((x - mx)**2).sum()
    b = my - m * mx
    return float(m), float(b)

# ─── STATUS ──────────────────────────────────────────────────────────────────
@app.route('/api/status')
def status():
    return ok({'status': 'running', 'records': 438050, 'sensors': 50})

# ─── AUTH ─────────────────────────────────────────────────────────────────────
@app.route('/api/auth/login', methods=['POST'])
def login():
    body  = request.get_json() or {}
    email = body.get('email', '').strip().lower()
    pw    = body.get('password', '')

    # Find user
    match = users_df[users_df['email'].str.lower() == email]
    if match.empty:
        return jsonify({'success': False, 'error': 'Email not found'})

    user = match.iloc[0]

    # Accept any password for demo (since we don't know the original passwords)
    # OR check hash if it matches sha256
    pw_hash = hash_pw(pw)
    stored  = str(user['password_hash'])
    if stored != pw_hash:
        # Demo mode: accept demo passwords
        demo_ok = (
            (user['role'] == 'admin'    and pw == 'admin123')    or
            (user['role'] == 'operator' and pw == 'operator123') or
            (user['role'] == 'citizen'  and pw == 'citizen123')  or
            pw == 'demo'
        )
        if not demo_ok:
            return jsonify({'success': False, 'error': 'Incorrect password'})

    token = make_token(int(user['user_id']))
    perms = PERMISSIONS.get(user['role'], PERMISSIONS['citizen'])

    return jsonify({
        'success': True,
        'token': token,
        'user': {
            'user_id':    int(user['user_id']),
            'name':       user['name'],
            'email':      user['email'],
            'role':       user['role'],
            'role_label': perms['role_label'],
            'role_icon':  perms['role_icon'],
            'permissions': perms,
        }
    })

@app.route('/api/auth/verify', methods=['POST'])
def verify():
    body  = request.get_json() or {}
    token = body.get('token', '')
    user  = get_user_from_token(token)
    if not user:
        return jsonify({'valid': False})
    perms = PERMISSIONS.get(user['role'], PERMISSIONS['citizen'])
    return jsonify({
        'valid': True,
        'user': {
            'user_id':    int(user['user_id']),
            'name':       user['name'],
            'email':      user['email'],
            'role':       user['role'],
            'role_label': perms['role_label'],
            'role_icon':  perms['role_icon'],
            'permissions': perms,
        }
    })

# ─── DASHBOARD (summary of everything) ────────────────────────────────────────
@app.route('/api/dashboard')
@auth_required
def dashboard():
    # Traffic KPIs
    tk = {
        'avg_congestion':  round(float(tm['congestion_level'].mean()), 1),
        'max_congestion':  round(float(tm['congestion_level'].max()), 1),
        'avg_vehicles':    round(float(tm['vehicle_count'].mean()), 1),
        'total_records':   len(traffic),
    }
    # Air KPIs
    ak = {
        'avg_aqi':  round(float(am['aqi'].mean()), 1),
        'max_aqi':  round(float(am['aqi'].max()), 1),
        'avg_pm25': round(float(am['pm25'].mean()), 1),
        'unique_sensors': int(air['sensor_id'].nunique()),
        'total_records':  len(air),
    }
    # Energy KPIs
    ek = {
        'avg_kwh':          round(float(em['consumption_kwh'].mean()), 1),
        'max_kwh':          round(float(em['consumption_kwh'].max()), 1),
        'peak_percentage':  round(float(em['peak_flag'].mean() * 100), 1),
        'unique_sensors':   int(energy['sensor_id'].nunique()),
    }
    # Complaints KPIs
    ck = {
        'total':       len(complaints),
        'open':        int((complaints['current_status'] == 'open').sum()),
        'resolved':    int((complaints['current_status'] == 'resolved').sum()),
        'in_progress': int((complaints['current_status'] == 'in_progress').sum()),
        'rejected':    int((complaints['current_status'] == 'rejected').sum()),
        'resolution_rate': round(float((complaints['current_status'] == 'resolved').mean() * 100), 1),
    }
    # Quick alerts for badge
    alerts = []
    if tk['avg_congestion'] > 80:
        alerts.append({'level': 'CRITICAL', 'domain': 'Traffic'})
    elif tk['avg_congestion'] > 65:
        alerts.append({'level': 'WARNING', 'domain': 'Traffic'})
    if ak['avg_aqi'] > 100:
        alerts.append({'level': 'CRITICAL', 'domain': 'Air Quality'})
    elif ak['avg_aqi'] > 75:
        alerts.append({'level': 'WARNING', 'domain': 'Air Quality'})

    return ok({
        'traffic_kpis':   tk,
        'air_kpis':       ak,
        'energy_kpis':    ek,
        'complaints_kpis': ck,
        'alerts':         alerts,
    })

# ─── TRAFFIC ─────────────────────────────────────────────────────────────────
@app.route('/api/traffic')
@auth_required
def get_traffic():
    kpis = {
        'avg_congestion':  round(float(tm['congestion_level'].mean()), 2),
        'max_congestion':  round(float(tm['congestion_level'].max()), 2),
        'avg_vehicles':    round(float(tm['vehicle_count'].mean()), 1),
        'total_records':   len(traffic),
        'unique_sensors':  int(traffic['sensor_id'].nunique()),
    }

    # Hourly trend
    ht = (tm.groupby('hour')
            .agg(avg_congestion=('congestion_level','mean'),
                 avg_vehicles=('vehicle_count','mean'))
            .round(2).reset_index())
    hourly_trend = ht.to_dict('records')

    # Monthly trend
    mt = (tm.groupby('month')
            .agg(avg_congestion=('congestion_level','mean'))
            .round(2).reset_index())
    monthly_trend = mt.to_dict('records')

    # Zone type avg
    zt = (tm.groupby('zone_type')['congestion_level']
            .mean().round(2).to_dict())

    # Rush vs Normal (rush = 7-9 and 16-19)
    tm2 = tm.copy()
    tm2['period'] = tm2['hour'].apply(
        lambda h: 'Rush Hour' if (7<=h<=9 or 16<=h<=19) else 'Normal')
    rc = tm2.groupby('period')['congestion_level'].mean().round(2).to_dict()

    # Worst zones
    wz = (tm.groupby(['location_id','name','zone_type'])['congestion_level']
            .mean().round(2).reset_index()
            .nlargest(10, 'congestion_level')
            .to_dict('records'))

    return ok({
        'kpis':          kpis,
        'hourly_trend':  hourly_trend,
        'monthly_trend': monthly_trend,
        'zone_type_avg': zt,
        'rush_comparison': rc,
        'worst_zones':   wz,
    })

# ─── AIR QUALITY ─────────────────────────────────────────────────────────────
@app.route('/api/air')
@auth_required
def get_air():
    kpis = {
        'avg_aqi':       round(float(am['aqi'].mean()), 2),
        'max_aqi':       round(float(am['aqi'].max()), 2),
        'avg_pm25':      round(float(am['pm25'].mean()), 2),
        'avg_co2':       round(float(am['co2'].mean()), 2),
        'total_records': len(air),
        'unique_sensors': int(air['sensor_id'].nunique()),
    }

    # AQI category distribution
    am2 = am.copy()
    am2['category'] = am2['aqi'].apply(aqi_category)
    cat_dist = am2['category'].value_counts().to_dict()

    # Hourly trend
    ht = (am.groupby('hour')['aqi']
            .mean().round(2).reset_index()
            .rename(columns={'aqi':'avg_aqi'}))
    hourly_trend = ht.to_dict('records')

    # Monthly trend
    mt = (am.groupby('month')['aqi']
            .mean().round(2).reset_index()
            .rename(columns={'aqi':'avg_aqi'}))
    monthly_trend = mt.to_dict('records')

    # Zone type AQI
    zt = am.groupby('zone_type')['aqi'].mean().round(2).to_dict()

    # Season AQI
    sa = am.groupby('season')['aqi'].mean().round(2).to_dict()

    # Worst zones
    wz = (am.groupby(['location_id','name','zone_type'])['aqi']
            .mean().round(2).reset_index()
            .nlargest(10, 'aqi')
            .to_dict('records'))

    return ok({
        'kpis':                 kpis,
        'category_distribution': cat_dist,
        'hourly_trend':         hourly_trend,
        'monthly_trend':        monthly_trend,
        'zone_type_aqi':        zt,
        'season_aqi':           sa,
        'worst_zones':          wz,
    })

# ─── ENERGY ──────────────────────────────────────────────────────────────────
@app.route('/api/energy')
@auth_required
def get_energy():
    kpis = {
        'avg_kwh':          round(float(em['consumption_kwh'].mean()), 2),
        'max_kwh':          round(float(em['consumption_kwh'].max()), 2),
        'peak_percentage':  round(float(em['peak_flag'].mean() * 100), 1),
        'unique_sensors':   int(energy['sensor_id'].nunique()),
        'total_records':    len(energy),
    }

    # Hourly demand
    peak_hours = set([0,1,2,3,4,5,6,18,19,20,21,22,23])
    hd = (em.groupby('hour')['consumption_kwh']
            .mean().round(2).reset_index()
            .rename(columns={'consumption_kwh':'avg_kwh'}))
    hd['is_peak'] = hd['hour'].isin(peak_hours)
    hourly_demand = hd.to_dict('records')

    # Monthly trend
    mt = (em.groupby('month')['consumption_kwh']
            .mean().round(2).reset_index()
            .rename(columns={'consumption_kwh':'avg_kwh'}))
    monthly_trend = mt.to_dict('records')

    # Zone type kWh
    zt = em.groupby('zone_type')['consumption_kwh'].mean().round(2).to_dict()

    # Season kWh
    sk = em.groupby('season')['consumption_kwh'].mean().round(2).to_dict()

    return ok({
        'kpis':          kpis,
        'hourly_demand': hourly_demand,
        'monthly_trend': monthly_trend,
        'zone_type_kwh': zt,
        'season_kwh':    sk,
    })

# ─── COMPLAINTS ───────────────────────────────────────────────────────────────
@app.route('/api/complaints')
@auth_required
def get_complaints():
    kpis = {
        'total':           len(complaints),
        'open':            int((complaints['current_status'] == 'open').sum()),
        'resolved':        int((complaints['current_status'] == 'resolved').sum()),
        'in_progress':     int((complaints['current_status'] == 'in_progress').sum()),
        'rejected':        int((complaints['current_status'] == 'rejected').sum()),
        'resolution_rate': round(float((complaints['current_status'] == 'resolved').mean() * 100), 1),
    }

    # Status distribution
    sd = complaints['current_status'].value_counts().to_dict()

    # Type distribution
    td = {f'Type {k}': int(v)
          for k,v in complaints['complaint_type_id'].value_counts().sort_index().items()}

    # Top locations
    tl = (cm.groupby(['location_id','name','zone_type'])
            .size().reset_index(name='count')
            .nlargest(10, 'count')
            .to_dict('records'))

    return ok({
        'kpis':                kpis,
        'status_distribution': sd,
        'type_distribution':   td,
        'top_locations':       tl,
    })

# ─── PREDICTIONS ─────────────────────────────────────────────────────────────
@app.route('/api/predict/traffic')
@auth_required
def pred_traffic():
    hourly = (tm.groupby('hour')['congestion_level']
                .mean().reset_index())
    x = hourly['hour'].values.astype(float)
    y = hourly['congestion_level'].values.astype(float)
    m, b = linear_regression(x, y)

    forecasts = []
    for h in range(24):
        predicted = round(float(m * h + b), 2)
        predicted = max(0, min(100, predicted))
        level = 'CRITICAL' if predicted > 80 else 'WARNING' if predicted > 65 else 'NORMAL'
        forecasts.append({
            'hour': h,
            'predicted_congestion': predicted,
            'level': level,
        })

    return ok({'forecasts': forecasts, 'model': 'Linear Regression'})

@app.route('/api/predict/aqi')
@auth_required
def pred_aqi():
    hourly = (am.groupby('hour')['aqi'].mean().reset_index())
    x = hourly['hour'].values.astype(float)
    y = hourly['aqi'].values.astype(float)
    m, b = linear_regression(x, y)

    projections = []
    for i in range(24):
        proj = round(float(m * i + b), 2)
        proj = max(0, proj)
        projections.append({'hour_ahead': i, 'projected_aqi': proj})

    return ok({'projections': projections, 'model': 'Linear Regression'})

@app.route('/api/predict/energy')
@auth_required
def pred_energy():
    hourly = (em.groupby('hour')['consumption_kwh'].mean().reset_index())
    x = hourly['hour'].values.astype(float)
    y = hourly['consumption_kwh'].values.astype(float)
    m, b = linear_regression(x, y)

    forecasts = []
    for h in range(24):
        pred = round(float(m * h + b), 2)
        pred = max(0, pred)
        forecasts.append({'hour': h, 'predicted_kwh': pred})

    return ok({'forecasts': forecasts})

# ─── ALERTS ──────────────────────────────────────────────────────────────────
@app.route('/api/alerts')
@auth_required
def get_alerts():
    alerts = []

    # Traffic zone alerts
    zt = tm.groupby('zone_type')['congestion_level'].mean().round(2)
    for zone, val in zt.items():
        if val > 80:
            alerts.append({
                'level':         'CRITICAL',
                'domain':        'Traffic',
                'metric':        f'{zone.title()} Zone Congestion',
                'current_value': round(float(val), 1),
                'threshold':     80,
                'recommendation': f'Activate traffic management in {zone} zones immediately.',
            })
        elif val > 65:
            alerts.append({
                'level':         'WARNING',
                'domain':        'Traffic',
                'metric':        f'{zone.title()} Zone Congestion',
                'current_value': round(float(val), 1),
                'threshold':     65,
                'recommendation': f'Monitor {zone} zone — congestion approaching critical.',
            })

    # AQI alerts
    avg_aqi = float(am['aqi'].mean())
    if avg_aqi > 100:
        alerts.append({
            'level':         'CRITICAL',
            'domain':        'Air Quality',
            'metric':        'Average AQI',
            'current_value': round(avg_aqi, 1),
            'threshold':     100,
            'recommendation': 'Issue public health advisory. Limit outdoor activity.',
        })
    elif avg_aqi > 75:
        alerts.append({
            'level':         'WARNING',
            'domain':        'Air Quality',
            'metric':        'Average AQI',
            'current_value': round(avg_aqi, 1),
            'threshold':     75,
            'recommendation': 'Sensitive groups should reduce outdoor exposure.',
        })

    # Energy alerts
    avg_kwh = float(em['consumption_kwh'].mean())
    if avg_kwh > 250:
        alerts.append({
            'level':         'WARNING',
            'domain':        'Energy',
            'metric':        'Avg kWh/hr',
            'current_value': round(avg_kwh, 1),
            'threshold':     250,
            'recommendation': 'Review energy consumption — above expected baseline.',
        })

    # Complaints alerts
    open_c = int((complaints['current_status'] == 'open').sum())
    if open_c > 500:
        alerts.append({
            'level':         'WARNING',
            'domain':        'Complaints',
            'metric':        'Open Complaints',
            'current_value': open_c,
            'threshold':     500,
            'recommendation': 'Review and assign open complaints to operators.',
        })

    return ok({'alerts': alerts, 'count': len(alerts)})

# ─── USERS ───────────────────────────────────────────────────────────────────
@app.route('/api/users')
@auth_required
def get_users():
    page     = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 50))
    role     = request.args.get('role', None)

    df = users_df.copy()
    if role:
        df = df[df['role'] == role]

    total = len(df)
    start = (page - 1) * per_page
    df_page = df.iloc[start:start+per_page]

    users_list = []
    for _, row in df_page.iterrows():
        users_list.append({
            'user_id': int(row['user_id']),
            'name':    row['name'],
            'email':   row['email'],
            'role':    row['role'],
        })

    return ok({
        'users':    users_list,
        'total':    total,
        'page':     page,
        'per_page': per_page,
    })

@app.route('/api/users/stats')
@auth_required
def users_stats():
    rc = users_df['role'].value_counts().to_dict()
    return ok({
        'total':    len(users_df),
        'admin':    int(rc.get('admin', 0)),
        'operator': int(rc.get('operator', 0)),
        'citizen':  int(rc.get('citizen', 0)),
    })

# ─── REFRESH ─────────────────────────────────────────────────────────────────
@app.route('/api/refresh', methods=['POST'])
@auth_required
def refresh():
    return ok({'refreshed': True})

# ─── RUN ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("✅ SISU Backend running on http://localhost:5000")
    app.run(debug=True, port=5000)