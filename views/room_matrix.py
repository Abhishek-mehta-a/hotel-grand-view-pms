import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))
from database import fetch_dataframe


@st.fragment
def render_room_matrix_page():
    # ==================== MODULE 2: LIVE ROOM MATRIX GRID ====================

    # 1. Top Control Bar: Unified Rectangular Date Navigator + Floating Upcoming Bookings
    if "matrix_date_input" not in st.session_state:
        st.session_state["matrix_date_input"] = datetime.now(IST).date()

    def shift_matrix_date(days):
        st.session_state["matrix_date_input"] += timedelta(days=days)

    def reset_matrix_today():
        st.session_state["matrix_date_input"] = datetime.now(IST).date()

    upcoming_df = fetch_dataframe("""
        SELECT
            b.check_in AS "Check-In",
            b.facility_id AS "Room",
            COALESCE(NULLIF(TRIM(b.primary_guest_name), ''), NULLIF(TRIM(g.primary_guest_name), ''), 'Guest') AS "Guest Name",
            COALESCE(b.expected_check_out, b.check_out) AS "Check-Out",
            b.status AS "Status"
        FROM bookings b
        LEFT JOIN guests g ON b.guest_id = g.guest_id
        LEFT JOIN facilities f ON LOWER(TRIM(b.facility_id)) = LOWER(TRIM(f.facility_id))
        WHERE UPPER(TRIM(b.status)) IN ('SCHEDULED', 'UPCOMING')
          AND NOT (
              UPPER(TRIM(COALESCE(f.status, ''))) = 'OCCUPIED'
              AND DATE(b.check_in) <= (CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Kolkata')::date
          )
        ORDER BY b.check_in ASC;
    """)
    upcoming_count = len(upcoming_df) if upcoming_df is not None else 0

    c_prev, c_date, c_next, c_today, c_space, c_up = st.columns(
        [0.36, 1.30, 0.36, 0.50, 2.15, 2.25], gap="small"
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

    # 2. SQL Query for Facilities & Date-Relevant Bookings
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
            AND UPPER(TRIM(b.status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED', 'SCHEDULED', 'UPCOMING')
        LEFT JOIN guests g ON b.guest_id = g.guest_id
        ORDER BY f.facility_id, b.check_in ASC;
    """)

    if rooms_df is not None and not rooms_df.empty:
        rooms_df['facility_id'] = rooms_df['facility_id'].astype(str).str.strip()
        today_dt = datetime.now(IST).date()

        # Pick the most relevant booking per room for `selected_date`
        def pick_booking_for_date(group):
            for _, r in group.iterrows():
                b_stat = str(r.get('booking_status', '')).upper().strip()
                c_in = pd.to_datetime(r['check_in']).date() if pd.notnull(r.get('check_in')) else None
                c_out = pd.to_datetime(r['check_out']).date() if pd.notnull(r.get('check_out')) else None

                if b_stat in ['ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED']:
                    if selected_date == today_dt:
                        return r
                    if c_in and c_out and c_in <= selected_date < c_out:
                        return r
                    if c_in and not c_out and c_in <= selected_date:
                        return r
                elif b_stat in ['SCHEDULED', 'UPCOMING'] and c_in:
                    end_dt = c_out if c_out else (c_in + timedelta(days=1))
                    if c_in <= selected_date < end_dt:
                        return r

            # Return facility row with booking fields cleared if no booking matches `selected_date`
            base_row = group.iloc[0].copy()
            base_row['booking_id'] = None
            base_row['guest_name'] = None
            base_row['check_in'] = None
            base_row['check_out'] = None
            base_row['booking_status'] = None
            base_row['notes'] = None
            return base_row

        rooms_df = (
            rooms_df.groupby('facility_id', as_index=False, sort=False)
            .apply(pick_booking_for_date)
            .reset_index(drop=True)
        )

        def get_room_status(row, target_date):
            current_status = str(row.get('status', 'Clean')).strip()
            booking_status = str(row.get('booking_status', '')).upper().strip()

            if current_status == 'OOO':
                return 'OOO'
            if booking_status in ['ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED']:
                return 'Occupied'
            if target_date == today_dt and current_status == 'Occupied':
                return 'Occupied'
            if booking_status in ['SCHEDULED', 'UPCOMING']:
                return 'Upcoming'
            if target_date == today_dt and current_status == 'Dirty':
                return 'Dirty'
            return current_status if current_status in ['Clean', 'Inspected'] else 'Clean'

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

        # 4. Matrix Card Styling (Scoped Strictly to Room Matrix)
        st.markdown("""<style>
        .matrix-container {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
            gap: 12px;
            margin-top: 8px;
            margin-bottom: 16px;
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
            font-family: 'Inter', 'Segoe UI', sans-serif;
            cursor: pointer;
            transition: all 0.2s ease-in-out;
            box-shadow: 0 4px 8px rgba(15, 23, 42, 0.15);
            text-align: center;
            padding: 6px;
            box-sizing: border-box;
        }
        .room-box:hover {
            transform: translateY(-4px) scale(1.03);
            box-shadow: 0 8px 16px rgba(15, 23, 42, 0.28);
            z-index: 50;
        }
        .status-clean, .status-inspected { background: linear-gradient(135deg, #10b981, #059669); color: #ffffff; }
        .status-occupied { background: linear-gradient(135deg, #ef4444, #dc2626); color: #ffffff; }
        .status-upcoming { background: linear-gradient(135deg, #f59e0b, #d97706); color: #ffffff; }
        .status-dirty { background: linear-gradient(135deg, #6b7280, #4b5563); color: #ffffff; }
        .status-ooo { background: linear-gradient(135deg, #374151, #1f2937); color: #ffffff; }

        .room-number { font-size: 18px; font-weight: 800; line-height: 1.1; word-break: break-word; }
        .room-type { font-size: 9px; font-weight: 700; opacity: 0.95; margin-top: 4px; text-transform: uppercase; background: rgba(0, 0, 0, 0.25); padding: 2px 5px; border-radius: 4px; }

        .room-tooltip {
            visibility: hidden;
            opacity: 0;
            width: 215px;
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
            except Exception:
                pass

            if "LAWN" in r_str:
                return "Lawn"
            elif "HALL" in r_str:
                return "Hall"
            elif r_str.startswith("B"):
                return "Basement"
            return "Facility"

        grid_items = []
        for _, row in rooms_df.iterrows():
            room_no = str(row['facility_id']).strip()
            status_class = str(row['display_status']).lower().strip()
            room_type = get_room_category(room_no)

            g_name = row.get('guest_name')
            guest = str(g_name).title() if g_name and pd.notnull(g_name) and str(g_name).strip() not in ['', 'None', 'nan'] else 'N/A'

            amt = row.get('base_mrp')
            amount_str = f"₹{float(amt):,.0f}" if amt and pd.notnull(amt) and str(amt).strip() not in ['', 'None', 'nan'] else 'N/A'

            c_out = row.get('check_out')
            checkout = str(c_out)[:10] if c_out and pd.notnull(c_out) and str(c_out)[:10] not in ['', 'None', 'nan'] else 'N/A'

            b_src = row.get('booking_source')
            source = str(b_src) if b_src and pd.notnull(b_src) and str(b_src).strip() not in ['', 'None', 'nan'] else 'Direct / Walk-In'

            b_notes = row.get('notes')
            notes = str(b_notes).strip() if b_notes and pd.notnull(b_notes) and str(b_notes).strip() not in ['', 'None', 'nan'] else ''
            notes_html = f"<div class='tooltip-row' style='color:#fde047; margin-top:4px;'>📝 <b style='color:#fde047;'>Notes:</b> {notes}</div>" if notes else ""

            card_html = (
                f"<div class='room-box status-{status_class}'>"
                f"<div class='room-number'>{room_no}</div>"
                f"<div class='room-type'>{room_type}</div>"
                f"<div class='room-tooltip'>"
                f"<div class='tooltip-row'>🚪 <b>Facility:</b> {room_no} ({room_type})</div>"
                f"<div class='tooltip-row'>📌 <b>Status:</b> {row['display_status']}</div>"
                f"<div class='tooltip-row'>👤 <b>Guest:</b> {guest}</div>"
                f"<div class='tooltip-row'>💰 <b>Amount:</b> {amount_str}</div>"
                f"<div class='tooltip-row'>📅 <b>Check-out:</b> {checkout}</div>"
                f"<div class='tooltip-row'>🌐 <b>Source:</b> {source}</div>"
                f"{notes_html}"
                f"</div>"
                f"</div>"
            )
            grid_items.append(card_html)

        full_grid_html = f"<div class='matrix-container'>{''.join(grid_items)}</div>"
        st.markdown(full_grid_html, unsafe_allow_html=True)
    else:
        st.warning("⚠️ Database se facilities data load nahi ho paya.")