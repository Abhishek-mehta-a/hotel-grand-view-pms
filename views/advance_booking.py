import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
# Custom Module Imports (Ye missing the)
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit
def render_advance_booking_page(current_user=None):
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
                    INSERT INTO guests (guest_id, primary_guest_name, mobile_no, purpose_of_visit)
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