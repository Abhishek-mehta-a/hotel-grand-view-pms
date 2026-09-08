import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
menu = None
# Custom Module Imports (Ye missing the)
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit

# Page Configuration
st.set_page_config(
    page_title="Hotel Grand View - Luxury PMS",
    page_icon="🏨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== ULTRA-PREMIUM LUXURY OBSIDIAN THEME ====================
st.markdown("""
<style>
    /* Main Background & Typography */
    .stApp {
        background-color: #0B0F19 !important;
        color: #E2E8F0 !important;
        font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
    }
    
    /* Executive Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #0F172A !important;
        border-right: 1px solid #1E293B !important;
    }
    
    /* Top Header Bar */
    .top-brand-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        padding: 16px 24px;
        border-radius: 12px;
        border: 1px solid #334155;
        margin-bottom: 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
    }

    /* Metric Cards Styling */
    [data-testid="stMetricValue"] {
        font-size: 1.7rem !important;
        font-weight: 700 !important;
        color: #F8FAFC !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.8rem !important;
        color: #94A3B8 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Modern Sleek Room Cards */
    .room-card {
        background: #111827;
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 12px;
        transition: all 0.2s ease-in-out;
    }
    .room-card:hover {
        border-color: #38BDF8;
        transform: translateY(-2px);
    }
    
    /* Custom Status Badges */
    .badge {
        display: inline-block;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .badge-clean { background: rgba(16, 185, 129, 0.15); color: #34D399; border: 1px solid rgba(16, 185, 129, 0.3); }
    .badge-occupied { background: rgba(239, 68, 68, 0.15); color: #F87171; border: 1px solid rgba(239, 68, 68, 0.3); }
    .badge-upcoming { background: rgba(245, 158, 11, 0.15); color: #FBBF24; border: 1px solid rgba(245, 158, 11, 0.3); }
    .badge-dirty { background: rgba(234, 179, 8, 0.15); color: #FACC15; border: 1px solid rgba(234, 179, 8, 0.3); }
    .badge-ooo { background: rgba(107, 114, 128, 0.15); color: #9CA3AF; border: 1px solid rgba(107, 114, 128, 0.3); }
</style>
""", unsafe_allow_html=True)

# Authentication Session Check
if 'user' not in st.session_state or st.session_state['user'] is None:
    st.title("🏨 Hotel Grand View - System Login")
    col1, col2 = st.columns([1, 2])
    with col1:
        u_id = st.selectbox("Select User Account", ["Admin", "Ayaz", "Rishu", "Abhishek", "Shushanto"])
        pwd = st.text_input("Password", type="password")
        if st.button("Login"):
            if login_user(u_id, pwd):
                st.success("Login Successful!")
                st.rerun()
            else:
                st.error("Invalid Credentials")
    st.stop()

current_user = st.session_state['user']
user_perms = get_user_permissions(current_user['role'])
current_user = st.session_state['user']
user_perms = get_user_permissions(current_user['role'])

with st.sidebar:
    st.markdown("""
        <div style="padding: 10px 0 15px 0; border-bottom: 1px solid #1E293B; margin-bottom: 15px; text-align: center;">
            <h2 style="color: #F59E0B; font-size: 1.2rem; margin: 0; font-weight: 800; letter-spacing: 0.1em;">GRAND VIEW</h2>
            <span style="color: #64748B; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.1em;">Luxury Hospitality Suite</span>
        </div>
    """, unsafe_allow_html=True)
st.sidebar.title(f"👤 {current_user['username']}")
st.sidebar.caption(f"Role: {current_user['role']}")

if st.sidebar.button("Logout"):
    logout_user()
    st.rerun()

# --- Ye block Logout button ke BAHAR hona chahiye ---
options = [
    "💻 Live Room Matrix Grid",
    "📅 Advance Booking Scheduler",
    "🔑 Guest Check-In",
    "🍽️ Room Service & KOT",
    "🧾 Checkout & GST Billing",
    "🧹 Housekeeping & OOO Control",
    "💸 Operational Expenses",
    "📊 Audit Logs & Night Audit"
]

menu = st.sidebar.radio("Main Navigation", options, key="menu")
# ==================== TOP BRANDING BANNER ====================
st.markdown("""
    <div class="top-brand-header">
        <div>
            <h1 style="color: #F8FAFC; margin: 0; font-size: 1.5rem; font-weight: 800; letter-spacing: 0.05em;">
                🏨 HOTEL GRAND VIEW
            </h1>
            <p style="color: #94A3B8; margin: 2px 0 0 0; font-size: 0.8rem; font-weight: 500;">
                Property Management System • Live Operational Control Center
            </p>
        </div>
        <div style="text-align: right;">
            <span style="background: rgba(16, 185, 129, 0.15); color: #34D399; padding: 6px 12px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; border: 1px solid rgba(16, 185, 129, 0.3);">
                ● SYSTEM LIVE
            </span>
        </div>
    </div>
""", unsafe_allow_html=True)
# ==================== MODULE 2: LIVE ROOM MATRIX GRID ====================
if menu == "💻 Live Room Matrix Grid":
    
    # 🌟 Fixed CSS & Clean Matrix Grid Styles
    st.markdown("""
    <style>
        .matrix-container { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 15px; }
        .room-box {
            position: relative; width: 85px; height: 75px; 
            border-radius: 10px; display: flex; flex-direction: column; 
            align-items: center; justify-content: center; cursor: pointer;
            box-shadow: 0 4px 8px rgba(0,0,0,0.3); transition: all 0.2s ease-in-out;
        }
        .room-box:hover { transform: scale(1.08); z-index: 50; }
        .room-number { font-size: 1.3rem; font-weight: 900; color: #FFFFFF; text-align: center; line-height: 1.1; }
        
        /* Status Color Classes */
        .status-Clean, .status-Inspected { background: linear-gradient(135deg, #059669, #047857); border: 2px solid #34d399; }
        .status-Occupied { background: linear-gradient(135deg, #dc2626, #b91c1c); border: 2px solid #f87171; }
        .status-Upcoming { background: linear-gradient(135deg, #2563eb, #1d4ed8); border: 2px solid #60a5fa; }
        .status-Dirty { background: linear-gradient(135deg, #d97706, #b45309); border: 2px solid #fbbf24; }
        .status-OOO { background: linear-gradient(135deg, #475569, #334155); border: 2px solid #94a3b8; }

        /* Hover Tooltip Popup */
        .room-box .tooltip-card {
            visibility: hidden; opacity: 0; width: 210px; 
            background: #0f172a; color: #f8fafc; text-align: left; 
            border-radius: 8px; padding: 10px; position: absolute; 
            z-index: 100; bottom: 110%; left: 50%; transform: translateX(-50%);
            box-shadow: 0 10px 25px rgba(0,0,0,0.7); border: 1px solid #334155;
            transition: opacity 0.2s ease-in-out; pointer-events: none;
        }
        .room-box:hover .tooltip-card { visibility: visible; opacity: 1; }
        .tooltip-title { font-weight: 800; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 4px; margin-bottom: 6px; font-size: 0.9rem;}
        .tooltip-row { font-size: 0.8rem; margin-bottom: 4px; color: #cbd5e1; }
    </style>
    """, unsafe_allow_html=True)
# 1. Top Header Row: Left = Date Picker | Right = Upcoming Bookings
    hdr_col1, hdr_col2 = st.columns([1, 2])
    
    with hdr_col1:
        selected_date = st.date_input("🗓️ Select Matrix Date", datetime.now().date())
        
    with hdr_col2:
        st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
        with st.expander("📋 View Upcoming Bookings List", expanded=False):
            upcoming_df = fetch_dataframe("""
                SELECT 
                    b.check_in AS "Check-In",
                    b.facility_id AS "Room",
                    g.primary_guest_name AS "Guest Name",
                    b.check_out AS "Check-Out",
                    b.status AS "Status"
                FROM bookings b
                LEFT JOIN guests g ON b.guest_id = g.guest_id
                WHERE b.status IN ('Scheduled', 'Upcoming')
                ORDER BY b.check_in ASC;
            """)
            if upcoming_df is not None and not upcoming_df.empty:
                st.dataframe(upcoming_df, use_container_width=True, hide_index=True)
            else:
                st.info("ℹ️ Koi upcoming booking scheduled nahi hai.")
    
    # 2. SQL Query for Facilities & Room Details
    rooms_df = fetch_dataframe("""
    SELECT 
        f.facility_id,
        f.facility_type,
        f.base_mrp,
        f.status,
        b.booking_id,
        b.primary_guest_name AS guest_name,
        b.expected_check_out AS check_out,
        b.check_in,
        b.booking_source,
        b.notes,
        b.status AS booking_status
    FROM facilities f
    LEFT JOIN bookings b 
        ON f.facility_id = b.facility_id 
        AND b.status IN ('Active', 'Checked-In', 'Scheduled')
    ORDER BY f.facility_id;
""")
    if rooms_df is not None and not rooms_df.empty:
        rooms_df['facility_id'] = rooms_df['facility_id'].astype(str).str.strip()
        rooms_df = rooms_df.drop_duplicates(subset=['facility_id'], keep='first').reset_index(drop=True)

        def get_room_status(row, target_date):
            current_status = str(row.get('status', 'Clean')).strip()
            booking_status = str(row.get('booking_status', '')).strip()
            check_in_val = row.get('check_in')

            is_upcoming = False
            if check_in_val and pd.notnull(check_in_val):
                check_in_date = pd.to_datetime(check_in_val).date()
                if check_in_date == target_date and booking_status != 'Checked-In':
                    is_upcoming = True

            if current_status == 'OOO': return 'OOO'
            elif current_status == 'Occupied' or booking_status == 'Checked-In': return 'Occupied'
            elif is_upcoming or booking_status in ['Scheduled', 'Upcoming']: return 'Upcoming'
            elif current_status == 'Dirty': return 'Dirty'
            else: return current_status if current_status in ['Clean', 'Inspected'] else 'Clean'

        rooms_df['display_status'] = rooms_df.apply(lambda row: get_room_status(row, selected_date), axis=1)

        # 3. KPI Metric Bar
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total Assets", len(rooms_df))
        c2.metric("🟢 Clean", len(rooms_df[rooms_df['display_status'].isin(['Clean', 'Inspected'])]))
        c3.metric("🔴 Occupied", len(rooms_df[rooms_df['display_status'] == 'Occupied']))
        c4.metric("🟠 Upcoming", len(rooms_df[rooms_df['display_status'] == 'Upcoming']))
        c5.metric("🟡 Dirty", len(rooms_df[rooms_df['display_status'] == 'Dirty']))
        c6.metric("⚪ OOO", len(rooms_df[rooms_df['display_status'] == 'OOO']))
        
        st.divider()

     # 4. Clean Inline Matrix Grid
     # 1. Clean CSS Styling
    st.markdown("""<style>
.matrix-container {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 12px;
    margin-top: 15px;
    margin-bottom: 25px;
}
.room-box {
    position: relative;
    width: 100%;
    aspect-ratio: 1 / 1;
    border-radius: 12px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    font-family: 'Segoe UI', sans-serif;
    cursor: pointer;
    transition: all 0.2s ease-in-out;
    box-shadow: 0 4px 8px rgba(0,0,0,0.25);
    text-align: center;
    padding: 6px;
    box-sizing: border-box;
}
.room-box:hover {
    transform: translateY(-4px) scale(1.03);
    box-shadow: 0 8px 16px rgba(0,0,0,0.4);
    z-index: 50;
}
.status-clean, .status-available { background: linear-gradient(135deg, #10b981, #059669); color: #ffffff; }
.status-occupied, .status-checked-in, .status-active { background: linear-gradient(135deg, #ef4444, #dc2626); color: #ffffff; }
.status-upcoming, .status-scheduled { background: linear-gradient(135deg, #f59e0b, #d97706); color: #ffffff; }
.status-dirty { background: linear-gradient(135deg, #6b7280, #4b5563); color: #ffffff; }
.status-ooo { background: linear-gradient(135deg, #374151, #1f2937); color: #ffffff; }

.room-number { font-size: 18px; font-weight: 800; line-height: 1.1; word-break: break-word; }
.room-type { font-size: 9px; font-weight: 700; opacity: 0.95; margin-top: 4px; text-transform: uppercase; background: rgba(0, 0, 0, 0.25); padding: 2px 5px; border-radius: 4px; }

.room-tooltip {
    visibility: hidden;
    opacity: 0;
    width: 210px;
    background-color: #0f172a;
    color: #f1f5f9;
    text-align: left;
    border-radius: 8px;
    padding: 10px 12px;
    position: absolute;
    z-index: 100;
    bottom: 110%;
    left: 50%;
    transform: translateX(-50%);
    box-shadow: 0 10px 25px rgba(0,0,0,0.6);
    border: 1px solid #334155;
    transition: opacity 0.2s ease, visibility 0.2s ease;
    font-size: 12px;
    pointer-events: none;
}
.room-tooltip::after {
    content: "";
    position: absolute;
    top: 100%;
    left: 50%;
    margin-left: -6px;
    border-width: 6px;
    border-style: solid;
    border-color: #0f172a transparent transparent transparent;
}
.room-box:hover .room-tooltip { visibility: visible; opacity: 1; }
.tooltip-row { margin-bottom: 4px; line-height: 1.3; }
.tooltip-row b { color: #94a3b8; }
</style>""", unsafe_allow_html=True)

    # Dynamic Category Helper Function
    def get_room_category(r_no):
        r_str = str(r_no).strip().upper()
        try:
            num = int(''.join(filter(str.isdigit, r_str)))
            if 301 <= num <= 310:
                return "Deluxe"
            elif num == 311:
                return "Non-AC"
            elif 312 <= num <= 317:
                return "Semi-Deluxe"
            elif num == 318:
                return "Suite"
        except:
            pass
        
        if "LAWN" in r_str:
            return "Lawn"
        elif "HALL" in r_str:
            return "Hall"
        elif r_str.startswith("B"):
            return "Basement"
        return "Facility"

    grid_items = []

    if not rooms_df.empty:
        for _, row in rooms_df.iterrows():
            room_no = str(row['facility_id']).strip()
            
            # Status Check
            fac_status = str(row.get('facility_status', row.get('status', 'clean'))).lower().strip()
            book_status = str(row.get('booking_status', '')).lower().strip()
            
            if book_status in ['active', 'checked-in', 'checked in', 'occupied']:
                status_class = 'occupied'
            elif fac_status in ['occupied', 'dirty', 'ooo', 'upcoming']:
                status_class = fac_status
            else:
                status_class = 'clean'

            room_type = get_room_category(room_no)
            
            # Guest Name
            g_name = row.get('guest_name')
            guest = str(g_name).title() if g_name and pd.notnull(g_name) and str(g_name).strip() not in ['', 'None', 'nan'] else 'N/A'
            
            # Tariff Amount
            amt = row.get('base_mrp')
            amount_str = f"₹{float(amt):,.0f}" if amt and pd.notnull(amt) and str(amt).strip() not in ['', 'None', 'nan'] else 'N/A'
            
            # Check-out Date
            c_out = row.get('check_out')
            checkout = str(c_out)[:10] if c_out and pd.notnull(c_out) and str(c_out)[:10] not in ['', 'None', 'nan'] else 'N/A'
            
            # Booking Source
            b_src = row.get('booking_source')
            source = str(b_src) if b_src and pd.notnull(b_src) and str(b_src).strip() not in ['', 'None', 'nan'] else 'Direct / Walk-In'
            
            # Notes
            b_notes = row.get('notes')
            notes = str(b_notes).strip() if b_notes and pd.notnull(b_notes) and str(b_notes).strip() not in ['', 'None', 'nan'] else ''

            notes_html = f"<div class='tooltip-row' style='color:#fde047; margin-top:4px;'>📝 <b style='color:#fde047;'>Notes:</b> {notes}</div>" if notes else ""

            card_html = (
                f"<div class='room-box status-{status_class}'>"
                f"<div class='room-number'>{room_no}</div>"
                f"<div class='room-type'>{room_type}</div>"
                f"<div class='room-tooltip'>"
                f"<div class='tooltip-row'>🚪 <b>Facility:</b> {room_no} ({room_type})</div>"
                f"<div class='tooltip-row'>👤 <b>Guest:</b> {guest}</div>"
                f"<div class='tooltip-row'>💰 <b>Amount:</b> {amount_str}</div>"
                f"<div class='tooltip-row'>📅 <b>Check-out:</b> {checkout}</div>"
                f"<div class='tooltip-row'>🌐 <b>Source:</b> {source}</div>"
                f"{notes_html}"
                f"</div>"
                f"</div>"
            )
            grid_items.append(card_html)

    if grid_items:
        full_grid_html = f"<div class='matrix-container'>{''.join(grid_items)}</div>"
        st.markdown(full_grid_html, unsafe_allow_html=True)
    else:
        st.warning("⚠️ Database se facilities data load nahi ho paya.")
elif menu == "🔑 Guest Check-In":
        st.title("🔑 Detailed Guest Onboarding")

        inspected_rooms = fetch_dataframe(
            "SELECT facility_id, facility_type, base_mrp FROM facilities WHERE status IN ('Inspected', 'Clean/Inspected') ORDER BY facility_id;"
        )

        if inspected_rooms.empty:
            st.warning("⚠️ Koi bhi 'Inspected' ya 'Clean' room available nahi hai check-in ke liye.")
        else:
            with st.form("checkin_form", clear_on_submit=False):
               col1, col2 = st.columns(2)
            
            # --- COLUMN 1: Room, Financials & Stay Details ---
            with col1:
                st.subheader("💳 Room & Payment Details")
                
                selected_rooms = st.multiselect(
                    "Select Inspected Room/Venue *",
                    options=inspected_rooms['facility_id'].tolist(),
                    placeholder="Ek ya multiple rooms choose karein..."
                )
                
                booking_source = st.selectbox(
                    "🌐 Booking Source / Channel *",
                    options=["Direct / Walk-In", "MakeMyTrip (MMT)", "Goibibo", "Agoda", "Booking.com", "Phone Booking", "Corporate / Agent"],
                    index=0
                )

                special_notes = st.text_area(
                    "📌 Special Notes / Guest Remarks (Optional)", 
                    placeholder="e.g. Extra mattress needed, Late check-out requested..."
                )

                if selected_rooms:
                    total_mrp = float(inspected_rooms[inspected_rooms['facility_id'].isin(selected_rooms)]['base_mrp'].sum())
                    st.info(f"💡 Combined Base MRP ({len(selected_rooms)} Rooms): ₹{total_mrp:.2f}/day")
                else:
                    total_mrp = 0.0

                custom_rate = st.number_input("Customized Overridden Rate (₹ Total per day)", value=float(total_mrp), min_value=0.0)

                # Permission check
                can_override = user_perms.get('can_override_price', True) if 'user_perms' in locals() else True
                if custom_rate != total_mrp and not can_override:
                    st.error("⚠️ Aapke account par price override permission disabled hai.")

                col_pay1, col_pay2 = st.columns(2)
                with col_pay1:
                    advance_paid = st.number_input("Advance Paid (₹)", min_value=0.0, value=0.0, step=100.0)
                with col_pay2:
                    payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI / Online", "Card", "Bank Transfer", "Other"])

                expected_checkout = st.date_input("Expected Check-Out Date (Optional)", value=None)

             
                # --- COLUMN 2: Guest Profile & Documents ---
                with col2:
                    st.subheader("👤 Guest Information")
                    
                    primary_guest_name = st.text_input("Primary Guest Name *")
                    additional_guests = st.text_area("Additional Guest Names (Optional)", placeholder="Saath me aaye baaki mehmaano ke naam yahan likhein...", height=68)
                    
                    col_g1, col_g2 = st.columns(2)
                    with col_g1:
                        father_husband_name = st.text_input("Father / Husband Name")
                        age = st.number_input("Age", min_value=1, max_value=120, value=30)
                    with col_g2:
                        mobile_no = st.text_input("Mobile Number *")
                        purpose_of_visit = st.selectbox("Purpose of Visit", ["Business", "Leisure", "Marriage", "Official", "Other"])

                    uploaded_docs = st.file_uploader(
                        "Upload ID Documents (Aadhaar/Passport/Driving License)",
                        accept_multiple_files=True,
                        type=["png", "jpg", "jpeg", "pdf"]
                    )

                st.divider()

                # --- COLUMN 3: Address & Corporate Info (Full Width) ---
                st.subheader("📍 Travel & Corporate Details (Optional)")
                col_a1, col_a2, col_a3 = st.columns(3)
                
                with col_a1:
                    full_address = st.text_area("Full Address Tracking", height=100)
                with col_a2:
                    origin = st.text_input("Place of Origin (Coming From)")
                    destination = st.text_input("Place of Destination (Going To)")
                with col_a3:
                    company_name = st.text_input("Company Name (Corporate)")
                    company_gst = st.text_input("Company GSTIN")

                submit_button = st.form_submit_button("Complete Check-In", use_container_width=True)

                if submit_button:
                    if not selected_rooms:
                        st.error("⚠️ Kam se kam ek room select karna zaroori hai!")
                    elif not primary_guest_name or not mobile_no:
                        st.error("⚠️ Primary Guest Name aur Mobile Number mandatory hain!")
                    else:
                        try:
                            timestamp = int(time.time())
                            guest_id = f"GST-{timestamp}"

                            # Document Upload File Names Handle Karein
                            doc_paths = []
                            if uploaded_docs:
                                import os
                                os.makedirs("uploads", exist_ok=True)
                                for doc in uploaded_docs:
                                    file_path = os.path.join("uploads", f"{timestamp}_{doc.name}")
                                    with open(file_path, "wb") as f:
                                        f.write(doc.getbuffer())
                                    doc_paths.append(file_path)
                            
                            doc_paths_str = ",".join(doc_paths) if doc_paths else ""

                            # 1. Primary Guest Profile Save Karein
                            execute_query("""
                                INSERT INTO guests (
                                    guest_id, primary_guest_name, additional_guests, father_husband_name, 
                                    age, mobile_no, full_address, origin, destination, 
                                    company_name, company_gst, purpose_of_visit, id_proof_paths
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                            """, (
                                guest_id, primary_guest_name, additional_guests, father_husband_name,
                                age, mobile_no, full_address, origin, destination,
                                company_name, company_gst, purpose_of_visit, doc_paths_str
                            ))

                            # 2. Per-Room Booking & Status Update Loop
                            per_room_rate = custom_rate / len(selected_rooms) if len(selected_rooms) > 0 else custom_rate
                            per_room_advance = advance_paid / len(selected_rooms) if len(selected_rooms) > 0 else advance_paid

                            for r_id in selected_rooms:
                                # Pure number banayein taaki Postgres Integer table me error na aaye
                                b_id = int(f"{r_id}{int(time.time()) % 10000}")
                                execute_query("""
                                    INSERT INTO bookings (
                                        booking_id, facility_id, guest_id, check_in, expected_check_out, 
                                        status, booking_source,rate_applied, advance_amount, payment_mode, notes
                                    ) VALUES (%s, %s, %s, NOW(), %s, 'Active', %s, %s, %s, %s, %s);
                                """, (
                                    b_id, r_id, guest_id, 
                                    expected_checkout if expected_checkout else None, 
                                    per_room_rate, per_room_advance, payment_mode
                                ))

                                # Room Status 'Occupied' karein
                                execute_query("UPDATE facilities SET status = 'Occupied' WHERE facility_id = %s;", (r_id,))
                                st.success(f"🎉 Check-In Successful! Guest '{primary_guest_name}' allocated rooms: {', '.join(selected_rooms)}")
                                import time
                                time.sleep(1)
                                st.session_state['menu'] = "💻 Live Room Matrix Grid"
                                st.rerun()
                            
                        except Exception as e:
                            st.error(f"Error during check-in: {e}")

# MODULE 6: ROOM SERVICE & KOT
elif menu == "🍽️ Room Service & KOT":
    st.title("🍽️ Active Room Service Operations")
    active_b = fetch_dataframe("""
        SELECT b.booking_id, b.facility_id, g.primary_guest_name 
        FROM bookings b JOIN guests g ON b.guest_id = g.guest_id 
        WHERE b.status = 'Active';
    """)
    if active_b.empty:
        st.info("Koi active check-in room nahi hai.")
    else:
        selected_b_id = st.selectbox("Select Active Room", active_b['booking_id'].tolist(), format_func=lambda x: f"Room {active_b[active_b['booking_id']==x]['facility_id'].values[0]} ({active_b[active_b['booking_id']==x]['primary_guest_name'].values[0]})")
        
        tab1, tab2 = st.tabs(["Add Food KOT", "Add Water Bottles"])
        with tab1:
            kot_num = st.text_input("KOT Ticket Number", value=f"KOT-{int(datetime.now().timestamp())}")
            item = st.text_input("Item Name")
            qty = st.number_input("Qty", value=1, min_value=1)
            price = st.number_input("Item Price (₹)", value=100)
            if st.button("Submit KOT"):
                add_kot_order(selected_b_id, kot_num, [{"item": item, "qty": qty, "price": price}], qty * price, current_user['user_id'])
                st.success("KOT Added to Room Ledger!")
        
        with tab2:
            w_qty = st.number_input("Water Bottles Quantity", min_value=1, value=2)
            if st.button("Add Water Bottles"):
                add_water_bottles(selected_b_id, w_qty, 20, current_user['user_id'])
                st.success(f"{w_qty} Water Bottles added!")

# MODULE 8: CHECKOUT & GST BILLING
elif "Checkout" in menu:
    st.title("💳 Instant Checkout, Guest Edit & Billing Control")

    # Fetch active bookings with facility base rate fallback
    active_b = fetch_dataframe("""
        SELECT 
            b.*,
            f.base_mrp
        FROM bookings b
        LEFT JOIN facilities f ON LOWER(TRIM(b.facility_id)) = LOWER(TRIM(f.facility_id))
        WHERE UPPER(TRIM(b.status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED')
        ORDER BY b.facility_id ASC;
    """)

    if active_b.empty:
        st.info("ℹ️ Abhi koi active/occupied room checkout ke liye available nahi hai.")
    else:
        # Helper function to find best guest name
        def extract_guest_name(r):
            for col in ['primary_guest_name', 'guest_name', 'name']:
                if col in r and pd.notnull(r[col]) and str(r[col]).strip() not in ['', 'None', 'nan']:
                    return str(r[col]).strip()
            return "Guest"

        booking_options = {
            f"Room {row.get('facility_id', 'N/A')} - {extract_guest_name(row)} (Booking #{row.get('booking_id')})": row.get('booking_id') 
            for _, row in active_b.iterrows()
        }
        
        selected_label = st.selectbox("🎯 Select Room for Checkout:", list(booking_options.keys()))
        b_id = booking_options[selected_label]
        rec = active_b[active_b['booking_id'] == b_id].iloc[0]

        # Dynamic Guest Table Fetching
        g_phone, g_id_type, g_id_num = 'N/A', 'Aadhaar / ID', 'N/A'
        if 'guest_id' in rec and pd.notnull(rec['guest_id']):
            try:
                g_df = fetch_dataframe(f"SELECT * FROM guests WHERE guest_id = {int(rec['guest_id'])}")
                if not g_df.empty:
                    g_rec = g_df.iloc[0]
                    for p_col in ['phone_number', 'phone', 'mobile', 'contact']:
                        if p_col in g_rec and pd.notnull(g_rec[p_col]):
                            g_phone = str(g_rec[p_col])
                            break
                    for t_col in ['id_proof_type', 'id_type', 'proof_type']:
                        if t_col in g_rec and pd.notnull(g_rec[t_col]):
                            g_id_type = str(g_rec[t_col])
                            break
                    for n_col in ['id_proof_number', 'id_number', 'proof_number']:
                        if n_col in g_rec and pd.notnull(g_rec[n_col]):
                            g_id_num = str(g_rec[n_col])
                            break
            except Exception:
                pass

        # Field Extraction
        guest_name = extract_guest_name(rec)
        facility_id = str(rec.get('facility_id', 'N/A'))
        comp_name = str(rec.get('company_name')) if pd.notnull(rec.get('company_name')) and str(rec.get('company_name')).strip() not in ['', 'None', 'nan'] else 'N/A'
        comp_gst = str(rec.get('company_gst')) if pd.notnull(rec.get('company_gst')) and str(rec.get('company_gst')).strip() not in ['', 'None', 'nan'] else 'N/A'
        b_source = str(rec.get('booking_source')) if pd.notnull(rec.get('booking_source')) and str(rec.get('booking_source')).strip() not in ['', 'None', 'nan'] else 'Direct'

        # Safe Tariff Rate Calculation (Fallback to Facility Base MRP if override_rate is 0 or null)
        override_r = float(rec.get('override_rate', 0.0)) if pd.notnull(rec.get('override_rate')) else 0.0
        base_mrp_r = float(rec.get('base_mrp', 0.0)) if pd.notnull(rec.get('base_mrp')) else 0.0
        daily_rate = override_r if override_r > 0 else base_mrp_r

        advance_paid = float(rec.get('advance_amount', 0.0)) if pd.notnull(rec.get('advance_amount')) else 0.0

        # Stay Duration Math
        try:
            check_in_dt = pd.to_datetime(rec.get('check_in')).date()
        except Exception:
            check_in_dt = datetime.now().date()
            
        today_dt = datetime.now().date()
        days_stayed = max((today_dt - check_in_dt).days, 1)

        # Auxiliary Charges
        kot_df = fetch_dataframe(f"SELECT SUM(net_total) as total FROM kot_orders WHERE booking_id = {int(b_id)}")
        food_sub = float(kot_df.iloc[0]['total']) if not kot_df.empty and pd.notnull(kot_df.iloc[0]['total']) else 0.0

        water_df = fetch_dataframe(f"SELECT SUM(total_cost) as total FROM water_bottle_logs WHERE booking_id = {int(b_id)}")
        water_sub = float(water_df.iloc[0]['total']) if not water_df.empty and pd.notnull(water_df.iloc[0]['total']) else 0.0

        # Tax & Totals
        tax_details = calculate_taxes(daily_rate, days_stayed, food_sub)
        base_rent_total = tax_details.get('base_rent_total', daily_rate * days_stayed)
        total_tax = tax_details.get('total_tax', 0.0)

        grand_total = base_rent_total + food_sub + water_sub + total_tax
        net_payable = grand_total - advance_paid

        st.markdown("---")

        # EDIT EXPANDER TO FIX CHECK-IN MISTAKES
        with st.expander("✏️ Edit Guest & Booking Details (Correct Mistakes in Rate, Name, ID, or Advance)"):
            st.info("💡 Agar check-in ke waqt koi detail galat fill ho gayi thi, to aap ise yahan update kar sakte hain:")
            with st.form(key=f"edit_form_{b_id}"):
                ec1, ec2 = st.columns(2)
                with ec1:
                    e_guest_name = st.text_input("Guest Full Name", value=guest_name)
                    e_phone = st.text_input("Mobile / Phone Number", value=g_phone if g_phone != 'N/A' else '')
                    e_id_type = st.selectbox("ID Proof Type", ["Aadhaar Card", "PAN Card", "Passport", "Driving License", "Voter ID", "Other ID"], index=0)
                    e_id_num = st.text_input("ID Proof Number", value=g_id_num if g_id_num != 'N/A' else '')
                with ec2:
                    e_rate = st.number_input("Daily Room Rate (₹)", value=float(daily_rate), min_value=0.0, step=100.0)
                    e_advance = st.number_input("Advance Amount Paid (₹)", value=float(advance_paid), min_value=0.0, step=100.0)
                    e_company = st.text_input("Company Name", value=comp_name if comp_name != 'N/A' else '')
                    e_gst = st.text_input("Company GST Number", value=comp_gst if comp_gst != 'N/A' else '')

                submit_edit = st.form_submit_button("💾 Save & Recalculate Invoice", type="primary")
                if submit_edit:
                    # Update Bookings Table
                    execute_query("""
                        UPDATE bookings 
                        SET primary_guest_name = %s, 
                            override_rate = %s, 
                            advance_amount = %s, 
                            company_name = %s, 
                            company_gst = %s 
                        WHERE booking_id = %s
                    """, (e_guest_name, e_rate, e_advance, e_company, e_gst, int(b_id)))

                    # Update Guests Table if guest_id exists
                    if pd.notnull(rec.get('guest_id')):
                        try:
                            execute_query("""
                                UPDATE guests 
                                SET primary_guest_name = %s, 
                                    phone_number = %s, 
                                    id_proof_type = %s, 
                                    id_proof_number = %s 
                                WHERE guest_id = %s
                            """, (e_guest_name, e_phone, e_id_type, e_id_num, int(rec['guest_id'])))
                        except Exception:
                            pass

                    st.success("✅ Booking details updated successfully!")
                    st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)

        # LINE-BY-LINE GUEST DETAILS & INVOICE BREAKDOWN
        col_info, col_bill = st.columns([1, 1])

        with col_info:
            st.markdown("### 👤 Guest & Check-in Details")
            st.markdown(f"""
            <div style="background-color: #1e293b; padding: 15px; border-radius: 10px; border: 1px solid #334155; font-size: 14px; line-height: 1.8;">
                <b>🚪 Room / Facility:</b> <span style="color:#38bdf8;">{facility_id}</span><br>
                <b>👤 Guest Name:</b> {guest_name}<br>
                <b>📞 Phone Number:</b> {g_phone}<br>
                <b>🪪 ID Proof:</b> {g_id_type} - <span style="color:#fde047;">{g_id_num}</span><br>
                <b>🏢 Company / GST:</b> {comp_name} ({comp_gst})<br>
                <b>📅 Check-In Date:</b> {check_in_dt.strftime('%d-%b-%Y')}<br>
                <b>⏱️ Total Stay Duration:</b> <span style="color:#4ade80;">{days_stayed} Day(s)</span><br>
                <b>🌐 Booking Source:</b> {b_source}
            </div>
            """, unsafe_allow_html=True)

        with col_bill:
            st.markdown("### 🧾 Invoice & Charge Breakdown")
            st.markdown(f"""
            <div style="background-color: #0f172a; padding: 15px; border-radius: 10px; border: 1px solid #334155; font-size: 14px; line-height: 1.8;">
                <b>🏠 Room Charges ({days_stayed} days @ ₹{daily_rate:,.0f}):</b> ₹{base_rent_total:,.2f}<br>
                <b>🍽️ Food & KOT Total:</b> ₹{food_sub:,.2f}<br>
                <b>💧 Water Bottle Charges:</b> ₹{water_sub:,.2f}<br>
                <b>📊 GST & Taxes:</b> ₹{total_tax:,.2f}<br>
                <hr style="margin: 8px 0; border-color: #334155;">
                <b>💵 Grand Total:</b> ₹{grand_total:,.2f}<br>
                <b>💳 Advance Paid:</b> <span style="color:#f87171;">- ₹{advance_paid:,.2f}</span><br>
                <hr style="margin: 8px 0; border-color: #334155;">
                <b style="font-size: 16px; color: #4ade80;">💰 Net Payable Balance: ₹{net_payable:,.2f}</b>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # PRINT SLIP & CHECKOUT BUTTONS
        c_print, c_btc, c_checkout = st.columns([1, 1, 1.2])

        with c_print:
            # Printable Guest Slip / ID Badge Option
            show_print = st.button("🖨️ Print Guest Slip / ID Badge", use_container_width=True)

        with c_btc:
            is_btc = st.checkbox("🏢 Bill to Company (BTC)")

        with c_checkout:
            do_checkout = st.button("⚡ Complete Settlement & Checkout", type="primary", use_container_width=True)

        if show_print:
            st.markdown("---")
            st.markdown("### 🖨️ Printable Registration & ID Slip")
            printable_html = f"""
            <div id="printableArea" style="background-color: #ffffff; color: #000000; padding: 25px; border-radius: 8px; font-family: Arial, sans-serif; border: 2px solid #000; max-width: 600px; margin: auto;">
                <h2 style="text-align: center; margin-bottom: 5px; color: #1e293b;">HOTEL GRAND VIEW</h2>
                <p style="text-align: center; font-size: 12px; margin-top: 0;">GUEST REGISTRATION & ID SLIP</p>
                <hr style="border: 1px solid #000;">
                <table style="width: 100%; font-size: 14px; line-height: 1.8;">
                    <tr><td><b>Booking ID:</b> #{b_id}</td><td><b>Room No:</b> {facility_id}</td></tr>
                    <tr><td><b>Guest Name:</b> {guest_name}</td><td><b>Phone:</b> {g_phone}</td></tr>
                    <tr><td><b>ID Proof Type:</b> {g_id_type}</td><td><b>ID Number:</b> {g_id_num}</td></tr>
                    <tr><td><b>Check-In Date:</b> {check_in_dt.strftime('%d-%b-%Y')}</td><td><b>Stay Days:</b> {days_stayed}</td></tr>
                    <tr><td><b>Company:</b> {comp_name}</td><td><b>GST:</b> {comp_gst}</td></tr>
                </table>
                <hr style="border: 1px dashed #000; margin-top: 15px;">
                <p style="text-align: right; margin-top: 30px;"><b>Authorized Signature:</b> _______________________</p>
            </div>
            <br>
            <div style="text-align: center;">
                <button onclick="window.print()" style="background-color: #0284c7; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold;">🖨️ Click Here to Print Slip</button>
            </div>
            """
            st.components.v1.html(printable_html, height=350, scrolling=True)

        if do_checkout:
            execute_query(f"UPDATE bookings SET status = 'Completed', check_out = CURRENT_TIMESTAMP WHERE booking_id = {int(b_id)}")
            execute_query(f"UPDATE facilities SET status = 'Dirty' WHERE facility_id = '{facility_id}'")
            
            if is_btc and comp_name != 'N/A':
                execute_query("""
                    INSERT INTO corporate_debtors (company_name, company_gst, booking_id, amount_due) 
                    VALUES (%s, %s, %s, %s)
                """, (comp_name, comp_gst if comp_gst != 'N/A' else '', int(b_id), net_payable))
            
            st.success(f"✅ Room {facility_id} checked out successfully! Status set to Dirty.")
            st.rerun()
# MODULE 7.3: HOUSEKEEPING CONTROL
elif menu == "🧹 Housekeeping & OOO Control":
    st.title("🧹 Housekeeping Inspector Panel")
    rooms_df = fetch_dataframe("SELECT facility_id, status FROM facilities ORDER BY facility_id;")
    
    col1, col2 = st.columns(2)
    with col1:
        selected_f = st.selectbox("Select Asset", rooms_df['facility_id'].tolist())
    with col2:
        new_status = st.selectbox("Set Sub-state Status", ["Clean", "Inspected", "Dirty", "OOO"])
        
    if st.button("Update Housekeeping Status"):
        execute_query("UPDATE facilities SET status = %s WHERE facility_id = %s;", (new_status, selected_f))
        log_audit_action(current_user['user_id'], "STATUS_CHANGE", facility_id=selected_f, details=f"Status set to {new_status}")
        st.success(f"Room {selected_f} updated to {new_status}!")
        st.rerun()

# MODULE 4: EXPENSES
elif menu == "💸 Operational Expenses":
    st.title("💸 Daily Operational Expenses")
    with st.form("expense_form"):
        cat = st.selectbox("Category", ["Diesel", "Cleaning Stuff", "Pantry Food", "Salaries", "Others"])
        amt = st.number_input("Amount (₹)", min_value=1.0)
        desc = st.text_input("Description")
        if st.form_submit_button("Log Expense"):
            add_expense_with_inventory_sync(cat, amt, desc, current_user['user_id'])
            st.success("Expense Recorded!")
            
    if user_perms['can_view_financials']:
        st.subheader("Global Expense Summary (Manager / Admin Access)")
        st.dataframe(fetch_dataframe("SELECT * FROM expenses ORDER BY expense_id DESC;"))

# MODULE 1 & 7: AUDIT LOGS & NIGHT AUDIT
elif menu == "📊 Audit Logs & Night Audit":
    st.title("📊 System Audit Trail & End of Day Audit")
    if st.button("Run Night Audit Program"):
        run_night_audit(current_user['user_id'])
        st.success("Night Audit execution complete!")
        
    if user_perms['can_view_financials']:
        st.subheader("System Action Audit Logs")
        st.dataframe(fetch_dataframe("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT 50;"))

# ==================== ADVANCE BOOKING SCHEDULER (PREMIUM DASHBOARD LAYOUT) ====================
elif menu == "📅 Advance Booking Scheduler":
    st.subheader("📅 Schedule Advance & Upcoming Bookings")
    st.caption("Manage upcoming stays, lock multiple rooms simultaneously, and prevent double-booking clashes.")

    # Fetch Available Rooms List
    rooms_data = fetch_dataframe("SELECT facility_id, facility_type, base_mrp FROM facilities ORDER BY facility_id;")
    room_list = [f"{row['facility_id']} ({row['facility_type']})" for _, row in rooms_data.iterrows()] if rooms_data is not None else []

    # CARD 1: STAY & ROOM ALLOCATION
    with st.container(border=True):
        st.markdown("### 🛏️ Step 1: Stay & Room Allocation")
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            selected_rooms = st.multiselect(
                "Select Room(s) / Facility (Multiple Allowed) *:", 
                options=room_list,
                default=[room_list[0]] if room_list else [],
                help="You can select multiple rooms at once for group bookings."
            )
        with c2:
            check_in_date = st.date_input("Check-In Date *:", date.today())
        with c3:
            check_out_date = st.date_input("Check-Out Date *:", date.today() + timedelta(days=1))

    st.write("")

    # CARD 2: GUEST & REFERENCE DETAILS
    with st.container(border=True):
        st.markdown("### 👤 Step 2: Primary Guest & Reference Details")
        g1, g2, g3 = st.columns(3)
        with g1:
            guest_name = st.text_input("Primary Guest Name *:", placeholder="e.g. Rahul Sharma")
        with g2:
            mobile_no = st.text_input("Mobile Number *:", placeholder="e.g. 9876543210")
        with g3:
            purpose_visit = st.selectbox("Purpose / Source:", ["Business", "Tourist", "Personal", "MakeMyTrip / OTA", "Corporate / Referral", "Other"])

    st.write("")

    # CARD 3: PAYMENT & BOOKING NOTES
    with st.container(border=True):
        st.markdown("### 📝 Step 3: Payment, Agreed Rate & Booking Notes")
        p1, p2 = st.columns(2)
        with p1:
            advance_amount = st.number_input("Advance Payment Received (₹):", min_value=0.0, step=100.0, value=0.0)
            payment_mode = st.selectbox("Payment Mode:", ["Cash", "UPI / QR", "Card", "Bank Transfer", "Pay at Hotel"])
        with p2:
            booking_notes = st.text_area(
                "Booking Notes & Deal Details (Rate / Reference / Demands):",
                placeholder="e.g. Room booked @ ₹2200/night. Came via Agent Suresh. Extra bed requested.",
                height=100
            )

    st.write("")
    
    # PREMIUM ACTION BUTTON
    submit_btn = st.button("🔒 Confirm & Lock Booking(s)", type="primary", use_container_width=True)

    if submit_btn:
        selected_facility_ids = [r.split()[0] for r in selected_rooms] if selected_rooms else []

        if not selected_facility_ids:
            st.warning("⚠️ Kripya kam se kam ek room select karein!")
        elif not guest_name or not mobile_no:
            st.warning("⚠️ Kripya Guest Name aur Mobile Number zaroor bharein!")
        elif check_out_date <= check_in_date:
            st.error("❌ Check-Out Date hamesha Check-In Date ke baad honi chahiye!")
        else:
            # 1. Multi-Room Double Booking Clash Check Loop
            clashing_rooms = []
            for fid in selected_facility_ids:
                clash_check = fetch_dataframe(f"""
                    SELECT booking_id FROM bookings 
                    WHERE facility_id = '{fid}' 
                      AND status IN ('Active', 'Checked-In', 'Scheduled')
                      AND NOT (check_out <= '{check_in_date}' OR check_in >= '{check_out_date}');
                """)
                if clash_check is not None and len(clash_check) > 0:
                    clashing_rooms.append(fid)

            if len(clashing_rooms) > 0:
                st.error(f"❌ ALREADY BOOKED! Room(s) {', '.join(clashing_rooms)} selected dates ({check_in_date} se {check_out_date}) me pehle se booked hain. Kripya dusra room select karein.")
            else:
                # Merge Purpose and Notes safely
                full_purpose = f"{purpose_visit}"
                if booking_notes.strip():
                    full_purpose += f" | Notes: {booking_notes.strip()}"
                
                # Sanitize SQL strings
                guest_name_clean = guest_name.replace("'", "''")
                full_purpose_clean = full_purpose.replace("'", "''")

                guest_id_new = f"G-{int(time.time())}"

                # Insert Guest Record
                execute_query(f"""
                    INSERT INTO guests (guest_id, primary_guest_name, mobile_number, purpose_of_visit)
                    VALUES ('{guest_id_new}', '{guest_name_clean}', '{mobile_no}', '{full_purpose_clean}');
                """)

                # Insert Booking for EACH selected room
                for idx, fid in enumerate(selected_facility_ids):
                    booking_id_new = f"BK-{int(time.time())}-{idx+1}"
                    adv_paid_room = advance_amount if len(selected_facility_ids) == 1 else (advance_amount / len(selected_facility_ids))

                    execute_query(f"""
                        INSERT INTO bookings (booking_id, facility_id, guest_id, check_in, check_out, advance_paid, payment_mode, status)
                        VALUES ('{booking_id_new}', '{fid}', '{guest_id_new}', '{check_in_date}', '{check_out_date}', {adv_paid_room}, '{payment_mode}', 'Scheduled');
                    """)

                st.success(f"✅ Success! Room(s) {', '.join(selected_facility_ids)} successfully locked for {guest_name} from {check_in_date} to {check_out_date}.")
                st.balloons()