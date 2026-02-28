import streamlit as st
import cv2
import yaml
import sys
import os
import time
import psutil
import pandas as pd
import atexit
import base64
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# ───────────────────────────────────────────────
# Path setup
# ───────────────────────────────────────────────
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from utils.serial_handler   import SerialHandler
from utils.prediction       import FillLevelPredictor
from detection.detect       import WasteDetector
from utils.bin_manager      import BinManager, ALERT_WARN_THRESHOLD, ALERT_CRITICAL_THRESHOLD
from utils.analytics_engine import AnalyticsEngine
from utils.anomaly_detector import AnomalyDetector
from utils.route_optimizer  import RouteOptimizer
from utils.roi_calculator   import ROICalculator


# ───────────────────────────────────────────────
# Config
# ───────────────────────────────────────────────
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

config   = load_config()
csv_path = config['detection'].get('csv_log_path', 'logs/detections.csv')
csv_abs  = os.path.join(os.path.dirname(__file__), '..', csv_path)

st.set_page_config(
    page_title = "SmartBinX — Smart City Waste Intelligence",
    layout     = "wide",
    initial_sidebar_state = "collapsed",
)

# ───────────────────────────────────────────────
# Background image (Base64 injection)
# ───────────────────────────────────────────────
def _b64(path):
    try:
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode()
    except Exception:
        return ""

bg_path = r"C:\Users\Utkarsh Dubey\.gemini\antigravity\brain\118e98db-8bab-4f22-ad3b-48012f6f8830\smartbinx_bg_v3_1772211135731.png"
bg_b64  = _b64(bg_path)


# ───────────────────────────────────────────────
# Premium CSS  (do NOT modify – as requested)
# ───────────────────────────────────────────────
st.markdown(f"""so
<style>
#MainMenu, footer, header, .stDeployButton, [data-testid="stToolbar"] {{
    visibility: hidden !important;
}}
.stApp {{
    background: linear-gradient(rgba(2,6,23,0.55), rgba(10,15,40,0.65)),
                url("data:image/png;base64,{bg_b64}");
    background-size: cover;
    background-position: center top;
    background-attachment: fixed;
    color: #e2e8f0;
    font-family: 'Inter', sans-serif;
}}
.hero-container {{ text-align:center; padding:2.5rem 1rem 0.5rem; }}
.hero-title {{
    font-size: 4.5rem; font-weight: 900;
    background: linear-gradient(90deg,#38bdf8,#818cf8,#34d399,#2dd4bf);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    letter-spacing: -2px;
}}
.hero-subtitle {{
    font-size: 1.2rem; font-weight: 500; color: #94a3b8;
    text-transform: uppercase; letter-spacing: 4px;
}}
.section-title {{
    font-size:1.4rem; font-weight:700; margin-bottom:1rem; display:inline-block;
}}
.section-title::after {{
    content:""; display:block; width:55px; height:3px;
    background:linear-gradient(90deg,#38bdf8,transparent);
    margin-top:6px; border-radius:10px;
}}
.glass-container {{
    background: rgba(8,14,35,0.72);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border-radius:24px; padding:1.5rem 2rem;
    border:1px solid rgba(255,255,255,0.1);
    border-top:1px solid rgba(255,255,255,0.18);
    box-shadow:0 12px 48px rgba(0,0,0,0.6), inset 0 1px 0 rgba(255,255,255,0.06);
    margin-bottom:1rem;
}}
[data-testid="stMetric"] {{
    background: rgba(8,14,35,0.78);
    backdrop-filter: blur(18px); -webkit-backdrop-filter:blur(18px);
    border-radius:20px; padding:1.4rem;
    border:1px solid rgba(255,255,255,0.1);
    border-top:1px solid rgba(56,189,248,0.25);
    box-shadow:0 8px 36px rgba(0,0,0,0.55);
    text-align:center;
    transition:transform .3s,box-shadow .3s;
}}
[data-testid="stMetric"]:hover {{
    transform:translateY(-4px);
    box-shadow:0 14px 42px rgba(56,189,248,0.15);
    border-color:rgba(56,189,248,0.3);
}}
[data-testid="stMetricLabel"] {{
    justify-content:center; color:#94a3b8 !important;
    font-size:1rem !important; font-weight:600 !important;
    text-transform:uppercase; letter-spacing:1.5px;
}}
[data-testid="stMetricValue"] {{
    color:#f8fafc !important; font-size:2.8rem !important;
    font-weight:800 !important; justify-content:center;
    background:linear-gradient(180deg,#fff,#94a3b8);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}}
.status-badge {{
    padding:.5rem 1.4rem; border-radius:9999px;
    font-size:.85rem; font-weight:700; margin:.4rem;
    display:inline-block; backdrop-filter:blur(8px);
    text-transform:uppercase; letter-spacing:1px;
}}
.status-active {{
    background:rgba(16,185,129,0.15); color:#34d399;
    border:1px solid rgba(16,185,129,0.4);
    box-shadow:0 0 12px rgba(16,185,129,0.2);
}}
.status-error {{
    background:rgba(239,68,68,0.15); color:#f87171;
    border:1px solid rgba(239,68,68,0.4);
    box-shadow:0 0 12px rgba(239,68,68,0.2);
}}
.status-warn {{
    background:rgba(251,191,36,0.15); color:#fbbf24;
    border:1px solid rgba(251,191,36,0.4);
}}
.alert-banner {{
    padding:1rem 2rem; border-radius:16px; margin:.5rem 0;
    font-weight:700; font-size:1.05rem;
}}
.alert-warn     {{ background:rgba(251,191,36,0.15); border:1px solid #fbbf24; color:#fbbf24; }}
.alert-critical {{ background:rgba(239,68,68,0.2); border:1px solid #ef4444; color:#f87171;
                   animation:pulse 1.5s infinite; }}
@keyframes pulse {{
    0%,100% {{ opacity:1; }} 50% {{ opacity:.6; }}
}}
[data-testid="stImage"] {{
    border-radius:18px; border:1px solid rgba(56,189,248,0.3);
    box-shadow:0 0 28px rgba(56,189,248,0.12);
}}
.block-container {{ padding-top:.5rem; padding-bottom:2rem; max-width:97%; }}
div[data-testid="stTab"] {{ border-radius:12px; }}
[data-testid="stSidebar"] {{
    background: rgba(5,10,28,0.92) !important;
    backdrop-filter: blur(20px);
    border-right: 1px solid rgba(56,189,248,0.15);
}}
[data-testid="stTabsContent"] {{
    background: rgba(6,11,30,0.6);
    backdrop-filter: blur(12px);
    border-radius: 0 16px 16px 16px;
    padding: 1.2rem;
    border: 1px solid rgba(255,255,255,0.07);
}}
.stTabs [data-baseweb="tab-list"] {{
    background: rgba(5,10,28,0.7);
    border-radius: 14px 14px 0 0;
    padding: .3rem .5rem;
    gap: .3rem;
    backdrop-filter: blur(12px);
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent;
    color: #94a3b8;
    font-weight: 600;
    border-radius: 10px;
    padding: .45rem 1rem;
    transition: background .2s, color .2s;
}}
.stTabs [aria-selected="true"] {{
    background: rgba(56,189,248,0.18) !important;
    color: #38bdf8 !important;
    box-shadow: 0 0 12px rgba(56,189,248,0.2);
}}
</style>
""", unsafe_allow_html=True)


# ───────────────────────────────────────────────
# Hero
# ───────────────────────────────────────────────
st.markdown("""
<div class="hero-container">
  <div class="hero-title">SmartBinX</div>
  <div class="hero-subtitle">Smart City Waste Intelligence Platform</div>
</div>
<div style="height:3px;width:140px;margin:12px auto 28px;
     background:linear-gradient(90deg,transparent,#38bdf8,#34d399,transparent);
     border-radius:10px;"></div>
""", unsafe_allow_html=True)


# ───────────────────────────────────────────────
# Session State Init
# ───────────────────────────────────────────────
def _init_state():
    if 'serial_handler' not in st.session_state:
        st.session_state.serial_handler = SerialHandler(
            port      = config['hardware']['com_port'],
            baud_rate = config['hardware']['baud_rate'],
        )
        atexit.register(st.session_state.serial_handler.close)
    if 'predictor'        not in st.session_state:
        st.session_state.predictor        = FillLevelPredictor()
    if 'detector'         not in st.session_state:
        st.session_state.detector         = WasteDetector(config=config)
    if 'run'              not in st.session_state:
        st.session_state.run              = False
    if 'bin_manager'      not in st.session_state:
        st.session_state.bin_manager      = BinManager()
    if 'anomaly_detector' not in st.session_state:
        st.session_state.anomaly_detector = AnomalyDetector()
    if 'selected_bin'     not in st.session_state:
        st.session_state.selected_bin     = "BIN-001"
    if 'inference_ms'     not in st.session_state:
        st.session_state.inference_ms     = 0.0
    if 'fps'              not in st.session_state:
        st.session_state.fps              = 0.0
    if 'roi_params'       not in st.session_state:
        st.session_state.roi_params = {
            "num_bins":         5,
            "unit_cost_inr":    25_000,
            "maintenance_inr":  3_000,
            "trips_pa":         365,
            "cost_per_trip":    500,
        }

_init_state()
bm:  BinManager      = st.session_state.bin_manager
ad:  AnomalyDetector = st.session_state.anomaly_detector
analytics            = AnalyticsEngine()


# ───────────────────────────────────────────────
# Helpers – charts
# ───────────────────────────────────────────────
_TRANSPARENT = "rgba(0,0,0,0)"
_GRID        = "rgba(255,255,255,0.06)"

def _gauge(val, title="Fill Level"):
    color = "#34d399" if val < ALERT_WARN_THRESHOLD else (
            "#fbbf24" if val < ALERT_CRITICAL_THRESHOLD else "#ef4444")
    fig = go.Figure(go.Indicator(
        mode  = "gauge+number",
        value = val,
        title = {"text": title, "font": {"color": "#94a3b8", "size": 14}},
        number= {"suffix": "%", "font": {"color": "#f8fafc", "size": 46}},
        gauge = {
            "axis":        {"range": [0, 100], "visible": False},
            "bar":         {"color": color, "thickness": 0.75},
            "bgcolor":     "rgba(255,255,255,0.05)",
            "borderwidth": 0,
            "steps":       [{"range": [0, 100], "color": "rgba(0,0,0,0.15)"}],
        }
    ))
    fig.update_layout(
        paper_bgcolor=_TRANSPARENT, plot_bgcolor=_TRANSPARENT,
        font={"family": "Inter", "color": "#e2e8f0"},
        margin=dict(l=15, r=15, t=30, b=10), height=260,
    )
    return fig

def _linechart(df):
    colors = {'plastic':'#38bdf8','paper':'#fbbf24','metal':'#94a3b8','organic':'#10b981'}
    if df.empty:
        fig = go.Figure()
        fig.update_layout(paper_bgcolor=_TRANSPARENT, plot_bgcolor=_TRANSPARENT)
        return fig
    fig = px.line(df, x=df.index, y=df.columns, color_discrete_map=colors)
    fig.update_layout(
        paper_bgcolor=_TRANSPARENT, plot_bgcolor=_TRANSPARENT,
        font={"family":"Inter","color":"#e2e8f0"},
        xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor=_GRID),
        legend_title="Material", margin=dict(l=0,r=0,t=10,b=0),
        hovermode="x unified",
    )
    fig.update_traces(line=dict(width=3))
    return fig

def _bar_hourly(df):
    fig = px.bar(df, x="hour", y="count", color_discrete_sequence=["#38bdf8"])
    fig.update_layout(
        paper_bgcolor=_TRANSPARENT, plot_bgcolor=_TRANSPARENT,
        font={"family":"Inter","color":"#e2e8f0"},
        xaxis_title="Hour of Day", yaxis_title="Detections",
        margin=dict(l=0,r=0,t=10,b=0),
    )
    return fig


# ───────────────────────────────────────────────
# Count/timeseries helpers
# ───────────────────────────────────────────────
def _cumulative_counts() -> dict:
    counts = {"plastic":0,"paper":0,"metal":0,"organic":0}
    try:
        df = pd.read_csv(csv_abs)
        for val in df['detected_class'].value_counts().items():
            if val[0] in counts:
                counts[val[0]] = int(val[1])
    except Exception:
        pass
    return counts

def _timeseries() -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_abs)
        if df.empty: return pd.DataFrame()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        df['count'] = 1
        pivot = df.pivot_table(index='timestamp', columns='detected_class',
                               values='count', aggfunc='sum').fillna(0)
        pivot = pivot.cumsum()
        for c in ["plastic","paper","metal","organic"]:
            if c not in pivot.columns: pivot[c] = 0
        return pivot.tail(200)
    except Exception:
        return pd.DataFrame()


# ───────────────────────────────────────────────
# Status badge HTML
# ───────────────────────────────────────────────
def _badge(text, ok, css_class="status-active"):
    cls   = css_class if ok else "status-error"
    icon  = "🟢" if ok else "🔴"
    return f"<span class='status-badge {cls}'>{icon} {text}</span>"


# ───────────────────────────────────────────────
# Sidebar
# ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("<h2 style='color:white;text-align:center;'>⚙️ Controls</h2>",
                unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    if c1.button("▶ START", use_container_width=True):
        st.session_state.run = True
    if c2.button("⏹ STOP",  use_container_width=True):
        st.session_state.run = False

    st.markdown("---")
    st.markdown("<h3 style='color:white;'>🗑️ Active Bin</h3>", unsafe_allow_html=True)
    bin_labels  = bm.bin_labels()
    bin_ids     = bm.bin_ids()
    sel_label   = st.selectbox(
        "Select Bin", bin_labels,
        index=bin_ids.index(st.session_state.selected_bin),
        label_visibility="collapsed",
    )
    st.session_state.selected_bin = bin_ids[bin_labels.index(sel_label)]

    st.markdown("---")
    st.markdown("<h3 style='color:white;'>📊 Data</h3>", unsafe_allow_html=True)
    if os.path.exists(csv_abs):
        with open(csv_abs, "r") as f:
            csv_data = f.read()
        st.download_button("Download Logs", csv_data, "detections_log.csv",
                           "text/csv", use_container_width=True)
        if st.button("Clear Logs", use_container_width=True):
            import csv
            with open(csv_abs, 'w', newline='') as f:
                csv.writer(f).writerow(['timestamp','detected_class','confidence'])
            st.session_state.predictor.history = []
            st.rerun()


# ───────────────────────────────────────────────
# Global system status bar
# ───────────────────────────────────────────────
is_serial = (st.session_state.serial_handler.connection and
             st.session_state.serial_handler.connection.is_open)

active_bin_state = bm.get_bin(st.session_state.selected_bin)
fill_now         = active_bin_state.get("fill", 0)

# Alert banner if selected bin is critical/warning
if fill_now >= ALERT_CRITICAL_THRESHOLD:
    st.markdown(f"""
    <div class='alert-banner alert-critical'>
        🚨 CRITICAL ALERT — {st.session_state.selected_bin} ({active_bin_state.get('location', '')})
        is at <strong>{fill_now}%</strong> capacity! Immediate collection required.
    </div>""", unsafe_allow_html=True)
elif fill_now >= ALERT_WARN_THRESHOLD:
    st.markdown(f"""
    <div class='alert-banner alert-warn'>
        ⚠️ WARNING — {st.session_state.selected_bin} ({active_bin_state.get('location', '')})
        is at <strong>{fill_now}%</strong> capacity. Schedule collection soon.
    </div>""", unsafe_allow_html=True)

status_html = (
    _badge("Neural Net Loaded", True) +
    _badge("Camera Active", st.session_state.run) +
    _badge("Hardware Connected", is_serial) +
    f"&nbsp;&nbsp;<span style='color:#38bdf8;font-size:.95rem;'>Active: <strong>{st.session_state.selected_bin}</strong></span>"
)
st.markdown(f"<div style='text-align:center;margin-bottom:1.5rem;'>{status_html}</div>",
            unsafe_allow_html=True)


# ───────────────────────────────────────────────
# Tabs
# ───────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🎥 Live Monitor",
    "🗺️ Fleet Overview",
    "🌿 Eco Impact",
    "📈 Analytics",
    "💰 ROI",
    "🚛 Route Optimizer",
    "⚡ Edge Status",
])


# ═══════════════════════════════════════════════
# TAB 1 — Live Monitor
# ═══════════════════════════════════════════════
with tab1:
    left, right = st.columns([1.8, 1])

    with left:
        st.markdown("<div class='section-title'>Live Camera Feed</div>", unsafe_allow_html=True)
        frame_ph = st.empty()
        st.markdown("<div class='section-title' style='margin-top:2rem;'>Classification Timeline</div>",
                    unsafe_allow_html=True)
        chart_ph = st.empty()

    with right:
        st.markdown(f"<div class='section-title'>{st.session_state.selected_bin} — Metrics</div>",
                    unsafe_allow_html=True)
        counts_now = active_bin_state.get("counts", {})
        r1c1, r1c2 = st.columns(2)
        r2c1, r2c2 = st.columns(2)
        ph_plastic  = r1c1.empty()
        ph_paper    = r1c2.empty()
        ph_metal    = r2c1.empty()
        ph_organic  = r2c2.empty()

        ph_plastic.metric("Plastic",  counts_now.get("plastic",  0))
        ph_paper.metric("Paper",      counts_now.get("paper",    0))
        ph_metal.metric("Metal",      counts_now.get("metal",    0))
        ph_organic.metric("Organic",  counts_now.get("organic",  0))

        st.markdown("<div class='section-title' style='margin-top:1.5rem;'>Bin Fill Level</div>",
                    unsafe_allow_html=True)
        gauge_ph = st.empty()
        gauge_ph.plotly_chart(_gauge(fill_now), use_container_width=True)

        pred_ph = st.empty()

    perf_ph = st.empty()

    # ─ Main loop ────────────────────────────────
    if st.session_state.run:
        cap = cv2.VideoCapture(config['detection']['camera_index'])
        while st.session_state.run:
            t0  = time.time()
            ret, frame = cap.read()
            if not ret:
                st.error("Camera Error. Check camera index.")
                break

            proc_frame, live_counts = st.session_state.detector.process_frame(
                frame, st.session_state.serial_handler)
            inference_ms = (time.time() - t0) * 1000

            proc_rgb = cv2.cvtColor(proc_frame, cv2.COLOR_BGR2RGB)
            frame_ph.image(proc_rgb, use_container_width=True)

            fill_live = st.session_state.serial_handler.get_fill_level()
            st.session_state.predictor.add_reading(fill_live)

            # Update BinManager with live data
            bm.tick(st.session_state.selected_bin, live_counts, fill_live)

            # Anomaly detection
            active_state = bm.get_bin(st.session_state.selected_bin)
            ad.analyze(st.session_state.selected_bin,
                       active_state.get("counts", {}), fill_live)

            # Cumulative counts from CSV
            cumulative = _cumulative_counts()
            ph_plastic.metric("Plastic",  cumulative["plastic"])
            ph_paper.metric("Paper",      cumulative["paper"])
            ph_metal.metric("Metal",      cumulative["metal"])
            ph_organic.metric("Organic",  cumulative["organic"])

            gauge_ph.plotly_chart(_gauge(fill_live), use_container_width=True)

            df_ts = _timeseries()
            if not df_ts.empty:
                chart_ph.plotly_chart(_linechart(df_ts), use_container_width=True)

            pred_time, status_txt = st.session_state.predictor.predict_full_time()
            if pred_time:
                pred_ph.markdown(f"""
                <div class='glass-container' style='text-align:center;padding:.8rem;'>
                  <span style='color:#94a3b8;font-size:.85rem;text-transform:uppercase;'>Est. Full At</span><br>
                  <span style='color:#38bdf8;font-size:1.5rem;font-weight:800;'>
                    {pred_time.strftime('%H:%M:%S')}</span>
                </div>""", unsafe_allow_html=True)
            else:
                pred_ph.markdown(f"""
                <div class='glass-container' style='text-align:center;padding:.8rem;'>
                  <span style='color:#fbbf24;'>{status_txt}</span>
                </div>""", unsafe_allow_html=True)

            fps = 1.0 / max(time.time() - t0, 0.001)
            st.session_state.inference_ms = inference_ms
            st.session_state.fps          = fps
            perf_ph.markdown(f"""
            <div class='glass-container' style='text-align:center;padding:.7rem;max-width:500px;margin:0 auto;'>
              ⏱ INFERENCE: <strong style='color:#34d399;'>{inference_ms:.1f} ms</strong>
              &nbsp;&nbsp;⚡ FPS: <strong style='color:#38bdf8;'>{fps:.1f}</strong>
            </div>""", unsafe_allow_html=True)

            time.sleep(0.05)
        cap.release()
    else:
        frame_ph.info("Engine offline. Press ▶ START in the sidebar.")
        df_ts = _timeseries()
        if not df_ts.empty:
            chart_ph.plotly_chart(_linechart(df_ts), use_container_width=True)


# ═══════════════════════════════════════════════
# TAB 2 — Fleet Overview
# ═══════════════════════════════════════════════
with tab2:
    st.markdown("<div class='section-title'>Multi-Bin Fleet Status</div>", unsafe_allow_html=True)

    # Priority ranking
    all_bins   = bm.get_all_bins()
    ranked     = RouteOptimizer.collection_priority(all_bins)

    cols = st.columns(len(ranked))
    for i, b in enumerate(ranked):
        fill = b["fill"]
        if fill >= ALERT_CRITICAL_THRESHOLD:
            bar_color = "#ef4444"
            status_lbl = "🔴 CRITICAL"
        elif fill >= ALERT_WARN_THRESHOLD:
            bar_color = "#fbbf24"
            status_lbl = "🟡 WARNING"
        else:
            bar_color = "#34d399"
            status_lbl = "🟢 Normal"

        cols[i].markdown(f"""
        <div class='glass-container' style='text-align:center;'>
          <div style='font-size:.8rem;color:#94a3b8;margin-bottom:.2rem;'>#{i+1} Priority</div>
          <div style='font-weight:800;font-size:1.1rem;color:#38bdf8;'>{b['id']}</div>
          <div style='font-size:.8rem;color:#94a3b8;margin:.3rem 0;'>{b['location']}</div>
          <div style='font-size:2.2rem;font-weight:900;color:white;'>{fill:.0f}%</div>
          <div style='background:rgba(255,255,255,0.1);border-radius:99px;height:8px;margin:.5rem 0;'>
            <div style='width:{fill}%;background:{bar_color};height:100%;border-radius:99px;'></div>
          </div>
          <div style='font-size:.85rem;font-weight:700;color:{bar_color};'>{status_lbl}</div>
          <div style='font-size:.75rem;color:#64748b;margin-top:.3rem;'>
            Priority Score: {b['priority_score']}
          </div>
        </div>""", unsafe_allow_html=True)

    # Alert Log
    st.markdown("<div class='section-title' style='margin-top:1.5rem;'>Alert Log</div>",
                unsafe_allow_html=True)
    alerts = bm.get_alerts()
    if alerts:
        df_alerts = pd.DataFrame(alerts[::-1])
        st.dataframe(df_alerts, use_container_width=True, hide_index=True)
    else:
        st.info("No alerts triggered yet.")

    # Anomaly alerts
    st.markdown("<div class='section-title' style='margin-top:1rem;'>Anomaly Alerts</div>",
                unsafe_allow_html=True)
    anomalies = ad.get_alerts(limit=10)
    if anomalies:
        for a in reversed(anomalies):
            sev_color = "#ef4444" if a["severity"] == "critical" else "#fbbf24"
            st.markdown(f"""
            <div class='glass-container' style='padding:.7rem 1.2rem;border-left:3px solid {sev_color};'>
              <span style='color:{sev_color};font-weight:700;'>[{a['severity'].upper()}]</span>
              &nbsp;<span style='color:#e2e8f0;'>{a['detail']}</span>
              <span style='color:#64748b;float:right;font-size:.8rem;'>{a['time']} — {a['bin_id']}</span>
            </div>""", unsafe_allow_html=True)
    else:
        st.info("No anomalies detected.")


# ═══════════════════════════════════════════════
# TAB 3 — Environmental Impact
# ═══════════════════════════════════════════════
with tab3:
    st.markdown("<div class='section-title'>Environmental Impact Dashboard</div>",
                unsafe_allow_html=True)

    # Aggregate counts across all bins
    total_counts: dict[str, int] = {"plastic": 0, "paper": 0, "metal": 0, "organic": 0}
    for b in bm.get_all_bins():
        for cat, cnt in b.get("counts", {}).items():
            total_counts[cat] = total_counts.get(cat, 0) + int(cnt)

    impact = analytics.environmental_impact(total_counts)

    e1, e2, e3, e4 = st.columns(4)
    e1.metric("♻️ Material Recycled",    f"{impact['kg_recycled']} kg")
    e2.metric("🌿 CO₂ Saved",            f"{impact['co2_saved_kg']} kg")
    e3.metric("⚡ Energy Saved",          f"{impact['energy_saved_kwh']} kWh")
    e4.metric("📊 Recycling Efficiency",  f"{impact['recycling_efficiency']} %")

    st.markdown("---")
    st.markdown("<div class='section-title'>Category Breakdown</div>", unsafe_allow_html=True)
    if sum(total_counts.values()) > 0:
        fig_pie = px.pie(
            names  = list(total_counts.keys()),
            values = list(total_counts.values()),
            color  = list(total_counts.keys()),
            color_discrete_map = {
                "plastic": "#38bdf8", "paper": "#fbbf24",
                "metal":   "#94a3b8", "organic": "#10b981",
            },
            hole = 0.5,
        )
        fig_pie.update_layout(
            paper_bgcolor=_TRANSPARENT, plot_bgcolor=_TRANSPARENT,
            font={"family": "Inter", "color": "#e2e8f0"},
            margin=dict(l=0, r=0, t=10, b=0),
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.info("Start the system and run detections to see the breakdown.")


# ═══════════════════════════════════════════════
# TAB 4 — Waste Pattern Analytics
# ═══════════════════════════════════════════════
with tab4:
    st.markdown("<div class='section-title'>Waste Pattern Analytics</div>", unsafe_allow_html=True)

    a1, a2 = st.columns(2)
    a1.markdown(f"""
    <div class='glass-container' style='text-align:center;'>
      <div style='color:#94a3b8;font-size:.9rem;text-transform:uppercase;letter-spacing:1px;'>Peak Disposal Hour</div>
      <div style='font-size:2.5rem;font-weight:900;color:#38bdf8;'>{analytics.peak_disposal_hour(csv_abs)}</div>
    </div>""", unsafe_allow_html=True)
    a2.markdown(f"""
    <div class='glass-container' style='text-align:center;'>
      <div style='color:#94a3b8;font-size:.9rem;text-transform:uppercase;letter-spacing:1px;'>Most Common Waste</div>
      <div style='font-size:2.5rem;font-weight:900;color:#10b981;'>{analytics.most_common_waste(csv_abs)}</div>
    </div>""", unsafe_allow_html=True)

    st.markdown("<div class='section-title' style='margin-top:1.5rem;'>Hourly Detection Heatmap</div>",
                unsafe_allow_html=True)
    df_hourly = analytics.hourly_heatmap(csv_abs)
    st.plotly_chart(_bar_hourly(df_hourly), use_container_width=True)

    st.markdown("<div class='section-title'>Daily Waste Trend</div>", unsafe_allow_html=True)
    df_daily = analytics.daily_trend_summary(csv_abs)
    if not df_daily.empty:
        fig_daily = px.bar(
            df_daily, x="date",
            y=[c for c in ["plastic","paper","metal","organic"] if c in df_daily.columns],
            barmode="stack",
            color_discrete_map={"plastic":"#38bdf8","paper":"#fbbf24",
                                "metal":"#94a3b8","organic":"#10b981"},
        )
        fig_daily.update_layout(
            paper_bgcolor=_TRANSPARENT, plot_bgcolor=_TRANSPARENT,
            font={"family":"Inter","color":"#e2e8f0"},
            margin=dict(l=0,r=0,t=10,b=0),
        )
        st.plotly_chart(fig_daily, use_container_width=True)
    else:
        st.info("Insufficient historical data — run the system to populate logs.")


# ═══════════════════════════════════════════════
# TAB 5 — ROI Calculator
# ═══════════════════════════════════════════════
with tab5:
    st.markdown("<div class='section-title'>ROI & Cost Estimator</div>", unsafe_allow_html=True)

    sc1, sc2 = st.columns(2)
    with sc1:
        st.markdown("<div class='glass-container'>", unsafe_allow_html=True)
        num_bins      = st.slider("Number of SmartBinX Units", 1, 50, 5)
        unit_cost     = st.number_input("Cost per Unit (₹)", value=25000, step=1000)
        maintenance   = st.number_input("Annual Maintenance per Unit (₹)", value=3000, step=500)
        trips_pa      = st.number_input("Collection Trips per Bin per Year", value=365, step=10)
        cost_per_trip = st.number_input("Cost per Collection Trip (₹)", value=500, step=50)
        st.markdown("</div>", unsafe_allow_html=True)

    roi = ROICalculator(
        num_bins           = num_bins,
        unit_cost_inr      = unit_cost,
        maintenance_inr    = maintenance,
        collection_trips_pa= trips_pa,
        cost_per_trip_inr  = cost_per_trip,
    ).compute()

    with sc2:
        r1, r2 = st.columns(2)
        r1.metric("Total CAPEX",          f"₹{roi['capex_inr']:,}")
        r2.metric("Annual Savings",        f"₹{roi['total_annual_savings_inr']:,}")
        r3, r4 = st.columns(2)
        r3.metric("Payback Period",  f"{roi['payback_months']} mo")
        r4.metric("5-Year Net Benefit",    f"₹{roi['five_year_net_inr']:,}")
        r5, r6 = st.columns(2)
        r5.metric("Routing Savings/yr",    f"₹{roi['routing_saving_inr']:,}")
        r6.metric("5-Year ROI",            f"{roi['roi_pct']} %")


# ═══════════════════════════════════════════════
# TAB 6 — Route Optimizer
# ═══════════════════════════════════════════════
with tab6:
    st.markdown("<div class='section-title'>Collection Truck Route Optimization</div>",
                unsafe_allow_html=True)

    threshold = st.slider("Include bins above fill % threshold", 0, 100, 70, key="route_thresh")
    result    = RouteOptimizer.optimize(bm.get_all_bins(), fill_threshold=threshold)

    if result["route"]:
        st.markdown(f"""
        <div class='glass-container' style='text-align:center;'>
          <span style='color:#94a3b8;'>Optimised Distance:</span>
          <strong style='color:#38bdf8;font-size:1.3rem;'> {result['optimised_km']} km</strong>
          &nbsp;&nbsp;|&nbsp;&nbsp;
          <span style='color:#94a3b8;'>Saved vs Random:</span>
          <strong style='color:#34d399;font-size:1.3rem;'> {result['savings_km']} km</strong>
          &nbsp;&nbsp;|&nbsp;&nbsp;
          <span style='color:#94a3b8;'>Fuel Saved:</span>
          <strong style='color:#fbbf24;font-size:1.3rem;'> {result['savings_fuel_l']} L</strong>
          &nbsp;&nbsp;|&nbsp;&nbsp;
          <span style='color:#94a3b8;'>CO₂ Saved:</span>
          <strong style='color:#10b981;font-size:1.3rem;'> {result['savings_co2_kg']} kg</strong>
          &nbsp;&nbsp;|&nbsp;&nbsp;
          <span style='color:#94a3b8;'>Cost Saved:</span>
          <strong style='color:#a78bfa;font-size:1.3rem;'> ₹{result['savings_inr']}</strong>
        </div>""", unsafe_allow_html=True)

        st.markdown("<div class='section-title' style='margin-top:1.5rem;'>Recommended Stop Order</div>",
                    unsafe_allow_html=True)
        for i, b in enumerate(result["route"]):
            fill = b["fill"]
            st.markdown(f"""
            <div class='glass-container' style='padding:.7rem 1.4rem;display:flex;align-items:center;gap:1.2rem;'>
              <span style='font-size:1.8rem;font-weight:900;color:#38bdf8;'>#{i+1}</span>
              <div>
                <div style='font-weight:700;font-size:1.05rem;'>{b['id']} — {b['location']}</div>
                <div style='color:#94a3b8;font-size:.85rem;'>
                  Fill: <strong style='color:{"#ef4444" if fill>=ALERT_CRITICAL_THRESHOLD
                    else "#fbbf24" if fill>=ALERT_WARN_THRESHOLD else "#34d399"}'>{fill:.1f}%</strong>
                  &nbsp;|&nbsp; Lat: {b['lat']}, Lon: {b['lon']}
                </div>
              </div>
            </div>""", unsafe_allow_html=True)

        if result["skipped"]:
            st.markdown(f"<div style='color:#64748b;font-size:.9rem;margin-top:.5rem;'>"
                        f"Skipped (below threshold): "
                        f"{', '.join(b['id'] for b in result['skipped'])}</div>",
                        unsafe_allow_html=True)
    else:
        st.info(result.get("message", "No bins require collection at this threshold."))


# ═══════════════════════════════════════════════
# TAB 7 — Edge Deployment Status
# ═══════════════════════════════════════════════
with tab7:
    st.markdown("<div class='section-title'>Edge Deployment Readiness</div>", unsafe_allow_html=True)

    cpu_pct  = psutil.cpu_percent(interval=0.5)
    mem      = psutil.virtual_memory()
    mem_pct  = mem.percent
    mem_gb   = round(mem.used / 1e9, 2)
    lat_ms   = st.session_state.inference_ms
    fps_live = st.session_state.fps

    # Edge ready criteria
    edge_ready = cpu_pct < 80 and mem_pct < 80 and lat_ms < 300

    badge_html = (f"<span class='status-badge status-active'>✅ EDGE READY</span>"
                  if edge_ready else
                  f"<span class='status-badge status-error'>⚠️ NOT EDGE READY</span>")
    st.markdown(f"<div style='text-align:center;margin-bottom:1.5rem;'>{badge_html}</div>",
                unsafe_allow_html=True)

    e1, e2, e3, e4 = st.columns(4)
    e1.metric("🖥️ CPU Usage",      f"{cpu_pct:.1f} %")
    e2.metric("🧠 Memory Used",    f"{mem_pct:.1f} % ({mem_gb} GB)")
    e3.metric("⏱ Inference Latency", f"{lat_ms:.1f} ms")
    e4.metric("⚡ Pipeline FPS",    f"{fps_live:.1f}")

    st.markdown("<div class='section-title' style='margin-top:1.5rem;'>System Info</div>",
                unsafe_allow_html=True)
    st.markdown(f"""
    <div class='glass-container'>
      <table style='width:100%;border-collapse:collapse;'>
        <tr>
          <td style='padding:.4rem .8rem;color:#94a3b8;'>Total RAM</td>
          <td style='color:#e2e8f0;font-weight:600;'>{round(mem.total/1e9, 1)} GB</td>
          <td style='padding:.4rem .8rem;color:#94a3b8;'>Available RAM</td>
          <td style='color:#e2e8f0;font-weight:600;'>{round(mem.available/1e9, 1)} GB</td>
        </tr>
        <tr>
          <td style='padding:.4rem .8rem;color:#94a3b8;'>CPU Cores</td>
          <td style='color:#e2e8f0;font-weight:600;'>{psutil.cpu_count()}</td>
          <td style='padding:.4rem .8rem;color:#94a3b8;'>Platform</td>
          <td style='color:#e2e8f0;font-weight:600;'>{'Edge Ready' if edge_ready else 'Needs Optimisation'}</td>
        </tr>
      </table>
    </div>""", unsafe_allow_html=True)

    # Mini performance gauges
    st.markdown("<div class='section-title'>Resource Gauges</div>", unsafe_allow_html=True)
    g1, g2 = st.columns(2)
    g1.plotly_chart(_gauge(cpu_pct, "CPU Usage %"),    use_container_width=True)
    g2.plotly_chart(_gauge(mem_pct, "Memory Usage %"), use_container_width=True)