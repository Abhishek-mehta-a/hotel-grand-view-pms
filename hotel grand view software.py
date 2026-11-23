import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
menu = None
from views.checkin import render_checkin_page
from views.room_matrix import render_room_matrix_page
from views.room_service_kot import render_room_service_kot_page
from views.checkout_gst_billing import render_checkout_billing_page
from views.audit_night_audit import render_audit_night_audit_page, render_audit_night_audit_page
from views.housekeeping_ooo_control import render_housekeeping_ooo_control_page
from views.operational_expenses import render_operational_expenses_page
from views.advance_booking import render_advance_booking_page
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
    /* Zero White-Flash / No Screen Dimming on Click */
    [data-stale="true"],
    .stale-element,
    [data-testid="stAppViewBlockContainer"] {
        opacity: 1 !important;
        transition: none !important;
    }
    [data-testid="stStatusWidget"] {
        visibility: hidden !important;
    }
    /* Sleek Rectangular Date Navigator & Top Controls (38px Uniform Height) */
    
    }
    .st-key-prev_day_btn button:hover,
    .st-key-next_day_btn button:hover,
    .st-key-today_btn button:hover,
    [data-testid="stMain"] [data-testid="stPopover"] > button:hover {
        background-color: #F8FAFC !important;
        border-color: #0284C7 !important;
        color: #0284C7 !important;
    }[data-testid="stMain"] .st-key-prev_day_btn button,
[data-testid="stMain"] .st-key-next_day_btn button,
[data-testid="stMain"] .st-key-today_btn button,
[data-testid="stMain"] [data-testid="stPopover"] > button {
    height: 36px !important;
    min-height: 36px !important;
    padding: 0px 4px !important;
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 5px !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
}
    [data-testid="stDateInput"] > div > div {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 6px !important;
        height: 38px !important;
        min-height: 38px !important;
    }
    [data-testid="stDateInput"] input {
        color: #0F172A !important;
        font-weight: 600 !important;
        text-align: center !important;
    }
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
    render_room_matrix_page()
   
    # module 3: guest check-in
elif menu == "🔑 Guest Check-In":
    render_checkin_page(current_user, user_perms)
    # st.title("🔑 Detailed Guest Onboarding & Room Assignment")

    # inspected_rooms = fetch_dataframe("""
    #     SELECT facility_id, facility_type, base_mrp 
    #     FROM facilities 
    #     WHERE status IN ('Inspected', 'Clean') 
    #     ORDER BY facility_id ASC;
    # """)

    # if inspected_rooms.empty:
    #     st.warning("⚠️ Koi bhi 'Inspected' ya 'Clean' room available nahi hai check-in ke liye.")
    # else:
    #     with st.form("checkin_form", clear_on_submit=False):
    #         col1, col2 = st.columns(2)

    #         # --- COLUMN 1: Room, Financials & Stay Details ---
    #         with col1:
    #             st.subheader("💳 Room & Payment Details")
                
    #             selected_rooms = st.multiselect(
    #                 "Select Inspected Room/Venue *",
    #                 options=inspected_rooms['facility_id'].tolist(),
    #                 placeholder="Ek ya multiple rooms choose karein..."
    #             )

    #             booking_source = st.selectbox(
    #                 "🌐 Booking Source / Channel *",
    #                 options=["Direct / Walk-In", "MakeMyTrip (MMT)", "Goibibo", "Agoda", "Booking.com", "Phone Booking", "Corporate"],
    #                 index=0
    #             )

    #             special_notes = st.text_area(
    #                 "📌 Special Notes / Guest Remarks (Optional)",
    #                 placeholder="e.g. Extra mattress needed, Late check-out requested..."
    #             )

    #             if selected_rooms:
    #                 total_mrp = float(inspected_rooms[inspected_rooms['facility_id'].isin(selected_rooms)]['base_mrp'].sum())
    #                 st.info(f"💡 Combined Base MRP ({len(selected_rooms)} Rooms): ₹{total_mrp:.2f}/day")
    #             else:
    #                 total_mrp = 0.0

    #             custom_rate = st.number_input("Customized Overridden Rate (₹ Total per day)", value=float(total_mrp), min_value=0.0, step=100.0)

    #             # Permission check
    #             can_override = user_perms.get('can_override_price', True) if 'user_perms' in locals() else True
    #             if custom_rate != total_mrp and not can_override:
    #                 st.error("⚠️ Aapke account par price override permission disabled hai.")

    #             col_pay1, col_pay2 = st.columns(2)
    #             with col_pay1:
    #                 advance_paid = st.number_input("Advance Paid (₹)", min_value=0.0, value=0.0, step=100.0)
    #             with col_pay2:
    #                 payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI / Online", "Card", "Bank Transfer"])

    #             expected_checkout = st.date_input("Expected Check-Out Date (Optional)", value=None)

    #         # --- COLUMN 2: Guest Profile & Documents ---
    #         with col2:
    #             st.subheader("👤 Guest Information")

    #             primary_guest_name = st.text_input("Primary Guest Name *", placeholder="Enter Full Name")
    #             additional_guests = st.text_area("Additional Guest Names & Details (Optional)", placeholder="Saath me rehne waale doosre guests ke naam...")

    #             col_g1, col_g2 = st.columns(2)
    #             with col_g1:
    #                 father_husband_name = st.text_input("Father / Husband Name")
    #                 age = st.number_input("Age", min_value=1, max_value=120, value=30)
    #             with col_g2:
    #                 mobile_no = st.text_input("Mobile Number *", placeholder="10 Digit Number")
    #                 purpose_of_visit = st.selectbox("Purpose of Visit", ["Business", "Leisure", "Marriage / Event", "Official", "Other"])

    #             uploaded_docs = st.file_uploader(
    #                 "Upload ID Documents (Aadhaar/Passport/Driving License)",
    #                 accept_multiple_files=True,
    #                 type=["png", "jpg", "jpeg", "pdf"]
    #             )

    #         st.divider()

    #         # --- COLUMN 3: Address & Corporate Info (Full Width) ---
    #         st.subheader("📍 Travel & Corporate Details (Optional)")
    #         col_a1, col_a2, col_a3 = st.columns(3)

    #         with col_a1:
    #             full_address = st.text_area("Full Address Tracking", height=100)
    #         with col_a2:
    #             origin = st.text_input("Place of Origin (Coming From)")
    #             destination = st.text_input("Place of Destination (Going To)")
    #         with col_a3:
    #             company_name = st.text_input("Company Name (Corporate)")
    #             company_gst = st.text_input("Company GSTIN")

    #         submit_button = st.form_submit_button("🚀 Complete Check-In", use_container_width=True, type="primary")

    #         if submit_button:
    #             if not selected_rooms:
    #                 st.error("⚠️ Kam se kam ek room select karna zaroori hai!")
    #             elif not primary_guest_name or not mobile_no:
    #                 st.error("⚠️ Primary Guest Name aur Mobile Number mandatory hain!")
    #             else:
    #                 try:
    #                     import time, os
    #                     timestamp = int(time.time())
    #                     guest_id = f"GST-{timestamp}"

    #                     # Document Upload Handling
    #                     doc_paths = []
    #                     if uploaded_docs:
    #                         os.makedirs("uploads", exist_ok=True)
    #                         for doc in uploaded_docs:
    #                             file_path = os.path.join("uploads", f"{timestamp}_{doc.name}")
    #                             with open(file_path, "wb") as f:
    #                                 f.write(doc.getbuffer())
    #                             doc_paths.append(file_path)

    #                     doc_paths_str = ",".join(doc_paths) if doc_paths else ""

    #                     # 1. Primary Guest Profile Save
    #                     execute_query("""
    #                         INSERT INTO guests (
    #                             guest_id, primary_guest_name, additional_guests, father_husband_name,
    #                             age, mobile_no, full_address, origin, destination,
    #                             company_name, company_gst, purpose_of_visit, id_proof_paths
    #                         ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    #                     """, (
    #                         guest_id, primary_guest_name, additional_guests, father_husband_name,
    #                         age, mobile_no, full_address, origin, destination,
    #                         company_name, company_gst, purpose_of_visit, doc_paths_str
    #                     ))

    #                     # 2. Per-Room Booking & Status Update Loop
    #                     num_rooms = len(selected_rooms)
    #                     per_room_rate = custom_rate / num_rooms if num_rooms > 0 else 0
    #                     per_room_advance = advance_paid / num_rooms if num_rooms > 0 else 0

    #                     for r_id in selected_rooms:
    #                         b_id = int(f"{r_id}{int(time.time()) % 10000}")
    #                         execute_query("""
    #                             INSERT INTO bookings (
    #                                 booking_id, facility_id, guest_id, check_in, expected_check_out,
    #                                 status, booking_source, rate_applied, advance_amount, payment_mode, notes
    #                             ) VALUES (%s, %s, %s, NOW(), %s, 'Active', %s, %s, %s, %s, %s);
    #                         """, (
    #                             b_id, r_id, guest_id, 
    #                             expected_checkout if expected_checkout else None,
    #                             booking_source, per_room_rate, per_room_advance, payment_mode, special_notes
    #                         ))

    #                         # Room Status 'Occupied' karein
    #                         execute_query(f"UPDATE facilities SET status = 'Occupied' WHERE facility_id = '{r_id}';")

    #                     st.success(f"✅ Check-In Successful! Guest '{primary_guest_name}' allocated to Room(s): {', '.join(selected_rooms)}")
    #                     time.sleep(1)
    #                     st.session_state['menu'] = "📊 Live Room Matrix Grid"
    #                     st.rerun()

    #                 except Exception as e:
    #                     st.error(f"❌ Error during check-in: {e}")

# MODULE 6: ROOM SERVICE & KOT
elif menu == "🍽️ Room Service & KOT":
    render_room_service_kot_page(current_user)
    # st.title("🍽️ Active Room Service Operations")
    # active_b = fetch_dataframe("""
    #     SELECT b.booking_id, b.facility_id, g.primary_guest_name 
    #     FROM bookings b JOIN guests g ON b.guest_id = g.guest_id 
    #     WHERE b.status = 'Active';
    # """)
    # if active_b.empty:
    #     st.info("Koi active check-in room nahi hai.")
    # else:
    #     selected_b_id = st.selectbox("Select Active Room", active_b['booking_id'].tolist(), format_func=lambda x: f"Room {active_b[active_b['booking_id']==x]['facility_id'].values[0]} ({active_b[active_b['booking_id']==x]['primary_guest_name'].values[0]})")
        
    #     tab1, tab2 = st.tabs(["Add Food KOT", "Add Water Bottles"])
    #     with tab1:
    #         kot_num = st.text_input("KOT Ticket Number", value=f"KOT-{int(datetime.now().timestamp())}")
    #         item = st.text_input("Item Name")
    #         qty = st.number_input("Qty", value=1, min_value=1)
    #         price = st.number_input("Item Price (₹)", value=100)
    #         if st.button("Submit KOT"):
    #             add_kot_order(selected_b_id, kot_num, [{"item": item, "qty": qty, "price": price}], qty * price, current_user['user_id'])
    #             st.success("KOT Added to Room Ledger!")
        
    #     with tab2:
    #         w_qty = st.number_input("Water Bottles Quantity", min_value=1, value=2)
    #         if st.button("Add Water Bottles"):
    #             add_water_bottles(selected_b_id, w_qty, 20, current_user['user_id'])
    #             st.success(f"{w_qty} Water Bottles added!")

# MODULE 8: CHECKOUT & GST BILLING
elif "Checkout" in menu:
    render_checkout_billing_page(current_user, user_perms)
#     st.title("💳 Instant Checkout, Guest Edit & Billing Control")

#     # Fetch active bookings with facility base rate fallback
#     active_b = fetch_dataframe("""
#         SELECT 
#             b.*,
#             f.base_mrp
#         FROM bookings b
#         LEFT JOIN facilities f ON LOWER(TRIM(b.facility_id)) = LOWER(TRIM(f.facility_id))
#         WHERE UPPER(TRIM(b.status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED')
#         ORDER BY b.facility_id ASC;
#     """)

#     if active_b.empty:
#         st.info("ℹ️ Abhi koi active/occupied room checkout ke liye available nahi hai.")
#     else:
#         # 🔥 Case-insensitive Column Extractor to fix N/A issue forever
#         def get_val(r, possible_cols, default="N/A"):
#             for col in r.index:
#                 if str(col).lower().strip() in possible_cols:
#                     val = r[col]
#                     if pd.notnull(val) and str(val).strip() not in ['', 'None', 'nan', 'null']:
#                         return str(val).strip()
#             return default

#         booking_options = {}
#         for _, row in active_b.iterrows():
#             g_n = get_val(row, ['primary_guest_name', 'guest_name', 'name', 'customer_name'], "Guest")
#             f_id = get_val(row, ['facility_id', 'room_no', 'room_number'], "N/A")
#             b_id = row.get('booking_id')
#             booking_options[f"Room {f_id} - {g_n} (Booking #{b_id})"] = b_id
        
#         selected_label = st.selectbox("🎯 Select Room for Checkout:", list(booking_options.keys()))
#         b_id = booking_options[selected_label]
#         rec = active_b[active_b['booking_id'] == b_id].iloc[0]

#         # Extract values directly from bookings table (fallback to guests table if needed)
#         guest_name = get_val(rec, ['primary_guest_name', 'guest_name', 'name', 'customer_name'], "Guest")
#         g_phone = get_val(rec, ['phone_number', 'phone', 'mobile', 'contact'], "N/A")
#         g_id_type = get_val(rec, ['id_proof_type', 'id_type', 'proof_type'], "Aadhaar / ID")
#         g_id_num = get_val(rec, ['id_proof_number', 'id_number', 'proof_number'], "N/A")
#         comp_name = get_val(rec, ['company_name', 'company'], "N/A")
#         comp_gst = get_val(rec, ['company_gst', 'gst_number', 'gstin'], "N/A")
#         b_source = get_val(rec, ['booking_source', 'source'], "Direct / Walk-In")
#         facility_id = get_val(rec, ['facility_id', 'room_no'], "N/A")

#         # Fallback to guests table if phone/ID missing
#         if (g_phone == "N/A" or g_id_num == "N/A") and 'guest_id' in rec.index and pd.notnull(rec['guest_id']):
#             try:
#                 g_df = fetch_dataframe(f"SELECT * FROM guests WHERE guest_id = {int(rec['guest_id'])}")
#                 if not g_df.empty:
#                     g_rec = g_df.iloc[0]
#                     if g_phone == "N/A":
#                         g_phone = get_val(g_rec, ['phone_number', 'phone', 'mobile', 'contact'], "N/A")
#                     if g_id_num == "N/A":
#                         g_id_num = get_val(g_rec, ['id_proof_number', 'id_number', 'proof_number'], "N/A")
#                     if g_id_type == "Aadhaar / ID":
#                         g_id_type = get_val(g_rec, ['id_proof_type', 'id_type', 'proof_type'], "Aadhaar / ID")
#             except Exception:
#                 pass

#         # Tariff Rate Math
#         override_r = float(rec.get('override_rate', 0.0)) if pd.notnull(rec.get('override_rate')) else 0.0
#         base_mrp_r = float(rec.get('base_mrp', 0.0)) if pd.notnull(rec.get('base_mrp')) else 0.0
#         daily_rate = override_r if override_r > 0 else base_mrp_r
#         advance_paid = float(rec.get('advance_amount', 0.0)) if pd.notnull(rec.get('advance_amount')) else 0.0

#         # Stay Duration
#         try:
#             check_in_dt = pd.to_datetime(rec.get('check_in')).date()
#         except Exception:
#             check_in_dt = datetime.now().date()
            
#         today_dt = datetime.now().date()
#         days_stayed = max((today_dt - check_in_dt).days, 1)

#         # Auxiliary Charges
#         kot_df = fetch_dataframe(f"SELECT SUM(net_total) as total FROM kot_orders WHERE booking_id = {int(b_id)}")
#         food_sub = float(kot_df.iloc[0]['total']) if not kot_df.empty and pd.notnull(kot_df.iloc[0]['total']) else 0.0

#         water_df = fetch_dataframe(f"SELECT SUM(total_cost) as total FROM water_bottle_logs WHERE booking_id = {int(b_id)}")
#         water_sub = float(water_df.iloc[0]['total']) if not water_df.empty and pd.notnull(water_df.iloc[0]['total']) else 0.0

#         base_rent_total = daily_rate * days_stayed
        
#         # 🔥 TAX MODIFICATION: 5% GST calculated strictly ONLY on Room Rent (Food & Water Excluded)
#         total_tax = round(base_rent_total * 0.05, 2)

#         grand_total = base_rent_total + food_sub + water_sub + total_tax
#         net_payable = grand_total - advance_paid

#         st.markdown("---")

#         # Edit Section to Fix Check-in Mistakes
#         with st.expander("✏️ Edit Guest & Booking Details (Correct Mistakes in Rate, Name, Phone, ID)"):
#             st.info("💡 Agar check-in ke waqt koi detail missing ya galat entry hui thi, yahan se update karein:")
#             with st.form(key=f"edit_form_{b_id}"):
#                 ec1, ec2 = st.columns(2)
#                 with ec1:
#                     e_guest_name = st.text_input("Guest Full Name", value=guest_name)
#                     e_phone = st.text_input("Mobile / Phone Number", value=g_phone if g_phone != 'N/A' else '')
#                     e_id_type = st.selectbox("ID Proof Type", ["Aadhaar Card", "PAN Card", "Passport", "Driving License", "Voter ID", "Other ID"])
#                     e_id_num = st.text_input("ID Proof Number", value=g_id_num if g_id_num != 'N/A' else '')
#                 with ec2:
#                     e_rate = st.number_input("Daily Room Rate (₹)", value=float(daily_rate), min_value=0.0, step=100.0)
#                     e_advance = st.number_input("Advance Amount Paid (₹)", value=float(advance_paid), min_value=0.0, step=100.0)
#                     e_company = st.text_input("Company Name", value=comp_name if comp_name != 'N/A' else '')
#                     e_gst = st.text_input("Company GST Number", value=comp_gst if comp_gst != 'N/A' else '')

#                 if st.form_submit_button("💾 Save & Update Details", type="primary"):
#                     execute_query("""
#                         UPDATE bookings 
#                         SET primary_guest_name = %s, 
#                             phone_number = %s,
#                             id_proof_type = %s,
#                             id_proof_number = %s,
#                             override_rate = %s, 
#                             advance_amount = %s, 
#                             company_name = %s, 
#                             company_gst = %s 
#                         WHERE booking_id = %s
#                     """, (e_guest_name, e_phone, e_id_type, e_id_num, e_rate, e_advance, e_company, e_gst, int(b_id)))
#                     st.success("✅ Details updated successfully!")
#                     st.rerun()

#         st.markdown("<br>", unsafe_allow_html=True)

#         col_info, col_bill = st.columns([1, 1])

#         with col_info:
#             st.markdown("### 👤 Guest & Check-in Details")
#             st.markdown(f"""
#             <div style="background-color: #1e293b; padding: 15px; border-radius: 10px; border: 1px solid #334155; font-size: 14px; line-height: 1.8;">
#                 <b>🚪 Room / Facility:</b> <span style="color:#38bdf8;">{facility_id}</span><br>
#                 <b>👤 Guest Name:</b> {guest_name}<br>
#                 <b>📞 Phone Number:</b> {g_phone}<br>
#                 <b>🪪 ID Proof:</b> {g_id_type} - <span style="color:#fde047;">{g_id_num}</span><br>
#                 <b>🏢 Company / GST:</b> {comp_name} ({comp_gst})<br>
#                 <b>📅 Check-In Date:</b> {check_in_dt.strftime('%d-%b-%Y')}<br>
#                 <b>⏱️ Total Stay Duration:</b> <span style="color:#4ade80;">{days_stayed} Day(s)</span><br>
#                 <b>🌐 Booking Source:</b> {b_source}
#             </div>
#             """, unsafe_allow_html=True)

#         with col_bill:
#             st.markdown("### 🧾 Invoice & Charge Breakdown")
#             st.markdown(f"""
#             <div style="background-color: #0f172a; padding: 15px; border-radius: 10px; border: 1px solid #334155; font-size: 14px; line-height: 1.8;">
#                 <b>🏠 Room Charges ({days_stayed} days @ ₹{daily_rate:,.0f}):</b> ₹{base_rent_total:,.2f}<br>
#                 <b>🍽️ Food & KOT Total:</b> ₹{food_sub:,.2f}<br>
#                 <b>💧 Water Bottle Charges:</b> ₹{water_sub:,.2f}<br>
#                 <b>📊 GST & Taxes (5% on Room Rent):</b> ₹{total_tax:,.2f}<br>
#                 <hr style="margin: 8px 0; border-color: #334155;">
#                 <b>💵 Grand Total:</b> ₹{grand_total:,.2f}<br>
#                 <b>💳 Advance Paid:</b> <span style="color:#f87171;">- ₹{advance_paid:,.2f}</span><br>
#                 <hr style="margin: 8px 0; border-color: #334155;">
#                 <b style="font-size: 16px; color: #4ade80;">💰 Net Payable Balance: ₹{net_payable:,.2f}</b>
#             </div>
#             """, unsafe_allow_html=True)

#         st.markdown("<br>", unsafe_allow_html=True)

#         c_print, c_btc, c_checkout = st.columns([1, 1, 1.2])

#         with c_print:
#             show_print = st.button("🖨️ Print Guest Slip / ID Badge", use_container_width=True)

#         with c_btc:
#             is_btc = st.checkbox("🏢 Bill to Company (BTC)")

#         with c_checkout:
#             do_checkout = st.button("⚡ Complete Settlement & Checkout", type="primary", use_container_width=True)

#         if show_print:
#             st.markdown("---")
#             printable_html = f"""
#             <div id="printableArea" style="background-color: #ffffff; color: #000000; padding: 25px; border-radius: 8px; font-family: Arial, sans-serif; border: 2px solid #000; max-width: 600px; margin: auto;">
#                 <h2 style="text-align: center; margin-bottom: 5px; color: #1e293b;">HOTEL GRAND VIEW</h2>
#                 <p style="text-align: center; font-size: 12px; margin-top: 0;">GUEST REGISTRATION & ID SLIP</p>
#                 <hr style="border: 1px solid #000;">
#                 <table style="width: 100%; font-size: 14px; line-height: 1.8;">
#                     <tr><td><b>Booking ID:</b> #{b_id}</td><td><b>Room No:</b> {facility_id}</td></tr>
#                     <tr><td><b>Guest Name:</b> {guest_name}</td><td><b>Phone:</b> {g_phone}</td></tr>
#                     <tr><td><b>ID Proof Type:</b> {g_id_type}</td><td><b>ID Number:</b> {g_id_num}</td></tr>
#                     <tr><td><b>Check-In Date:</b> {check_in_dt.strftime('%d-%b-%Y')}</td><td><b>Stay Days:</b> {days_stayed}</td></tr>
#                     <tr><td><b>Company:</b> {comp_name}</td><td><b>GST:</b> {comp_gst}</td></tr>
#                 </table>
#                 <hr style="border: 1px dashed #000; margin-top: 15px;">
#                 <p style="text-align: right; margin-top: 30px;"><b>Authorized Signature:</b> _______________________</p>
#             </div>
#             <br>
#             <div style="text-align: center;">
#                 <button onclick="window.print()" style="background-color: #0284c7; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold;">🖨️ Print Slip</button>
#             </div>
#             """
#             st.components.v1.html(printable_html, height=350, scrolling=True)

#         if do_checkout:
#             execute_query(f"UPDATE bookings SET status = 'Completed', check_out = CURRENT_TIMESTAMP WHERE booking_id = {int(b_id)}")
#             execute_query(f"UPDATE facilities SET status = 'Dirty' WHERE facility_id = '{facility_id}'")
            
#             if is_btc and comp_name != 'N/A':
#                 execute_query("""
#                     INSERT INTO corporate_debtors (company_name, company_gst, booking_id, amount_due) 
#                     VALUES (%s, %s, %s, %s)
#                 """, (comp_name, comp_gst if comp_gst != 'N/A' else '', int(b_id), net_payable))
            
#             st.success(f"✅ Room {facility_id} checked out successfully! Status set to Dirty.")
#             st.rerun()
# MODULE 7.3: HOUSEKEEPING CONTROL
elif menu == "🧹 Housekeeping & OOO Control":
    render_housekeeping_ooo_control_page(current_user, user_perms)
    # st.title("🧹 Housekeeping Inspector Panel")
    # rooms_df = fetch_dataframe("SELECT facility_id, status FROM facilities ORDER BY facility_id;")
    
    # col1, col2 = st.columns(2)
    # with col1:
    #     selected_f = st.selectbox("Select Asset", rooms_df['facility_id'].tolist())
    # with col2:
    #     new_status = st.selectbox("Set Sub-state Status", ["Clean", "Inspected", "Dirty", "OOO"])
        
    # if st.button("Update Housekeeping Status"):
    #     execute_query("UPDATE facilities SET status = %s WHERE facility_id = %s;", (new_status, selected_f))
    #     log_audit_action(current_user['user_id'], "STATUS_CHANGE", facility_id=selected_f, details=f"Status set to {new_status}")
    #     st.success(f"Room {selected_f} updated to {new_status}!")
    #     st.rerun()

# MODULE 4: EXPENSES
elif menu == "💸 Operational Expenses":
    render_operational_expenses_page(current_user, user_perms)
    # if st.form_submit_button("Log Expense"):
    #         add_expense_with_inventory_sync(cat, amt, desc, current_user['user_id'])
    #         st.success("Expense Recorded!")
            
    # if user_perms['can_view_financials']:
    #     st.subheader("Global Expense Summary (Manager / Admin Access)")
    #     st.dataframe(fetch_dataframe("SELECT * FROM expenses ORDER BY expense_id DESC;"))

# MODULE 1 & 7: AUDIT LOGS & NIGHT AUDIT
elif menu == "📊 Audit Logs & Night Audit":
    render_audit_night_audit_page(current_user, user_perms)
    # st.title("📊 System Audit Trail & End of Day Audit")
    # if st.button("Run Night Audit Program"):
    #     run_night_audit(current_user['user_id'])
    #     st.success("Night Audit execution complete!")
        
    # if user_perms['can_view_financials']:
    #     st.subheader("System Action Audit Logs")
    #     st.dataframe(fetch_dataframe("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT 50;"))

# ==================== ADVANCE BOOKING SCHEDULER (PREMIUM DASHBOARD LAYOUT) ====================
elif menu == "📅 Advance Booking Scheduler":
    render_advance_booking_page(current_user)
    # st.subheader("📅 Schedule Advance & Upcoming Bookings")
    # st.caption("Manage upcoming stays, lock multiple rooms simultaneously, and prevent double-booking clashes.")

    # # Fetch Available Rooms List
    # rooms_data = fetch_dataframe("SELECT facility_id, facility_type, base_mrp FROM facilities ORDER BY facility_id;")
    # room_list = [f"{row['facility_id']} ({row['facility_type']})" for _, row in rooms_data.iterrows()] if rooms_data is not None else []

    # # CARD 1: STAY & ROOM ALLOCATION
    # with st.container(border=True):
    #     st.markdown("### 🛏️ Step 1: Stay & Room Allocation")
    #     c1, c2, c3 = st.columns([2, 1, 1])
    #     with c1:
    #         selected_rooms = st.multiselect(
    #             "Select Room(s) / Facility (Multiple Allowed) *:", 
    #             options=room_list,
    #             default=[room_list[0]] if room_list else [],
    #             help="You can select multiple rooms at once for group bookings."
    #         )
    #     with c2:
    #         check_in_date = st.date_input("Check-In Date *:", date.today())
    #     with c3:
    #         check_out_date = st.date_input("Check-Out Date *:", date.today() + timedelta(days=1))

    # st.write("")

    # # CARD 2: GUEST & REFERENCE DETAILS
    # with st.container(border=True):
    #     st.markdown("### 👤 Step 2: Primary Guest & Reference Details")
    #     g1, g2, g3 = st.columns(3)
    #     with g1:
    #         guest_name = st.text_input("Primary Guest Name *:", placeholder="e.g. Rahul Sharma")
    #     with g2:
    #         mobile_no = st.text_input("Mobile Number *:", placeholder="e.g. 9876543210")
    #     with g3:
    #         purpose_visit = st.selectbox("Purpose / Source:", ["Business", "Tourist", "Personal", "MakeMyTrip / OTA", "Corporate / Referral", "Other"])

    # st.write("")

    # # CARD 3: PAYMENT & BOOKING NOTES
    # with st.container(border=True):
    #     st.markdown("### 📝 Step 3: Payment, Agreed Rate & Booking Notes")
    #     p1, p2 = st.columns(2)
    #     with p1:
    #         advance_amount = st.number_input("Advance Payment Received (₹):", min_value=0.0, step=100.0, value=0.0)
    #         payment_mode = st.selectbox("Payment Mode:", ["Cash", "UPI / QR", "Card", "Bank Transfer", "Pay at Hotel"])
    #     with p2:
    #         booking_notes = st.text_area(
    #             "Booking Notes & Deal Details (Rate / Reference / Demands):",
    #             placeholder="e.g. Room booked @ ₹2200/night. Came via Agent Suresh. Extra bed requested.",
    #             height=100
    #         )

    # st.write("")
    
    # # PREMIUM ACTION BUTTON
    # submit_btn = st.button("🔒 Confirm & Lock Booking(s)", type="primary", use_container_width=True)

    # if submit_btn:
    #     selected_facility_ids = [r.split()[0] for r in selected_rooms] if selected_rooms else []

    #     if not selected_facility_ids:
    #         st.warning("⚠️ Kripya kam se kam ek room select karein!")
    #     elif not guest_name or not mobile_no:
    #         st.warning("⚠️ Kripya Guest Name aur Mobile Number zaroor bharein!")
    #     elif check_out_date <= check_in_date:
    #         st.error("❌ Check-Out Date hamesha Check-In Date ke baad honi chahiye!")
    #     else:
    #         # 1. Multi-Room Double Booking Clash Check Loop
    #         clashing_rooms = []
    #         for fid in selected_facility_ids:
    #             clash_check = fetch_dataframe(f"""
    #                 SELECT booking_id FROM bookings 
    #                 WHERE facility_id = '{fid}' 
    #                   AND status IN ('Active', 'Checked-In', 'Scheduled')
    #                   AND NOT (check_out <= '{check_in_date}' OR check_in >= '{check_out_date}');
    #             """)
    #             if clash_check is not None and len(clash_check) > 0:
    #                 clashing_rooms.append(fid)

    #         if len(clashing_rooms) > 0:
    #             st.error(f"❌ ALREADY BOOKED! Room(s) {', '.join(clashing_rooms)} selected dates ({check_in_date} se {check_out_date}) me pehle se booked hain. Kripya dusra room select karein.")
    #         else:
    #             # Merge Purpose and Notes safely
    #             full_purpose = f"{purpose_visit}"
    #             if booking_notes.strip():
    #                 full_purpose += f" | Notes: {booking_notes.strip()}"
                
    #             # Sanitize SQL strings
    #             guest_name_clean = guest_name.replace("'", "''")
    #             full_purpose_clean = full_purpose.replace("'", "''")

    #             guest_id_new = f"G-{int(time.time())}"

    #             # Insert Guest Record
    #             execute_query(f"""
    #                 INSERT INTO guests (guest_id, primary_guest_name, mobile_no, purpose_of_visit)
    #                 VALUES ('{guest_id_new}', '{guest_name_clean}', '{mobile_no}', '{full_purpose_clean}');
    #             """)

    #             # Insert Booking for EACH selected room
    #             for idx, fid in enumerate(selected_facility_ids):
    #                 booking_id_new = f"BK-{int(time.time())}-{idx+1}"
    #                 adv_paid_room = advance_amount if len(selected_facility_ids) == 1 else (advance_amount / len(selected_facility_ids))

    #                 execute_query(f"""
    #                     INSERT INTO bookings (booking_id, facility_id, guest_id, check_in, check_out, advance_paid, payment_mode, status)
    #                     VALUES ('{booking_id_new}', '{fid}', '{guest_id_new}', '{check_in_date}', '{check_out_date}', {adv_paid_room}, '{payment_mode}', 'Scheduled');
    #                 """)

    #             st.success(f"✅ Success! Room(s) {', '.join(selected_facility_ids)} successfully locked for {guest_name} from {check_in_date} to {check_out_date}.")
    #             st.balloons()