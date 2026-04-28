"""
complaints_analysis.py  —  SUIP Complaints Module
===================================================
يقرأ الشكاوى من مصدرين:
  1. complaints_log.csv  → الشكاوى الجديدة التي أرسلها المواطنون عبر الواجهة
  2. complaints.csv      → البيانات الأصلية (تُدمج مع الجديدة)

الدوال متاحة لـ app.py مباشرة عبر الـ global complaints DataFrame.
"""

import os
import pandas as pd
from datetime import datetime

# ─── المسارات ──────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
DATA_DIR     = os.path.join(BASE_DIR, '..', 'data')
ORIGINAL_CSV = os.path.join(DATA_DIR, 'complaints.csv')
LOG_CSV      = os.path.join(DATA_DIR, 'complaints_log.csv')

# أعمدة ملف السجل الجديد
LOG_COLUMNS = [
    'complaint_id',
    'user_id',
    'location_id',
    'complaint_type_id',   # يُعيَّن تلقائياً من الـ type النصي
    'type',                # النص الأصلي: Inquiry / Complaint / Suggestion
    'description',
    'current_status',
    'timestamp',
]

# تحويل النوع النصي إلى رقم (يتوافق مع complaint_type_id في الـ CSV الأصلي)
TYPE_MAP = {
    'Complaint':   1,
    'Inquiry':     2,
    'Suggestion':  3,
    'General Inquiry': 2,
}


# ─── حفظ شكوى جديدة ────────────────────────────────────────────────────────────
def save_complaint(user_id: int, location_id: int, comp_type: str, description: str) -> dict:
    """
    تُستدعى من app.py عند POST /api/citizen/submit
    تحفظ الشكوى في complaints_log.csv وتُعيد dict الشكوى الجديدة.
    """
    # تحميل السجل الحالي أو إنشاء DataFrame فارغ
    if os.path.exists(LOG_CSV):
        log_df = pd.read_csv(LOG_CSV)
    else:
        log_df = pd.DataFrame(columns=LOG_COLUMNS)

    # توليد ID جديد (أكبر من الـ IDs الموجودة في كلا الملفين)
    try:
        orig_df  = pd.read_csv(ORIGINAL_CSV)
        max_orig = int(orig_df['complaint_id'].max()) if len(orig_df) else 0
    except Exception:
        max_orig = 0

    max_log = int(log_df['complaint_id'].max()) if len(log_df) else 0
    new_id  = max(max_orig, max_log) + 1

    new_entry = {
        'complaint_id':      new_id,
        'user_id':           user_id,
        'location_id':       location_id,
        'complaint_type_id': TYPE_MAP.get(comp_type, 2),
        'type':              comp_type,
        'description':       description,
        'current_status':    'open',
        'timestamp':         datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }

    # إضافة الصف وحفظه
    log_df = pd.concat([log_df, pd.DataFrame([new_entry])], ignore_index=True)
    os.makedirs(os.path.dirname(LOG_CSV), exist_ok=True)
    log_df.to_csv(LOG_CSV, index=False)

    return new_entry


# ─── تحديث حالة شكوى (للأدمن / الأوبريتور) ─────────────────────────────────────
def update_complaint_status(complaint_id: int, new_status: str) -> bool:
    """
    تُستدعى من app.py عند PATCH /api/complaints/<id>/status
    تبحث أولاً في complaints_log.csv ثم في complaints.csv.
    تُعيد True إذا نجح التحديث.
    """
    valid_statuses = {'open', 'in_progress', 'resolved', 'rejected'}
    if new_status not in valid_statuses:
        return False

    updated = False

    # --- محاولة التحديث في ملف السجل الجديد ---
    if os.path.exists(LOG_CSV):
        log_df = pd.read_csv(LOG_CSV)
        mask   = log_df['complaint_id'] == complaint_id
        if mask.any():
            log_df.loc[mask, 'current_status'] = new_status
            log_df.to_csv(LOG_CSV, index=False)
            updated = True

    # --- محاولة التحديث في الملف الأصلي ---
    if not updated and os.path.exists(ORIGINAL_CSV):
        orig_df = pd.read_csv(ORIGINAL_CSV)
        mask    = orig_df['complaint_id'] == complaint_id
        if mask.any():
            orig_df.loc[mask, 'current_status'] = new_status
            orig_df.to_csv(ORIGINAL_CSV, index=False)
            updated = True

    return updated


# ─── تحميل كل الشكاوى (مدمجة) ──────────────────────────────────────────────────
def load_complaints() -> pd.DataFrame:
    """
    تُحمِّل الشكاوى من الملف الأصلي + السجل الجديد وتدمجها.
    المُخرج: DataFrame موحّد يُستخدم في كل الحسابات.
    """
    frames = []

    # الملف الأصلي
    if os.path.exists(ORIGINAL_CSV):
        orig = pd.read_csv(ORIGINAL_CSV)
        if 'description' not in orig.columns:
            orig['description'] = ''
        if 'type' not in orig.columns:
            orig['type'] = 'Legacy'
        frames.append(orig)

    # ملف السجل الجديد
    if os.path.exists(LOG_CSV):
        log = pd.read_csv(LOG_CSV)
        frames.append(log)

    if not frames:
        # إذا لم يكن هناك بيانات على الإطلاق أعد DataFrame فارغاً
        return pd.DataFrame(columns=LOG_COLUMNS)

    combined = pd.concat(frames, ignore_index=True)
    # ضمان عدم التكرار بناءً على complaint_id
    combined = combined.drop_duplicates(subset=['complaint_id'], keep='last')
    return combined


# ─── KPIs ────────────────────────────────────────────────────────────────────────
def get_complaints_kpis() -> dict:
    df = load_complaints()
    return {
        'total':       len(df),
        'resolved':    int((df['current_status'] == 'resolved').sum()),
        'open':        int((df['current_status'] == 'open').sum()),
        'in_progress': int((df['current_status'] == 'in_progress').sum()),
        'rejected':    int((df['current_status'] == 'rejected').sum()),
        'resolution_rate': round(
            float((df['current_status'] == 'resolved').mean() * 100), 1
        ) if len(df) else 0,
    }


def get_status_distribution() -> dict:
    df   = load_complaints()
    dist = df['current_status'].value_counts()
    return {'labels': list(dist.index), 'values': list(dist.values)}


def get_type_distribution() -> dict:
    df   = load_complaints()
    dist = df['complaint_type_id'].value_counts().sort_index()
    return {
        'labels': ['Type ' + str(i) for i in dist.index],
        'values': list(dist.values),
    }


def get_all_complaints_for_admin(status_filter: str = None,
                                  location_filter: int = None,
                                  limit: int = 200) -> list:
    """
    تُعيد قائمة الشكاوى للأدمن مع خيار الفلترة.
    تُستدعى من app.py في endpoint /api/complaints/all
    """
    df = load_complaints()

    if status_filter:
        df = df[df['current_status'] == status_filter]

    if location_filter:
        df = df[df['location_id'] == location_filter]

    df = df.sort_values('complaint_id', ascending=False).head(limit)

    return df.fillna('').to_dict('records')
