import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action


def render_advance_booking_page(current_user=None):
    st.subheader("📅 Schedule Advance & Upcoming Bookings")
    st.caption("Manage upcoming stays, lock multiple rooms simultaneously, and prevent double-booking clashes.")

    # Fetch Available Rooms List
    rooms_data = fetch_dataframe("SELECT facility_id, facility_type, base_mrp FROM facilities ORDER BY facility_id;")
    room_list = [f"{row['facility_id']} ({row['facility_type']})" for _, row in rooms_data.iterrows()] if rooms_data is not None and not rooms_data.empty else []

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
            check_in_date = st.date_input("Check-In Date *:", datetime.now(IST).date())
        with c3:
            check_out_date = st.date_input("Check-Out Date *:", datetime.now(IST).date() + timedelta(days=1))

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
            purpose_visit = st.selectbox(
                "Purpose / Source:",
                ["Business", "Tourist", "Personal", "MakeMyTrip / OTA", "Corporate / Referral", "Other"]
            )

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
        # Correctly extracts '301' as well as multi-word 'Banquet Hall' / 'Party Lawn'
        selected_facility_ids = [r.split(" (")[0].strip() for r in selected_rooms] if selected_rooms else []

        if not selected_facility_ids:
            st.warning("⚠️ Kripya kam se kam ek room select karein!")
        elif not guest_name.strip() or not mobile_no.strip():
            st.warning("⚠️ Kripya Guest Name aur Mobile Number zaroor bharein!")
        elif check_out_date <= check_in_date:
            st.error("❌ Check-Out Date hamesha Check-In Date ke baad honi chahiye!")
        else:
            # 1. Multi-Room Double Booking Clash Check Loop
            clashing_rooms = []
            for fid in selected_facility_ids:
                clash_check = fetch_dataframe("""
                    SELECT booking_id FROM bookings
                    WHERE LOWER(TRIM(facility_id)) = LOWER(TRIM(%s))
                      AND UPPER(TRIM(status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED', 'SCHEDULED', 'UPCOMING')
                      AND NOT (check_out <= %s OR check_in >= %s);
                """, (fid, check_in_date, check_out_date))
                if clash_check is not None and len(clash_check) > 0:
                    clashing_rooms.append(fid)

            if clashing_rooms:
                st.error(f"❌ ALREADY BOOKED! Room(s) {', '.join(clashing_rooms)} selected dates ({check_in_date} se {check_out_date}) me pehle se booked hain. Kripya dusra room select karein.")
            else:
                # Upgrade notes column to TEXT so long notes never hit VARCHAR(50) limit
                try:
                    execute_query("ALTER TABLE bookings ALTER COLUMN notes TYPE TEXT;")
                except Exception:
                    pass

                # Strict length caps for VARCHAR(50) columns
                guest_name_safe = guest_name.strip()[:45]
                mobile_safe = mobile_no.strip()[:20]
                purpose_safe = purpose_visit.strip()[:45]
                payment_safe = payment_mode.strip()[:30]
                notes_safe = booking_notes.strip()

                guest_id_new = f"G-{int(time.time())}"

                # 2. Insert Guest Record
                execute_query("""
                    INSERT INTO guests (guest_id, primary_guest_name, mobile_no, purpose_of_visit)
                    VALUES (%s, %s, %s, %s);
                """, (guest_id_new, guest_name_safe, mobile_safe, purpose_safe))

                # 3. Insert Booking for EACH selected room
                per_room_advance = advance_amount / len(selected_facility_ids)
                for idx, fid in enumerate(selected_facility_ids):
                    booking_id_new = int(f"{int(time.time()) % 10000000}{idx+1}")
                    execute_query("""
                        INSERT INTO bookings (
                            booking_id, facility_id, guest_id, check_in, check_out,
                            advance_amount, payment_mode, booking_source, notes, status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Scheduled');
                    """, (
                        booking_id_new, fid, guest_id_new, check_in_date, check_out_date,
                        per_room_advance, payment_safe, purpose_safe, notes_safe
                    ))

                    if current_user and 'user_id' in current_user:
                        try:
                            log_audit_action(
                                current_user['user_id'],
                                "ADVANCE_BOOKING",
                                facility_id=fid,
                                details=f"Scheduled booking {booking_id_new} for {guest_name_safe} ({check_in_date} to {check_out_date})"
                            )
                        except Exception:
                            pass

                st.success(f"✅ Success! Room(s) {', '.join(selected_facility_ids)} successfully locked for {guest_name_safe} from {check_in_date} to {check_out_date}.")
                st.balloons()
                st.toast(f"Room {fid} Checked-In • {guest_name_safe}", icon="✅")