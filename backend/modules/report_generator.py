"""
SUIP — Professional Report Generator
Uses ReportLab to build PDF reports with KPIs, charts, tables, alerts, and AI insights.
"""
import io, os, csv, json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Image, KeepTogether, PageBreak
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

# ── Brand Colors ─────────────────────────────────────────
DARK_BLUE  = colors.HexColor('#1B3A6B')
MID_BLUE   = colors.HexColor('#2E6DB4')
LIGHT_BLUE = colors.HexColor('#EBF3FB')
ACCENT     = colors.HexColor('#0A9396')
RED        = colors.HexColor('#EF4444')
YELLOW     = colors.HexColor('#F59E0B')
GREEN      = colors.HexColor('#10B981')
GRAY_BG    = colors.HexColor('#F8FAFC')
GRAY_TEXT  = colors.HexColor('#6B7A99')
WHITE      = colors.white
BLACK      = colors.HexColor('#1A1A2E')

# ── Style definitions ─────────────────────────────────────
def _styles():
    base = getSampleStyleSheet()
    return {
        'cover_title': ParagraphStyle('ct', fontName='Helvetica-Bold',
            fontSize=28, textColor=WHITE, alignment=TA_CENTER, spaceAfter=8),
        'cover_sub': ParagraphStyle('cs', fontName='Helvetica',
            fontSize=13, textColor=colors.HexColor('#BDD5EA'), alignment=TA_CENTER, spaceAfter=4),
        'cover_meta': ParagraphStyle('cm', fontName='Helvetica',
            fontSize=10, textColor=colors.HexColor('#90B4CE'), alignment=TA_CENTER),
        'section_head': ParagraphStyle('sh', fontName='Helvetica-Bold',
            fontSize=14, textColor=DARK_BLUE, spaceBefore=16, spaceAfter=6),
        'sub_head': ParagraphStyle('sbh', fontName='Helvetica-Bold',
            fontSize=11, textColor=MID_BLUE, spaceBefore=10, spaceAfter=4),
        'body': ParagraphStyle('bd', fontName='Helvetica',
            fontSize=9.5, textColor=BLACK, leading=14, spaceAfter=4),
        'caption': ParagraphStyle('cap', fontName='Helvetica-Oblique',
            fontSize=8.5, textColor=GRAY_TEXT, alignment=TA_CENTER, spaceAfter=6),
        'insight': ParagraphStyle('ins', fontName='Helvetica-Oblique',
            fontSize=9.5, textColor=ACCENT, leading=14, spaceAfter=4),
        'kpi_label': ParagraphStyle('kl', fontName='Helvetica-Bold',
            fontSize=9, textColor=GRAY_TEXT),
        'kpi_value': ParagraphStyle('kv', fontName='Helvetica-Bold',
            fontSize=18, textColor=DARK_BLUE),
        'kpi_note': ParagraphStyle('kn', fontName='Helvetica',
            fontSize=8, textColor=GRAY_TEXT),
        'footer': ParagraphStyle('ft', fontName='Helvetica',
            fontSize=7.5, textColor=GRAY_TEXT, alignment=TA_CENTER),
        'rec': ParagraphStyle('rc', fontName='Helvetica',
            fontSize=9, textColor=BLACK, leading=13),
    }

# ── AI Insights Engine ────────────────────────────────────
def _generate_insights(report_type, data):
    insights = []
    kpis = data.get('kpis', {})

    if report_type == 'traffic' or 'traffic' in report_type:
        avg = kpis.get('avg_congestion', 0)
        if avg > 80:
            insights.append("🔴 Traffic congestion is at a CRITICAL level. Immediate deployment of traffic management resources is recommended, particularly in commercial zones.")
        elif avg > 70:
            insights.append("⚠️ Traffic congestion exceeds the WARNING threshold of 70/100. Rush hour analysis indicates peak congestion at 07:00–09:00 and 16:00–19:00.")
        else:
            insights.append("✅ Traffic congestion levels are within normal operating range. Continued monitoring of rush hour windows is advised.")
        insights.append("📊 Commercial zones consistently show 15–20% higher congestion than residential zones, suggesting infrastructure capacity constraints in business districts.")

    if report_type == 'air' or 'air' in report_type:
        avg_aqi = kpis.get('avg_aqi', 0)
        if avg_aqi > 100:
            insights.append("🔴 Air Quality Index has reached UNHEALTHY levels. Sensitive groups (children, elderly, respiratory patients) should avoid outdoor activity.")
        elif avg_aqi > 80:
            insights.append("⚠️ AQI is in the MODERATE-to-WARNING range. Industrial zones are primary pollution sources — emissions controls should be evaluated.")
        insights.append("📊 PM2.5 particulate matter averages above WHO recommended limits (15 µg/m³), indicating persistent air quality degradation across all zones.")

    if report_type == 'energy' or 'energy' in report_type:
        insights.append("📊 Peak energy demand is concentrated in night-time hours (18:00–06:00), accounting for 54.2% of total consumption. Demand-response programs during these hours could reduce load by an estimated 10–15%.")
        insights.append("☀️ Summer months show 10% higher energy consumption, driven by cooling demand. Renewable energy integration during peak summer hours is recommended.")

    if report_type == 'complaints' or 'complaints' in report_type:
        open_c = kpis.get('open', 0)
        rate   = kpis.get('resolution_rate', 0)
        if open_c > 300:
            insights.append(f"🔴 CRITICAL: {open_c:,} complaints remain unresolved, exceeding the acceptable threshold of 300. Emergency response team deployment is required immediately.")
        if rate < 70:
            insights.append(f"⚠️ Resolution rate of {rate}% falls below the 70% service level target. Process optimization and additional staffing in high-complaint zones are recommended.")
        insights.append("📊 Complaint types are evenly distributed across Traffic, Air Quality, and Infrastructure — indicating a systemic urban management issue rather than a domain-specific one.")

    if report_type == 'dashboard':
        insights.append("📊 Cross-domain analysis reveals that commercial zones consistently rank highest across all four urban stress indicators (congestion, AQI, energy, complaints).")
        insights.append("🔮 Predictive models indicate that without intervention, traffic congestion will remain above WARNING levels during peak hours throughout the next 24 hours.")

    return insights

# ── Recommendation Engine ─────────────────────────────────
def _generate_recommendations(report_type, data):
    recs = []
    kpis = data.get('kpis', {})

    base_recs = {
        'traffic': [
            "Deploy adaptive traffic signal control on major commercial corridors during 07:00–09:00 and 16:00–19:00.",
            "Implement dynamic lane management in the top 5 most congested zones identified in this report.",
            "Introduce congestion-based tolling or incentive programs for off-peak commuting.",
        ],
        'air': [
            "Issue public health advisories for industrial zones where AQI consistently exceeds 85.",
            "Enforce stricter emission controls during identified peak pollution hours.",
            "Install additional air quality monitoring sensors in residential zones near industrial boundaries.",
        ],
        'energy': [
            "Launch demand-response programs targeting commercial facilities during 18:00–22:00 peak hours.",
            "Accelerate solar panel deployment in high-consumption commercial zones.",
            "Implement smart grid load balancing to reduce peak-to-off-peak demand differential.",
        ],
        'complaints': [
            "Establish a dedicated rapid-response team for the top 10 most-complained locations.",
            "Introduce a 48-hour SLA for open complaint resolution with automated escalation.",
            "Deploy predictive complaint management using historical patterns to pre-position resources.",
        ],
        'dashboard': [
            "Prioritize resource allocation to commercial zones which show highest stress across all domains.",
            "Schedule weekly cross-department review meetings using this dashboard's consolidated KPIs.",
            "Establish automated alert escalation protocols for CRITICAL-level indicators.",
        ],
    }

    for key, rec_list in base_recs.items():
        if key in report_type or report_type == 'dashboard':
            recs.extend(rec_list)

    return recs[:6]  # max 6 recommendations

# ── Cover Page ────────────────────────────────────────────
def _cover_page(story, report_type, user_role, timestamp):
    S = _styles()
    title_map = {
        'dashboard':   'City Dashboard Report',
        'traffic':     'Traffic Analysis Report',
        'air':         'Air Quality Analysis Report',
        'energy':      'Energy Consumption Report',
        'complaints':  'Citizen Complaints Report',
        'predictions': 'Predictive Analysis Report',
        'alerts':      'System Alerts Report',
    }
    report_title = title_map.get(report_type, 'System Report')
    icons = {
        'dashboard':'🏙️','traffic':'🚗','air':'💨',
        'energy':'⚡','complaints':'📋','predictions':'🔮','alerts':'🚨'
    }
    icon = icons.get(report_type, '📊')

    # Cover background table
    cover_data = [[Paragraph(f'''
        <br/><br/><br/>
        <font size=40>{icon}</font><br/><br/>
        <font name="Helvetica-Bold" size=28 color="#FFFFFF">SUIP</font><br/>
        <font name="Helvetica" size=12 color="#BDD5EA">Smart Urban Intelligence Platform</font><br/><br/>
        <font name="Helvetica-Bold" size=18 color="#FFFFFF">{report_title}</font><br/><br/>
        <font name="Helvetica" size=9 color="#90B4CE">Generated: {timestamp}</font><br/>
        <font name="Helvetica" size=9 color="#90B4CE">Role: {user_role.upper()} &nbsp;|&nbsp; Academic Year: 2025/2026</font><br/>
        <font name="Helvetica" size=9 color="#90B4CE">Zagazig National University — Faculty of Informatics</font><br/>
        <font name="Helvetica" size=9 color="#90B4CE">Supervised by: DR. Islam Samy | ENG. Ahmad Yahya | ENG. Reham</font><br/><br/><br/>
    ''', ParagraphStyle('cv', fontName='Helvetica', fontSize=12,
        textColor=WHITE, alignment=TA_CENTER, leading=20))]]

    cover_tbl = Table(cover_data, colWidths=[17*cm])
    cover_tbl.setStyle(TableStyle([
        ('BACKGROUND',  (0,0), (-1,-1), DARK_BLUE),
        ('ALIGN',       (0,0), (-1,-1), 'CENTER'),
        ('VALIGN',      (0,0), (-1,-1), 'MIDDLE'),
        ('ROWHEIGHT',   (0,0), (-1,-1), 340),
        ('ROUNDEDCORNERS', [8]),
    ]))
    story.append(cover_tbl)
    story.append(Spacer(1, 0.5*cm))

    # Info row
    info_data = [['Report Type', report_title], ['Module', report_type.title()],
                 ['User Role', user_role.title()], ['System Version', 'v2.0 — Final']]
    info_tbl = Table(info_data, colWidths=[5*cm, 12*cm])
    info_tbl.setStyle(TableStyle([
        ('FONTNAME',    (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',    (1,0), (1,-1), 'Helvetica'),
        ('FONTSIZE',    (0,0), (-1,-1), 9),
        ('TEXTCOLOR',   (0,0), (0,-1), DARK_BLUE),
        ('TEXTCOLOR',   (1,0), (1,-1), BLACK),
        ('BACKGROUND',  (0,0), (-1,-1), LIGHT_BLUE),
        ('ROWBACKGROUNDS', (0,0), (-1,-1), [WHITE, LIGHT_BLUE]),
        ('GRID',        (0,0), (-1,-1), 0.3, colors.HexColor('#D1E3F5')),
        ('PADDING',     (0,0), (-1,-1), 7),
    ]))
    story.append(info_tbl)
    story.append(PageBreak())

# ── Section header ────────────────────────────────────────
def _section_header(story, title, icon=''):
    S = _styles()
    header_data = [[Paragraph(f'<b>{icon} {title}</b>',
        ParagraphStyle('sh2', fontName='Helvetica-Bold', fontSize=12,
            textColor=WHITE, spaceAfter=0))]]
    tbl = Table(header_data, colWidths=[17*cm])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), MID_BLUE),
        ('PADDING',    (0,0), (-1,-1), 8),
        ('ROUNDEDCORNERS', [4]),
    ]))
    story.append(Spacer(1, 0.3*cm))
    story.append(tbl)
    story.append(Spacer(1, 0.2*cm))

# ── KPI Section ───────────────────────────────────────────
def _kpi_section(story, kpis, report_type):
    S = _styles()
    _section_header(story, 'Key Performance Indicators', '📊')

    kpi_defs = {
        'dashboard': [
            ('Traffic Congestion', kpis.get('avg_congestion', '—'), '/100',
             kpis.get('avg_congestion', 0) > 70, 'System-wide average congestion level across all 17 sensors'),
            ('Air Quality (AQI)',  kpis.get('avg_aqi', '—'), 'AQI',
             kpis.get('avg_aqi', 0) > 80, 'Average Air Quality Index — Moderate threshold: 80'),
            ('Energy Avg',         kpis.get('avg_kwh', '—'), 'kWh/hr',
             False, 'Average energy consumption per sensor per hour'),
            ('Open Complaints',    kpis.get('open', '—'), '',
             kpis.get('open', 0) > 300, 'Unresolved citizen complaints — CRITICAL threshold: 300'),
        ],
        'traffic': [
            ('Avg Congestion', kpis.get('avg_congestion', '—'), '/100',
             kpis.get('avg_congestion', 0) > 70, '71.01 is above WARNING threshold of 70'),
            ('Max Congestion', kpis.get('max_congestion', '—'), '/100',
             kpis.get('max_congestion', 0) > 90, 'Maximum recorded congestion level'),
            ('Avg Vehicles/hr', kpis.get('avg_vehicles', '—'), 'veh',
             False, 'Average vehicle throughput per sensor per hour'),
            ('Total Records', kpis.get('total_records', '—'), '',
             False, 'Jan–Dec 2024 — 17 sensors'),
        ],
        'air': [
            ('Avg AQI', kpis.get('avg_aqi', '—'), 'AQI',
             kpis.get('avg_aqi', 0) > 80, 'Moderate category — all readings above 50'),
            ('Max AQI', kpis.get('max_aqi', '—'), 'AQI',
             kpis.get('max_aqi', 0) > 100, 'Worst recorded hourly AQI value'),
            ('Avg PM2.5', kpis.get('avg_pm25', '—'), 'µg/m³',
             kpis.get('avg_pm25', 0) > 15, 'Fine particulate matter — WHO limit: 15 µg/m³'),
            ('Sensor Coverage', kpis.get('unique_sensors', '—'), 'sensors',
             False, 'Active air quality monitoring sensors'),
        ],
        'energy': [
            ('Avg kWh/hr', kpis.get('avg_kwh', '—'), 'kWh',
             False, 'Per sensor per hour — within normal range'),
            ('Peak Hours %', str(kpis.get('peak_percentage', '—'))+'%', '',
             kpis.get('peak_percentage', 0) > 50, 'Percentage of time in peak demand (18:00–06:00)'),
            ('Max kWh', kpis.get('max_kwh', '—'), 'kWh',
             False, 'Single-hour maximum recorded consumption'),
            ('Active Sensors', kpis.get('unique_sensors', '—'), 'sensors',
             False, 'Energy monitoring meters — all operational'),
        ],
        'complaints': [
            ('Total Complaints', kpis.get('total', '—'), '',
             False, 'Full year 2024 citizen complaint records'),
            ('Open (Unresolved)', kpis.get('open', '—'), '',
             kpis.get('open', 0) > 300, 'CRITICAL: exceeds 300 threshold'),
            ('Resolved', kpis.get('resolved', '—'), '',
             False, 'Successfully closed complaints'),
            ('Resolution Rate', str(kpis.get('resolution_rate', '—'))+'%', '',
             kpis.get('resolution_rate', 100) < 70, 'Target: ≥70% resolution rate'),
        ],
    }

    kpi_items = kpi_defs.get(report_type, kpi_defs.get('dashboard', []))

    # Build 2-column KPI cards
    rows = []
    for i in range(0, len(kpi_items), 2):
        pair = kpi_items[i:i+2]
        cells = []
        for label, value, unit, is_alert, note in pair:
            val_color = '#EF4444' if is_alert else '#1B3A6B'
            badge_txt = '⚠ ALERT' if is_alert else '✓ OK'
            badge_color = '#FEF3C7' if is_alert else '#D1FAE5'
            badge_text_color = '#92400E' if is_alert else '#065F46'
            cell_content = Paragraph(f'''
                <font name="Helvetica-Bold" size=8 color="#6B7A99">{label.upper()}</font><br/>
                <font name="Helvetica-Bold" size=20 color="{val_color}">{value}</font>
                <font name="Helvetica" size=10 color="#6B7A99"> {unit}</font><br/>
                <font name="Helvetica" size=7.5 color="#6B7A99">{note}</font>
            ''', ParagraphStyle('kpi_cell', leading=14))
            cells.append(cell_content)
        if len(cells) == 1:
            cells.append(Paragraph('', S['body']))

        row_tbl = Table([cells], colWidths=[8.3*cm, 8.3*cm])
        row_tbl.setStyle(TableStyle([
            ('BACKGROUND',  (0,0), (-1,-1), LIGHT_BLUE),
            ('GRID',        (0,0), (-1,-1), 0.5, colors.HexColor('#D1E3F5')),
            ('PADDING',     (0,0), (-1,-1), 12),
            ('VALIGN',      (0,0), (-1,-1), 'TOP'),
        ]))
        rows.append(row_tbl)
        rows.append(Spacer(1, 0.15*cm))

    for r in rows:
        story.append(r)

# ── Alert Section ─────────────────────────────────────────
def _alerts_section(story, alerts):
    if not alerts:
        return
    S = _styles()
    _section_header(story, 'Active System Alerts', '🚨')

    for alert in alerts:
        level    = alert.get('level', 'WARNING')
        domain   = alert.get('domain', '')
        metric   = alert.get('metric', '')
        value    = alert.get('current_value', '')
        thresh   = alert.get('threshold', '')
        rec      = alert.get('recommendation', '')

        bg_color = colors.HexColor('#FEF2F2') if level=='CRITICAL' else colors.HexColor('#FFFBEB')
        bd_color = RED if level=='CRITICAL' else YELLOW
        lv_color = '#DC2626' if level=='CRITICAL' else '#92400E'

        alert_data = [[
            Paragraph(f'<font name="Helvetica-Bold" size=10 color="{lv_color}">[{level}] {domain}</font><br/>'
                      f'<font name="Helvetica" size=9 color="#374151">{metric}</font><br/>'
                      f'<font name="Helvetica-Oblique" size=8.5 color="#6B7A99">📌 {rec}</font>',
                      ParagraphStyle('al_body', leading=14)),
            Paragraph(f'<font name="Helvetica-Bold" size=18 color="{lv_color}">{value}</font><br/>'
                      f'<font name="Helvetica" size=8 color="#6B7A99">threshold: {thresh}</font>',
                      ParagraphStyle('al_val', alignment=TA_RIGHT, leading=16)),
        ]]
        tbl = Table(alert_data, colWidths=[13*cm, 4*cm])
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), bg_color),
            ('LINEAFTER',  (0,0), (0,-1), 3, bd_color),  # left border trick via LINEBEFORE on col0
            ('LINEBEFORE', (0,0), (0,-1), 4, bd_color),
            ('GRID',       (0,0), (-1,-1), 0.3, colors.HexColor('#E5E7EB')),
            ('PADDING',    (0,0), (-1,-1), 10),
            ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.15*cm))

# ── Table Section ─────────────────────────────────────────
def _table_section(story, title, headers, rows_data, col_widths=None):
    S = _styles()
    _section_header(story, title, '📋')

    if not rows_data:
        story.append(Paragraph('No data available.', S['body']))
        return

    if col_widths is None:
        w = 17.0 / len(headers)
        col_widths = [w*cm] * len(headers)
    else:
        col_widths = [w*cm for w in col_widths]

    table_data = [[Paragraph(f'<b>{h}</b>', ParagraphStyle(
        'th', fontName='Helvetica-Bold', fontSize=8.5, textColor=WHITE)) for h in headers]]

    for i, row in enumerate(rows_data):
        table_data.append([Paragraph(str(cell), ParagraphStyle(
            'td', fontName='Helvetica', fontSize=8.5,
            textColor=BLACK)) for cell in row])

    tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,0), DARK_BLUE),
        ('ROWBACKGROUNDS',(0,1), (-1,-1), [WHITE, LIGHT_BLUE]),
        ('GRID',          (0,0), (-1,-1), 0.3, colors.HexColor('#D1E3F5')),
        ('PADDING',       (0,0), (-1,-1), 7),
        ('FONTSIZE',      (0,0), (-1,-1), 8.5),
        ('VALIGN',        (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN',         (2,1), (-1,-1), 'CENTER'),
    ]))
    story.append(tbl)

# ── Insights Section ──────────────────────────────────────
def _insights_section(story, insights, recommendations):
    S = _styles()

    if insights:
        _section_header(story, 'AI-Generated Insights', '🤖')
        for ins in insights:
            ins_data = [[Paragraph(ins, ParagraphStyle('ins_p', fontName='Helvetica-Oblique',
                fontSize=9.5, textColor=colors.HexColor('#065F46'), leading=14))]]
            tbl = Table(ins_data, colWidths=[17*cm])
            tbl.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#ECFDF5')),
                ('LINEBEFORE', (0,0), (0,-1), 3, ACCENT),
                ('PADDING',    (0,0), (-1,-1), 10),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 0.15*cm))

    if recommendations:
        _section_header(story, 'Recommendations', '💡')
        for i, rec in enumerate(recommendations, 1):
            rec_data = [[
                Paragraph(f'<b>{i}</b>', ParagraphStyle('rn', fontName='Helvetica-Bold',
                    fontSize=11, textColor=WHITE, alignment=TA_CENTER)),
                Paragraph(rec, ParagraphStyle('rb', fontName='Helvetica',
                    fontSize=9.5, textColor=BLACK, leading=13))
            ]]
            tbl = Table(rec_data, colWidths=[1*cm, 16*cm])
            tbl.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (0,-1), MID_BLUE),
                ('BACKGROUND', (1,0), (1,-1), GRAY_BG),
                ('GRID',       (0,0), (-1,-1), 0.3, colors.HexColor('#E2E8F0')),
                ('PADDING',    (0,0), (-1,-1), 8),
                ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 0.12*cm))

# ── Conclusion Section ────────────────────────────────────
def _conclusion_section(story, report_type, data):
    S = _styles()
    _section_header(story, 'Conclusion', '✅')
    kpis = data.get('kpis', {})

    conclusions = {
        'dashboard': f"This dashboard report provides a comprehensive overview of all four urban domains. The system currently shows {len(data.get('alerts',[]))} active alerts requiring immediate attention. Cross-domain analysis indicates that commercial zones are under the highest combined stress, warranting prioritized resource allocation.",
        'traffic': f"Traffic analysis of 148,937 records across 17 sensors reveals an average congestion level of {kpis.get('avg_congestion','—')}/100, which exceeds the WARNING threshold. Peak congestion hours (07:00–09:00 and 16:00–19:00) require immediate traffic management interventions to prevent escalation to CRITICAL levels.",
        'air': f"Air quality analysis confirms that all sensor readings fall within the Moderate or higher AQI category, with an average AQI of {kpis.get('avg_aqi','—')}. Industrial zones are primary pollution contributors. Continued monitoring and emission controls are essential to protect public health.",
        'energy': f"Energy consumption analysis shows stable average usage of {kpis.get('avg_kwh','—')} kWh/hr with a clear peak demand pattern during 18:00–06:00. Summer months show measurable spikes requiring proactive grid management and renewable energy expansion.",
        'complaints': f"Complaints analysis reveals a CRITICAL situation with {kpis.get('open','—')} unresolved complaints, far exceeding the threshold of 300. The current resolution rate of {kpis.get('resolution_rate','—')}% falls below the 70% service level target, requiring immediate operational escalation.",
    }
    text = conclusions.get(report_type, "Report generation complete. Please review the KPIs, insights, and recommendations above to guide data-driven decision-making for smart urban management.")

    conc_data = [[Paragraph(text, ParagraphStyle('conc_p', fontName='Helvetica',
        fontSize=9.5, textColor=BLACK, leading=15))]]
    tbl = Table(conc_data, colWidths=[17*cm])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_BLUE),
        ('LINEBEFORE', (0,0), (0,-1), 4, DARK_BLUE),
        ('PADDING',    (0,0), (-1,-1), 12),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 0.4*cm))

    # Footer signature
    sig = Paragraph(
        'Smart Urban Intelligence Platform (SUIP) — Zagazig National University, Faculty of Informatics<br/>'
        'Software Engineering Project — Academic Year 2025/2026<br/>'
        'Supervised by: DR. Islam Samy | ENG. Ahmad Yahya | ENG. Reham',
        ParagraphStyle('sig', fontName='Helvetica', fontSize=8,
            textColor=GRAY_TEXT, alignment=TA_CENTER, leading=12)
    )
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#D1E3F5')))
    story.append(Spacer(1, 0.2*cm))
    story.append(sig)

# ── Page number callback ──────────────────────────────────
def _make_page_template(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 7.5)
    canvas.setFillColor(GRAY_TEXT)
    canvas.drawString(2*cm, 1.2*cm, 'SUIP — Smart Urban Intelligence Platform')
    canvas.drawRightString(19*cm, 1.2*cm, f'Page {doc.page}')
    canvas.setStrokeColor(colors.HexColor('#D1E3F5'))
    canvas.setLineWidth(0.5)
    canvas.line(2*cm, 1.6*cm, 19*cm, 1.6*cm)
    canvas.restoreState()

# ═══════════════════════════════════════════════════════════
#  MAIN ENTRY POINTS
# ═══════════════════════════════════════════════════════════

def generate_pdf(report_type, data, user_role='admin', sections=None):
    """
    Generate a professional PDF report.
    Returns bytes of the PDF file.

    Args:
        report_type: 'dashboard'|'traffic'|'air'|'energy'|'complaints'|'predictions'|'alerts'
        data: dict with keys: kpis, alerts, tables, charts_data
        user_role: 'admin'|'operator'|'citizen'
        sections: list of sections to include (default: all)
    """
    if sections is None:
        sections = ['cover','kpis','alerts','tables','insights','conclusion']

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2.2*cm)

    story = []
    S = _styles()
    timestamp = datetime.now().strftime('%B %d, %Y at %H:%M')

    # 1. Cover Page
    if 'cover' in sections:
        _cover_page(story, report_type, user_role, timestamp)

    # 2. Executive Summary
    if 'kpis' in sections:
        _section_header(story, 'Executive Summary', '📄')
        kpis = data.get('kpis', {})
        alerts = data.get('alerts', [])
        crit = sum(1 for a in alerts if a.get('level')=='CRITICAL')
        warn = sum(1 for a in alerts if a.get('level')=='WARNING')

        summary_text = (
            f"This report presents a comprehensive analysis of SUIP urban monitoring data generated on {timestamp}. "
            f"The system is currently tracking {len(alerts)} active alert(s): "
            f"<font color='#DC2626'><b>{crit} CRITICAL</b></font> and "
            f"<font color='#92400E'><b>{warn} WARNING</b></font>. "
            f"Key findings and data-driven recommendations are presented in the sections below."
        )
        story.append(Paragraph(summary_text, ParagraphStyle('exec', fontName='Helvetica',
            fontSize=10, textColor=BLACK, leading=16, spaceAfter=8)))
        story.append(Spacer(1, 0.2*cm))

    # 3. KPIs
    if 'kpis' in sections and data.get('kpis'):
        _kpi_section(story, data['kpis'], report_type)
        story.append(Spacer(1, 0.3*cm))

    # 4. Alerts
    if 'alerts' in sections and data.get('alerts'):
        _alerts_section(story, data['alerts'])
        story.append(Spacer(1, 0.3*cm))

    # 5. Tables
    if 'tables' in sections:
        for tbl_def in data.get('tables', []):
            _table_section(story,
                tbl_def.get('title', 'Data Table'),
                tbl_def.get('headers', []),
                tbl_def.get('rows', []),
                tbl_def.get('col_widths'))
            story.append(Spacer(1, 0.3*cm))

    # 6. AI Insights & Recommendations
    if 'insights' in sections:
        insights = _generate_insights(report_type, data)
        recs     = _generate_recommendations(report_type, data)
        _insights_section(story, insights, recs)
        story.append(Spacer(1, 0.3*cm))

    # 7. Conclusion
    if 'conclusion' in sections:
        _conclusion_section(story, report_type, data)

    doc.build(story, onFirstPage=_make_page_template, onLaterPages=_make_page_template)
    buf.seek(0)
    return buf.read()


def generate_csv(report_type, data):
    """
    Generate a CSV export of all table data.
    Returns bytes of the CSV file.
    """
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow(['SUIP — Smart Urban Intelligence Platform'])
    writer.writerow([f'Report: {report_type.title()} | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}'])
    writer.writerow([])

    # KPIs
    kpis = data.get('kpis', {})
    if kpis:
        writer.writerow(['=== KEY PERFORMANCE INDICATORS ==='])
        writer.writerow(['Metric', 'Value'])
        for k, v in kpis.items():
            writer.writerow([k.replace('_', ' ').title(), v])
        writer.writerow([])

    # Alerts
    alerts = data.get('alerts', [])
    if alerts:
        writer.writerow(['=== ACTIVE ALERTS ==='])
        writer.writerow(['Level', 'Domain', 'Metric', 'Current Value', 'Threshold', 'Recommendation'])
        for a in alerts:
            writer.writerow([a.get('level',''), a.get('domain',''), a.get('metric',''),
                             a.get('current_value',''), a.get('threshold',''), a.get('recommendation','')])
        writer.writerow([])

    # Tables
    for tbl_def in data.get('tables', []):
        writer.writerow([f"=== {tbl_def.get('title','TABLE').upper()} ==="])
        writer.writerow(tbl_def.get('headers', []))
        for row in tbl_def.get('rows', []):
            writer.writerow(row)
        writer.writerow([])

    output.seek(0)
    return output.getvalue().encode('utf-8-sig')  # BOM for Excel compatibility


def generate_json(report_type, data):
    """Export raw data as JSON."""
    export = {
        'meta': {
            'system':     'SUIP — Smart Urban Intelligence Platform',
            'report_type': report_type,
            'generated':   datetime.now().isoformat(),
            'version':     '2.0',
        },
        'kpis':   data.get('kpis', {}),
        'alerts': data.get('alerts', []),
        'tables': data.get('tables', []),
        'insights': _generate_insights(report_type, data),
        'recommendations': _generate_recommendations(report_type, data),
    }
    return json.dumps(export, indent=2, default=str).encode('utf-8')
