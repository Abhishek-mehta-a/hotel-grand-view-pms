import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from database import fetch_dataframe

def render_room_matrix_page():
    # -----------------------------------------------------------------
    # ==================== MODULE 2: LIVE ROOM MATRIX GRID ====================
    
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
        selected_date = st.date_input("🗓️ Select Matrix Date", datetime.now().date(), key="matrix_date_input")
        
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