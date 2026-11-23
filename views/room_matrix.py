import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from database import fetch_dataframe
@st.fragment
def render_room_matrix_page():

    # ==================== MODULE 2: LIVE ROOM MATRIX GRID ====================
    
    # ==================== COMPACT LIGHT-GREY WORKSPACE + SLATE-DARK SIDEBAR ====================
    st.markdown("""
    <style>
        /* 1. Top Black Strip Hatayein aur Light-Grey Se Blend Karein */
        header[data-testid="stHeader"] {
            background-color: #F1F5F9 !important;
            height: 2.2rem !important;
        }
        [data-testid="stDecoration"] {
            display: none !important;
        }

        /* 2. Main Workspace & Compact Page Padding (Single Screen Fit) */
        .stApp, [data-testid="stAppViewContainer"] {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
            font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
        }
        .block-container {
            padding-top: 2.2rem !important;
            padding-bottom: 0.5rem !important;
            max-width: 100% !important;
        }

        /* 3. Left Sidebar: Sleek Slate-Dark Theme */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #1E293B 0%, #0F172A 100%) !important;
            border-right: 1px solid #334155 !important;
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #F8FAFC !important;
        }
        [data-testid="stSidebar"] button {
            background-color: #334155 !important;
            color: #F8FAFC !important;
            border: 1px solid #475569 !important;
        }
        [data-testid="stSidebar"] button:hover {
            background-color: #475569 !important;
            border-color: #94A3B8 !important;
        }

        /* 4. Compact Top Header Bar */
        .top-brand-header {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            padding: 10px 20px;
            border-radius: 10px;
            border: 1px solid #CBD5E1;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.10);
        }
        .top-brand-header h1 { color: #F8FAFC !important; font-size: 1.3rem !important; }
        .top-brand-header p { color: #94A3B8 !important; font-size: 0.75rem !important; }

        /* 5. Dark Readable Labels & Headings on Light-Grey Screen */
        [data-testid="stMain"] [data-testid="stWidgetLabel"] p,
        [data-testid="stMain"] [data-testid="stWidgetLabel"] label,
        [data-testid="stMain"] [data-testid="stExpander"] summary,
        [data-testid="stMain"] [data-testid="stExpander"] summary span,
        [data-testid="stMain"] [data-testid="stCaptionContainer"] {
            color: #0F172A !important;
            font-weight: 600 !important;
        }
        [data-testid="stMain"] h1:not(.top-brand-header h1),
        [data-testid="stMain"] h2:not(.top-brand-header h2),
        [data-testid="stMain"] h3:not(.top-brand-header h3) {
            color: #0F172A !important;
        }

        /* 6. Compact KPI Metric Cards */
        [data-testid="stMetricValue"] {
            font-size: 1.45rem !important;
            font-weight: 700 !important;
            color: #0F172A !important;
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.75rem !important;
            color: #475569 !important;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        /* 7. Single-Screen Compact Room Grid Alignment */
        [data-testid="stMain"] [data-testid="stVerticalBlock"] {
            gap: 0.45rem !important;
        }
        [data-testid="stMain"] .stButton > button {
            padding-top: 6px !important;
            padding-bottom: 6px !important;
            min-height: 54px !important;
            line-height: 1.15 !important;
            border-radius: 8px !important;
        }

        /* 8. Status Badges */
        .badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 6px;
            font-size: 0.7rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .badge-clean { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
        .badge-occupied { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }
        .badge-upcoming { background: #FEF3C7; color: #92400E; border: 1px solid #FCD34D; }
        .badge-dirty { background: #FFEDD5; color: #9A3412; border: 1px solid #FDBA74; }
        .badge-ooo { background: #E2E8F0; color: #475569; border: 1px solid #CBD5E1; }
    </style>
    """, unsafe_allow_html=True)

# 1. Top Control Bar: Left = Quick Date Navigator | Right = Floating Upcoming Bookings
    # 1. Top Control Bar: Unified Rectangular Date Navigator + Floating Upcoming Bookings
    from datetime import timedelta

    if "matrix_date_input" not in st.session_state:
        st.session_state["matrix_date_input"] = datetime.now().date()

    def shift_matrix_date(days):
        st.session_state["matrix_date_input"] += timedelta(days=days)

    def reset_matrix_today():
        st.session_state["matrix_date_input"] = datetime.now().date()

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
    upcoming_count = len(upcoming_df) if upcoming_df is not None else 0

    c_prev, c_date, c_next, c_today, c_space, c_up = st.columns(
        [0.36, 1.30, 0.36, 0.50, 2.60, 1.80], gap="small"
    )

    with c_prev:
        st.button("◀", key="prev_day_btn", on_click=shift_matrix_date, args=(-1,), help="Previous Day", use_container_width=True)

    with c_date:
        selected_date = st.date_input("Matrix Date", key="matrix_date_input", label_visibility="collapsed")

    with c_next:
        st.button("▶", key="next_day_btn", on_click=shift_matrix_date, args=(1,), help="Next Day", use_container_width=True)

    with c_today:
        st.button("Today", key="today_btn", on_click=reset_matrix_today, use_container_width=True)

    with c_up:
        with st.popover(f"📅 Upcoming Arrivals ({upcoming_count})", use_container_width=True):
            st.markdown("#### Scheduled & Upcoming Bookings")
            if upcoming_df is not None and not upcoming_df.empty:
                st.dataframe(
                    upcoming_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Check-In": st.column_config.DateColumn("Check-In", format="DD MMM YYYY"),
                        "Check-Out": st.column_config.DateColumn("Check-Out", format="DD MMM YYYY"),
                        "Room": st.column_config.TextColumn("Room / Hall", width="small"),
                    }
                )
            else:
                st.info("Abhi koi upcoming booking scheduled nahi hai.")
    
    # 2. SQL Query for Facilities & Room Details
    rooms_df = fetch_dataframe("""
        SELECT 
            f.facility_id,
            f.facility_type,
            f.base_mrp,
            f.status,
            b.booking_id,
            COALESCE(
                NULLIF(TRIM(b.primary_guest_name), ''), 
                NULLIF(TRIM(g.primary_guest_name), ''), 
                'Guest'
            ) AS guest_name,
            COALESCE(b.expected_check_out, b.check_out) AS check_out,
            b.check_in,
            COALESCE(NULLIF(TRIM(b.booking_source), ''), 'Direct / Walk-In') AS booking_source,
            b.notes,
            b.status AS booking_status
        FROM facilities f
        LEFT JOIN bookings b 
            ON LOWER(TRIM(f.facility_id)) = LOWER(TRIM(b.facility_id))
            AND UPPER(TRIM(b.status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED', 'SCHEDULED')
        LEFT JOIN guests g ON b.guest_id = g.guest_id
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
    # -----------------------------------------------------------------