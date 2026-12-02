import streamlit as st
import sqlite3
import os
import base64
import uuid
import json
from datetime import datetime, timedelta
from io import BytesIO
import re

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ANSHIKA PARKING APP",
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Theme persistence via localStorage ───────────────────────────────────────
THEME_KEY = "anshika-parking-app-theme"

theme_js = f"""
<script>
(function() {{
    var saved = localStorage.getItem('{THEME_KEY}');
    if (!saved) {{
        saved = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }}
    window.initialTheme = saved;
    document.documentElement.setAttribute('data-theme', saved);
}})();
</script>
"""
st.components.v1.html(theme_js, height=0)

if "theme" not in st.session_state:
    st.session_state.theme = "dark"

# ── CSS ───────────────────────────────────────────────────────────────────────
def get_css(theme):
    if theme == "dark":
        bg = "#0D1B2A"
        card_bg = "#1A2B3C"
        sidebar_bg = "#0A1520"
        text = "#FFFFFF"
        muted = "#8FA0B0"
        border = "#2A3B4C"
        input_bg = "#1A2B3C"
        input_border = "#2A3B4C"
        input_text = "#FFFFFF"
    else:
        bg = "#F0F4F8"
        card_bg = "#FFFFFF"
        sidebar_bg = "#E2EAF4"
        text = "#0D1B2A"
        muted = "#5A6A7A"
        border = "#C8D8E8"
        input_bg = "#FFFFFF"
        input_border = "#C8D8E8"
        input_text = "#0D1B2A"

    return f"""
<style>
    /* Root variables */
    :root {{
        --bg: {bg};
        --card-bg: {card_bg};
        --sidebar-bg: {sidebar_bg};
        --text: {text};
        --muted: {muted};
        --border: {border};
        --green: #22C55E;
        --red: #EF4444;
        --accent: #3B82F6;
        --input-bg: {input_bg};
        --input-border: {input_border};
        --input-text: {input_text};
    }}

    /* Main app background */
    .stApp {{
        background-color: var(--bg) !important;
        color: var(--text) !important;
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: var(--sidebar-bg) !important;
    }}
    [data-testid="stSidebar"] * {{
        color: var(--text) !important;
    }}

    /* All text */
    .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
    .stApp label, .stApp span, .stApp div {{
        color: var(--text) !important;
    }}

    /* Metric cards */
    [data-testid="metric-container"] {{
        background-color: var(--card-bg) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 16px !important;
    }}
    [data-testid="metric-container"] [data-testid="stMetricValue"] {{
        color: var(--text) !important;
    }}
    [data-testid="metric-container"] [data-testid="stMetricLabel"] {{
        color: var(--muted) !important;
    }}

    /* Cards */
    .anshika-card {{
        background-color: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 20px;
        margin: 8px 0;
        color: var(--text);
    }}

    /* Buttons */
    .stButton > button {{
        background-color: var(--accent) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 10px 20px !important;
        font-weight: 600 !important;
        font-size: 15px !important;
        cursor: pointer !important;
        transition: opacity 0.2s !important;
    }}
    .stButton > button:hover {{
        opacity: 0.85 !important;
    }}

    .btn-green > button {{
        background-color: var(--green) !important;
    }}
    .btn-red > button {{
        background-color: var(--red) !important;
    }}

    /* Inputs */
    .stTextInput input, .stNumberInput input, .stSelectbox select,
    .stTextArea textarea {{
        background-color: var(--input-bg) !important;
        color: var(--input-text) !important;
        border: 1px solid var(--input-border) !important;
        border-radius: 8px !important;
    }}

    /* Selectbox */
    [data-testid="stSelectbox"] > div > div {{
        background-color: var(--input-bg) !important;
        color: var(--input-text) !important;
        border-color: var(--input-border) !important;
    }}

    /* Dataframe */
    [data-testid="stDataFrame"] {{
        background-color: var(--card-bg) !important;
        color: var(--text) !important;
    }}

    /* Header band */
    .anshika-header {{
        background: linear-gradient(135deg, #0D1B2A 0%, #1A3A5C 100%);
        border-bottom: 2px solid #3B82F6;
        padding: 16px 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        border-radius: 12px;
        margin-bottom: 20px;
    }}

    /* Status badges */
    .badge-green {{
        background-color: rgba(34,197,94,0.15);
        color: #22C55E;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }}
    .badge-red {{
        background-color: rgba(239,68,68,0.15);
        color: #EF4444;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }}

    /* Receipt */
    .receipt-box {{
        background-color: var(--card-bg);
        border: 2px solid var(--border);
        border-radius: 12px;
        padding: 24px;
        font-family: monospace;
        color: var(--text);
    }}

    /* Hide Streamlit branding */
    #MainMenu, footer, header {{visibility: hidden;}}

    /* Tabs */
    [data-testid="stTabs"] [data-baseweb="tab"] {{
        color: var(--muted) !important;
        font-weight: 600;
    }}
    [data-testid="stTabs"] [aria-selected="true"] {{
        color: var(--accent) !important;
        border-bottom-color: var(--accent) !important;
    }}

    /* Divider */
    hr {{
        border-color: var(--border) !important;
    }}

    /* Expander */
    [data-testid="stExpander"] {{
        background-color: var(--card-bg) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
    }}
    [data-testid="stExpander"] summary {{
        color: var(--text) !important;
    }}

    /* Radio */
    .stRadio label {{
        color: var(--text) !important;
    }}

    /* Checkbox */
    .stCheckbox label {{
        color: var(--text) !important;
    }}
</style>
"""

st.markdown(get_css(st.session_state.theme), unsafe_allow_html=True)

# ── Database ──────────────────────────────────────────────────────────────────
DB_PATH = "parking.db"
PHOTOS_DIR = "photos"
os.makedirs(PHOTOS_DIR, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id TEXT PRIMARY KEY,
            vehicle_number TEXT NOT NULL,
            entry_time TEXT NOT NULL,
            exit_time TEXT,
            entry_photo TEXT,
            exit_photo TEXT,
            duration_minutes INTEGER,
            charges REAL DEFAULT 0,
            payment_mode TEXT,
            payment_status TEXT DEFAULT 'pending',
            status TEXT DEFAULT 'parked',
            receipt_number TEXT,
            notes TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_vehicle_number ON vehicles(vehicle_number);
        CREATE INDEX IF NOT EXISTS idx_status ON vehicles(status);
        CREATE INDEX IF NOT EXISTS idx_entry_time ON vehicles(entry_time);
    """)

    # Default settings
    defaults = {
        "rate_0_2": "10",
        "rate_2_8": "20",
        "rate_8_12": "30",
        "rate_12_24": "40",
        "rate_24plus": "40",
        "enterprise_name": "ANSHIKA ENTERPRISES",
        "enterprise_address": "Your Address Here",
        "enterprise_phone": "+91-XXXXXXXXXX",
        "enterprise_gstin": "",
        "admin_pin": "1234",
        "receipt_footer": "Thank you for parking with us!",
        "currency": "₹",
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (k, v))
    conn.commit()
    conn.close()

init_db()

def get_setting(key):
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else ""

def set_setting(key, value):
    conn = get_db()
    conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

# ── Charge Calculation ────────────────────────────────────────────────────────
def calc_charges(duration_minutes):
    hours = duration_minutes / 60
    r0_2  = float(get_setting("rate_0_2"))
    r2_8  = float(get_setting("rate_2_8"))
    r8_12 = float(get_setting("rate_8_12"))
    r12_24 = float(get_setting("rate_12_24"))
    r24   = float(get_setting("rate_24plus"))

    if hours <= 2:
        return r0_2
    elif hours <= 8:
        return r2_8
    elif hours <= 12:
        return r8_12
    elif hours <= 24:
        return r12_24
    else:
        full_days = int(hours // 24)
        remainder = hours % 24
        base = full_days * r24
        if remainder <= 2:
            base += r0_2
        elif remainder <= 8:
            base += r2_8
        elif remainder <= 12:
            base += r8_12
        else:
            base += r12_24
        return base

def format_duration(minutes):
    h = int(minutes // 60)
    m = int(minutes % 60)
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"

# ── Photo helpers ─────────────────────────────────────────────────────────────
def save_photo(uploaded_file, prefix="photo"):
    if uploaded_file is None:
        return None
    fname = f"{prefix}_{uuid.uuid4().hex[:8]}.jpg"
    path = os.path.join(PHOTOS_DIR, fname)
    with open(path, "wb") as f:
        f.write(uploaded_file.getvalue())
    return path

def photo_to_b64(path):
    if path and os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None

# ── OCR (simple regex for Indian plates) ──────────────────────────────────────
def extract_plate_ocr(image_bytes):
    """Try pytesseract OCR, fall back to empty string."""
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(BytesIO(image_bytes))
        text = pytesseract.image_to_string(img, config="--psm 8 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        candidates = re.findall(r'[A-Z]{2}\s*\d{1,2}\s*[A-Z]{1,3}\s*\d{4}', text.upper())
        if candidates:
            return candidates[0].replace(" ", "")
    except Exception:
        pass
    return ""

# ── Receipt generator ─────────────────────────────────────────────────────────
def generate_receipt_text(record):
    ent = get_setting("enterprise_name")
    addr = get_setting("enterprise_address")
    phone = get_setting("enterprise_phone")
    footer = get_setting("receipt_footer")
    cur = get_setting("currency")

    entry_dt = record["entry_time"]
    exit_dt = record["exit_time"] or "—"
    duration = format_duration(record["duration_minutes"]) if record["duration_minutes"] else "—"
    charges = f"{cur}{record['charges']:.0f}"

    return f"""
╔══════════════════════════════════════╗
║        {ent:<30}  ║
╠══════════════════════════════════════╣
║  {addr:<36}  ║
║  Ph: {phone:<31}  ║
╠══════════════════════════════════════╣
║  PARKING RECEIPT                     ║
╠══════════════════════════════════════╣
║  Receipt No : {record['receipt_number'] or '—':<23}  ║
║  Ticket ID  : {record['id'][:14]:<23}  ║
║  Vehicle No : {record['vehicle_number']:<23}  ║
╠══════════════════════════════════════╣
║  Entry Time : {entry_dt[:16]:<23}  ║
║  Exit Time  : {str(exit_dt)[:16]:<23}  ║
║  Duration   : {duration:<23}  ║
╠══════════════════════════════════════╣
║  Charges    : {charges:<23}  ║
║  Payment    : {(record['payment_mode'] or '—'):<23}  ║
║  Status     : {(record['payment_status'] or '—').upper():<23}  ║
╠══════════════════════════════════════╣
║  {footer:<36}  ║
╚══════════════════════════════════════╝
""".strip()

# ── Sidebar navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding: 10px 0 20px;'>
        <div style='font-size:40px'>🅿️</div>
        <div style='font-size:18px; font-weight:800; color:#3B82F6;'>ANSHIKA</div>
        <div style='font-size:11px; color:#8FA0B0; letter-spacing:2px;'>PARKING MANAGEMENT</div>
    </div>
    """, unsafe_allow_html=True)

    page = st.selectbox("Navigation", [
        "🏠 Dashboard",
        "🚗 Vehicle IN (Entry)",
        "🚪 Vehicle OUT (Exit)",
        "🔍 Vehicle Search",
        "📋 Parking History",
        "📊 Reports",
        "⚙️ Admin Settings",
    ], label_visibility="collapsed")

    st.markdown("---")

    # Theme toggle
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("☀️ Light"):
            st.session_state.theme = "light"
            st.components.v1.html(f"<script>localStorage.setItem('{THEME_KEY}','light');</script>", height=0)
            st.rerun()
    with col2:
        if st.button("🌙 Dark"):
            st.session_state.theme = "dark"
            st.components.v1.html(f"<script>localStorage.setItem('{THEME_KEY}','dark');</script>", height=0)
            st.rerun()

    st.markdown("---")
    st.markdown(f"<div style='color:#8FA0B0; font-size:11px; text-align:center;'>© 2024 {get_setting('enterprise_name')}</div>", unsafe_allow_html=True)

# ── Page: Dashboard ───────────────────────────────────────────────────────────
if page == "🏠 Dashboard":
    st.markdown("""
    <div class='anshika-header'>
        <div>
            <div style='font-size:24px; font-weight:800; color:#FFFFFF;'>🅿️ ANSHIKA PARKING</div>
            <div style='color:#8FA0B0; font-size:13px;'>Smart Vehicle Parking Management System</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    conn = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    month = datetime.now().strftime("%Y-%m")
    cur = get_setting("currency")

    total_all = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
    currently_parked = conn.execute("SELECT COUNT(*) FROM vehicles WHERE status='parked'").fetchone()[0]
    today_in = conn.execute("SELECT COUNT(*) FROM vehicles WHERE entry_time LIKE ?", (f"{today}%",)).fetchone()[0]
    today_out = conn.execute("SELECT COUNT(*) FROM vehicles WHERE exit_time LIKE ? AND status='exited'", (f"{today}%",)).fetchone()[0]
    today_collection = conn.execute("SELECT COALESCE(SUM(charges),0) FROM vehicles WHERE exit_time LIKE ? AND payment_status='paid'", (f"{today}%",)).fetchone()[0]
    monthly_collection = conn.execute("SELECT COALESCE(SUM(charges),0) FROM vehicles WHERE exit_time LIKE ? AND payment_status='paid'", (f"{month}%",)).fetchone()[0]
    conn.close()

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Vehicles", total_all)
    c2.metric("Currently Parked", currently_parked, delta=None)
    c3.metric("Today IN", today_in)
    c4.metric("Today OUT", today_out)
    c5.metric("Today Collection", f"{cur}{today_collection:.0f}")
    c6.metric("Monthly Collection", f"{cur}{monthly_collection:.0f}")

    st.markdown("---")
    st.subheader("Quick Actions")
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown('<div class="btn-green">', unsafe_allow_html=True)
        if st.button("🚗 Vehicle IN", use_container_width=True):
            st.session_state["nav"] = "🚗 Vehicle IN (Entry)"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with q2:
        st.markdown('<div class="btn-red">', unsafe_allow_html=True)
        if st.button("🚪 Vehicle OUT", use_container_width=True):
            st.session_state["nav"] = "🚪 Vehicle OUT (Exit)"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with q3:
        if st.button("📊 View Reports", use_container_width=True):
            st.session_state["nav"] = "📊 Reports"
            st.rerun()

    st.markdown("---")
    st.subheader("Currently Parked Vehicles")
    conn = get_db()
    rows = conn.execute(
        "SELECT id, vehicle_number, entry_time FROM vehicles WHERE status='parked' ORDER BY entry_time DESC LIMIT 20"
    ).fetchall()
    conn.close()

    if rows:
        for r in rows:
            since = datetime.now() - datetime.strptime(r["entry_time"], "%Y-%m-%d %H:%M:%S")
            mins = int(since.total_seconds() / 60)
            ch = calc_charges(mins)
            st.markdown(f"""
            <div class='anshika-card'>
                <b>{r['vehicle_number']}</b> &nbsp;
                <span class='badge-green'>PARKED</span>
                &nbsp; Since: {r['entry_time']} &nbsp;|&nbsp; Duration: {format_duration(mins)} &nbsp;|&nbsp;
                Est. Charges: {get_setting('currency')}{ch:.0f}
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No vehicles currently parked.")

# ── Page: Vehicle IN ──────────────────────────────────────────────────────────
elif page == "🚗 Vehicle IN (Entry)":
    st.title("🚗 Vehicle Entry")
    st.markdown("Capture a vehicle photo and log the entry.")

    with st.form("vehicle_in_form"):
        col1, col2 = st.columns([1, 1])
        with col1:
            uploaded = st.file_uploader("Upload Vehicle Photo (or use camera below)", type=["jpg","jpeg","png"], key="in_upload")
            camera = st.camera_input("Or capture with camera")
        with col2:
            # OCR attempt
            ocr_result = ""
            img_src = camera or uploaded
            if img_src:
                ocr_result = extract_plate_ocr(img_src.getvalue())

            vehicle_number = st.text_input(
                "Vehicle Registration Number *",
                value=ocr_result,
                placeholder="e.g. MH12AB1234",
                help="OCR auto-detected above. Correct if needed."
            ).upper().strip()
            notes = st.text_area("Notes (optional)", height=80)

        submitted = st.form_submit_button("✅ Register Entry", use_container_width=True)

        if submitted:
            if not vehicle_number:
                st.error("Vehicle number is required.")
            else:
                # Check for duplicate active entry
                conn = get_db()
                existing = conn.execute(
                    "SELECT id FROM vehicles WHERE vehicle_number=? AND status='parked'", (vehicle_number,)
                ).fetchone()
                conn.close()

                if existing:
                    st.warning(f"⚠️ Vehicle {vehicle_number} is already parked (Ticket: {existing['id'][:8]}). Complete exit first.")
                else:
                    ticket_id = str(uuid.uuid4())
                    entry_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    photo_path = save_photo(img_src, prefix="in") if img_src else None

                    conn = get_db()
                    conn.execute(
                        "INSERT INTO vehicles(id, vehicle_number, entry_time, entry_photo, notes, status) VALUES(?,?,?,?,?,'parked')",
                        (ticket_id, vehicle_number, entry_time, photo_path, notes)
                    )
                    conn.commit()
                    conn.close()

                    st.success(f"✅ Vehicle {vehicle_number} registered successfully!")
                    st.info(f"🎫 Ticket ID: `{ticket_id[:16]}...`\n\n⏰ Entry Time: {entry_time}")

# ── Page: Vehicle OUT ─────────────────────────────────────────────────────────
elif page == "🚪 Vehicle OUT (Exit)":
    st.title("🚪 Vehicle Exit")

    search_query = st.text_input("Search by Vehicle Number or Ticket ID", placeholder="MH12AB1234 or ticket ID")

    record = None
    if search_query:
        conn = get_db()
        record = conn.execute(
            "SELECT * FROM vehicles WHERE (vehicle_number=? OR id LIKE ?) AND status='parked'",
            (search_query.upper(), f"{search_query}%")
        ).fetchone()
        conn.close()

        if record:
            entry_dt = datetime.strptime(record["entry_time"], "%Y-%m-%d %H:%M:%S")
            duration_mins = int((datetime.now() - entry_dt).total_seconds() / 60)
            estimated_charges = calc_charges(duration_mins)
            cur = get_setting("currency")

            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"""
                <div class='anshika-card'>
                    <h3>{record['vehicle_number']}</h3>
                    <p>🎫 Ticket: {record['id'][:16]}...</p>
                    <p>⏰ Entry: {record['entry_time']}</p>
                    <p>⏱️ Duration: {format_duration(duration_mins)}</p>
                    <p>💰 Charges: <b>{cur}{estimated_charges:.0f}</b></p>
                </div>
                """, unsafe_allow_html=True)
                if record["entry_photo"] and os.path.exists(record["entry_photo"]):
                    st.image(record["entry_photo"], caption="Entry Photo", width=250)

            with col2:
                st.subheader("Exit Details")
                exit_photo = st.file_uploader("Exit Photo", type=["jpg","jpeg","png"], key="out_upload")
                exit_camera = st.camera_input("Or capture exit photo", key="out_cam")
                payment_mode = st.radio("Payment Mode", ["Cash", "UPI"], horizontal=True)

                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("✅ Confirm Exit & Mark PAID", use_container_width=True):
                        exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        exit_dt = datetime.strptime(exit_time, "%Y-%m-%d %H:%M:%S")
                        final_mins = int((exit_dt - entry_dt).total_seconds() / 60)
                        final_charges = calc_charges(final_mins)
                        exit_img = exit_camera or exit_photo
                        exit_path = save_photo(exit_img, prefix="out") if exit_img else None
                        receipt_no = f"RCP{datetime.now().strftime('%Y%m%d%H%M%S')}"

                        conn = get_db()
                        conn.execute("""
                            UPDATE vehicles SET
                                exit_time=?, exit_photo=?, duration_minutes=?, charges=?,
                                payment_mode=?, payment_status='paid', status='exited', receipt_number=?
                            WHERE id=?
                        """, (exit_time, exit_path, final_mins, final_charges, payment_mode, receipt_no, record["id"]))
                        conn.commit()
                        updated = conn.execute("SELECT * FROM vehicles WHERE id=?", (record["id"],)).fetchone()
                        conn.close()

                        st.success(f"✅ Exit recorded! Charges: {cur}{final_charges:.0f}")
                        receipt_txt = generate_receipt_text(dict(updated))
                        st.code(receipt_txt)
                        wa_msg = f"Receipt: {receipt_no} | Vehicle: {record['vehicle_number']} | Charges: {cur}{final_charges:.0f}"
                        wa_url = f"https://wa.me/?text={wa_msg.replace(' ','%20')}"
                        st.markdown(f"[📲 Share via WhatsApp]({wa_url})")

                with col_b:
                    if st.button("📋 Mark Pending Payment", use_container_width=True):
                        exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        exit_dt = datetime.strptime(exit_time, "%Y-%m-%d %H:%M:%S")
                        final_mins = int((exit_dt - entry_dt).total_seconds() / 60)
                        final_charges = calc_charges(final_mins)
                        exit_img = exit_camera or exit_photo
                        exit_path = save_photo(exit_img, prefix="out") if exit_img else None
                        receipt_no = f"RCP{datetime.now().strftime('%Y%m%d%H%M%S')}"

                        conn = get_db()
                        conn.execute("""
                            UPDATE vehicles SET
                                exit_time=?, exit_photo=?, duration_minutes=?, charges=?,
                                payment_mode=?, payment_status='pending', status='exited', receipt_number=?
                            WHERE id=?
                        """, (exit_time, exit_path, final_mins, final_charges, payment_mode, receipt_no, record["id"]))
                        conn.commit()
                        conn.close()
                        st.warning(f"⚠️ Exit recorded with pending payment. Charges: {cur}{final_charges:.0f}")

        else:
            if search_query:
                st.error(f"No active parking record found for '{search_query}'")

# ── Page: Vehicle Search ──────────────────────────────────────────────────────
elif page == "🔍 Vehicle Search":
    st.title("🔍 Vehicle Search")

    q = st.text_input("Search by vehicle number or ticket ID")
    status_filter = st.selectbox("Status Filter", ["All", "parked", "exited"])

    conn = get_db()
    if q:
        if status_filter == "All":
            rows = conn.execute(
                "SELECT * FROM vehicles WHERE vehicle_number LIKE ? OR id LIKE ? ORDER BY entry_time DESC LIMIT 50",
                (f"%{q.upper()}%", f"%{q}%")
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM vehicles WHERE (vehicle_number LIKE ? OR id LIKE ?) AND status=? ORDER BY entry_time DESC LIMIT 50",
                (f"%{q.upper()}%", f"%{q}%", status_filter)
            ).fetchall()
    else:
        if status_filter == "All":
            rows = conn.execute("SELECT * FROM vehicles ORDER BY entry_time DESC LIMIT 50").fetchall()
        else:
            rows = conn.execute("SELECT * FROM vehicles WHERE status=? ORDER BY entry_time DESC LIMIT 50", (status_filter,)).fetchall()
    conn.close()

    st.write(f"Found {len(rows)} record(s)")
    cur = get_setting("currency")

    for r in rows:
        badge = "badge-green" if r["status"] == "parked" else "badge-red"
        with st.expander(f"🚗 {r['vehicle_number']}  |  {r['entry_time']}"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"""
                **Ticket ID:** {r['id'][:20]}...
                **Vehicle:** {r['vehicle_number']}
                **Entry:** {r['entry_time']}
                **Exit:** {r['exit_time'] or '—'}
                **Duration:** {format_duration(r['duration_minutes']) if r['duration_minutes'] else '—'}
                **Charges:** {cur}{r['charges']:.0f}
                **Payment:** {r['payment_mode'] or '—'} / {r['payment_status']}
                **Status:** {r['status'].upper()}
                """)
            with c2:
                if r["entry_photo"] and os.path.exists(r["entry_photo"]):
                    st.image(r["entry_photo"], caption="Entry", width=200)
                if r["exit_photo"] and os.path.exists(r["exit_photo"]):
                    st.image(r["exit_photo"], caption="Exit", width=200)

            if r["status"] == "exited":
                receipt_txt = generate_receipt_text(dict(r))
                if st.button(f"🧾 Show Receipt", key=f"rcpt_{r['id']}"):
                    st.code(receipt_txt)

# ── Page: Parking History ─────────────────────────────────────────────────────
elif page == "📋 Parking History":
    st.title("📋 Parking History")

    date_col1, date_col2 = st.columns(2)
    with date_col1:
        from_date = st.date_input("From", value=datetime.now().date() - timedelta(days=7))
    with date_col2:
        to_date = st.date_input("To", value=datetime.now().date())

    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM vehicles WHERE DATE(entry_time) BETWEEN ? AND ? ORDER BY entry_time DESC",
        (str(from_date), str(to_date))
    ).fetchall()
    conn.close()

    cur = get_setting("currency")
    if rows:
        import pandas as pd
        data = []
        for r in rows:
            data.append({
                "Ticket": r["id"][:12] + "...",
                "Vehicle No": r["vehicle_number"],
                "Entry": r["entry_time"],
                "Exit": r["exit_time"] or "—",
                "Duration": format_duration(r["duration_minutes"]) if r["duration_minutes"] else "—",
                "Charges": f"{cur}{r['charges']:.0f}",
                "Payment": r["payment_mode"] or "—",
                "Status": r["status"].upper(),
                "Pay Status": r["payment_status"].upper(),
            })
        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True)

        # Export buttons
        col_e1, col_e2 = st.columns(2)
        with col_e1:
            # Excel export
            excel_buf = BytesIO()
            with pd.ExcelWriter(excel_buf, engine="xlsxwriter") as writer:
                df.to_excel(writer, index=False, sheet_name="Parking History")
            excel_buf.seek(0)
            st.download_button("📥 Export Excel", excel_buf, file_name="parking_history.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        with col_e2:
            # CSV export (PDF requires reportlab - offer CSV as fallback)
            csv_data = df.to_csv(index=False)
            st.download_button("📥 Export CSV", csv_data, file_name="parking_history.csv", mime="text/csv")
    else:
        st.info("No records found for the selected date range.")

# ── Page: Reports ─────────────────────────────────────────────────────────────
elif page == "📊 Reports":
    st.title("📊 Reports & Collection")

    tab1, tab2, tab3 = st.tabs(["📅 Daily", "📆 Weekly", "🗓️ Monthly"])
    cur = get_setting("currency")

    def report_metrics(label, rows):
        total_in = len(rows)
        total_out = sum(1 for r in rows if r["status"] == "exited")
        parked = sum(1 for r in rows if r["status"] == "parked")
        cash = sum(r["charges"] for r in rows if r["payment_mode"] == "Cash" and r["payment_status"] == "paid")
        upi = sum(r["charges"] for r in rows if r["payment_mode"] == "UPI" and r["payment_status"] == "paid")
        pending_amt = sum(r["charges"] for r in rows if r["payment_status"] == "pending")
        total_rev = cash + upi

        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total IN", total_in)
        c2.metric("Total OUT", total_out)
        c3.metric("Still Parked", parked)
        c4.metric("Cash Collection", f"{cur}{cash:.0f}")
        c5.metric("UPI Collection", f"{cur}{upi:.0f}")
        c6.metric("Total Revenue", f"{cur}{total_rev:.0f}")

        if pending_amt > 0:
            st.warning(f"⚠️ Pending Collection: {cur}{pending_amt:.0f}")

        if rows:
            import pandas as pd
            data = [{
                "Vehicle": r["vehicle_number"],
                "Entry": r["entry_time"],
                "Exit": r["exit_time"] or "—",
                "Duration": format_duration(r["duration_minutes"]) if r["duration_minutes"] else "—",
                "Charges": f"{cur}{r['charges']:.0f}",
                "Mode": r["payment_mode"] or "—",
                "Status": r["payment_status"].upper(),
            } for r in rows]
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True)
            excel_buf = BytesIO()
            with pd.ExcelWriter(excel_buf, engine="xlsxwriter") as writer:
                df.to_excel(writer, index=False, sheet_name="Report")
            excel_buf.seek(0)
            st.download_button(f"📥 Export {label} Report (Excel)", excel_buf,
                               file_name=f"report_{label.lower()}.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               key=f"dl_{label}")

    with tab1:
        today = datetime.now().strftime("%Y-%m-%d")
        conn = get_db()
        rows = conn.execute("SELECT * FROM vehicles WHERE DATE(entry_time)=?", (today,)).fetchall()
        conn.close()
        report_metrics("Daily", rows)

    with tab2:
        week_start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")
        conn = get_db()
        rows = conn.execute("SELECT * FROM vehicles WHERE DATE(entry_time) BETWEEN ? AND ?", (week_start, today)).fetchall()
        conn.close()
        report_metrics("Weekly", rows)

    with tab3:
        month = datetime.now().strftime("%Y-%m")
        conn = get_db()
        rows = conn.execute("SELECT * FROM vehicles WHERE entry_time LIKE ?", (f"{month}%",)).fetchall()
        conn.close()
        report_metrics("Monthly", rows)

# ── Page: Admin Settings ──────────────────────────────────────────────────────
elif page == "⚙️ Admin Settings":
    st.title("⚙️ Admin Settings")

    # PIN check
    if "admin_unlocked" not in st.session_state:
        st.session_state.admin_unlocked = False

    if not st.session_state.admin_unlocked:
        pin = st.text_input("Enter Admin PIN", type="password", max_chars=8)
        if st.button("🔓 Unlock"):
            if pin == get_setting("admin_pin"):
                st.session_state.admin_unlocked = True
                st.rerun()
            else:
                st.error("❌ Incorrect PIN")
        st.stop()

    if st.button("🔒 Lock Admin"):
        st.session_state.admin_unlocked = False
        st.rerun()

    tab1, tab2, tab3, tab4 = st.tabs(["💰 Rates", "🏢 Enterprise", "🔒 Security", "🗄️ Data"])

    with tab1:
        st.subheader("Parking Rates")
        cur = get_setting("currency")
        with st.form("rates_form"):
            r0_2  = st.number_input(f"0–2 Hours ({cur})", value=float(get_setting("rate_0_2")), min_value=0.0, step=1.0)
            r2_8  = st.number_input(f"2–8 Hours ({cur})", value=float(get_setting("rate_2_8")), min_value=0.0, step=1.0)
            r8_12 = st.number_input(f"8–12 Hours ({cur})", value=float(get_setting("rate_8_12")), min_value=0.0, step=1.0)
            r12_24= st.number_input(f"12–24 Hours ({cur})", value=float(get_setting("rate_12_24")), min_value=0.0, step=1.0)
            r24   = st.number_input(f"Each additional 24hrs ({cur})", value=float(get_setting("rate_24plus")), min_value=0.0, step=1.0)
            if st.form_submit_button("💾 Save Rates"):
                for k, v in [("rate_0_2", r0_2), ("rate_2_8", r2_8), ("rate_8_12", r8_12), ("rate_12_24", r12_24), ("rate_24plus", r24)]:
                    set_setting(k, v)
                st.success("✅ Rates updated!")

    with tab2:
        st.subheader("Enterprise Information")
        with st.form("ent_form"):
            ename   = st.text_input("Enterprise Name", value=get_setting("enterprise_name"))
            eaddr   = st.text_input("Address", value=get_setting("enterprise_address"))
            ephone  = st.text_input("Phone", value=get_setting("enterprise_phone"))
            egstin  = st.text_input("GSTIN", value=get_setting("enterprise_gstin"))
            efooter = st.text_input("Receipt Footer", value=get_setting("receipt_footer"))
            if st.form_submit_button("💾 Save Info"):
                for k, v in [("enterprise_name", ename), ("enterprise_address", eaddr),
                              ("enterprise_phone", ephone), ("enterprise_gstin", egstin),
                              ("receipt_footer", efooter)]:
                    set_setting(k, v)
                st.success("✅ Enterprise info updated!")

    with tab3:
        st.subheader("Security")
        with st.form("pin_form"):
            current_pin = st.text_input("Current PIN", type="password")
            new_pin     = st.text_input("New PIN", type="password", max_chars=8)
            confirm_pin = st.text_input("Confirm New PIN", type="password", max_chars=8)
            if st.form_submit_button("🔑 Change PIN"):
                if current_pin != get_setting("admin_pin"):
                    st.error("❌ Current PIN is incorrect")
                elif new_pin != confirm_pin:
                    st.error("❌ New PINs don't match")
                elif len(new_pin) < 4:
                    st.error("❌ PIN must be at least 4 digits")
                else:
                    set_setting("admin_pin", new_pin)
                    st.success("✅ PIN changed!")

    with tab4:
        st.subheader("Data Management")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗄️ Backup Database"):
                with open(DB_PATH, "rb") as f:
                    db_bytes = f.read()
                st.download_button("⬇️ Download Backup", db_bytes,
                                   file_name=f"parking_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db",
                                   mime="application/octet-stream")

        with col2:
            restore_file = st.file_uploader("Restore from Backup (.db)", type=["db"])
            if restore_file and st.button("⬆️ Restore Database"):
                with open(DB_PATH, "wb") as f:
                    f.write(restore_file.getvalue())
                st.success("✅ Database restored! Please refresh.")

        st.markdown("---")
        st.subheader("⚠️ Danger Zone")
        conn = get_db()
        total = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        conn.close()
        st.warning(f"Total records in database: {total}")
        confirm_delete = st.text_input("Type DELETE ALL to confirm clearing all records")
        if st.button("🗑️ Clear All Records") and confirm_delete == "DELETE ALL":
            conn = get_db()
            conn.execute("DELETE FROM vehicles")
            conn.commit()
            conn.close()
            st.success("✅ All records cleared.")
            st.rerun()
