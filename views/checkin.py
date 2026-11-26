import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action


def render_checkin_page(current_user=None, user_perms=None):
    st.title("🔑 Detailed Guest Onboarding & Room Assignment")

    can_override = user_perms.get('can_override_price', True) if user_perms else True

    # Check if there are any Scheduled / Upcoming bookings
    scheduled_df = fetch_dataframe("""
        SELECT
            b.booking_id,
            b.facility_id,
            b.guest_id,
            b.check_in,
            b.check_out,
            COALESCE(b.advance_amount, 0) AS advance_amount,
            COALESCE(b.payment_mode, 'Cash') AS payment_mode,
            COALESCE(NULLIF(TRIM(b.booking_source), ''), 'Direct / Walk-In') AS booking_source,
            COALESCE(b.notes, '') AS notes,
            COALESCE(NULLIF(TRIM(b.primary_guest_name), ''), NULLIF(TRIM(g.primary_guest_name), ''), 'Guest') AS guest_name,
            COALESCE(g.mobile_no, '') AS mobile_no,
            COALESCE(g.purpose_of_visit, 'Business') AS purpose_of_visit,
            COALESCE(f.base_mrp, 0) AS base_mrp
        FROM bookings b
        LEFT JOIN guests g ON b.guest_id = g.guest_id
        LEFT JOIN facilities f ON LOWER(TRIM(b.facility_id)) = LOWER(TRIM(f.facility_id))
        WHERE UPPER(TRIM(b.status)) IN ('SCHEDULED', 'UPCOMING')
        ORDER BY b.check_in ASC;
    """)
    sched_count = len(scheduled_df) if scheduled_df is not None else 0

    checkin_mode = st.radio(
        "Check-In Type",
        [
            "🚶 Walk-In / Direct Check-In",
            f"📅 Advance Booking Check-In ({sched_count} Pending)"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

    st.divider()

    # =========================================================================
    # MODE 1: ADVANCE BOOKING CHECK-IN (Converts 'Scheduled' -> 'Active')
    # =========================================================================
    if "Advance Booking" in checkin_mode:
        if scheduled_df is None or scheduled_df.empty:
            st.info("ℹ️ Abhi koi pending Advance / Scheduled booking nahi hai.")
            return

        booking_map = {}
        for _, r in scheduled_df.iterrows():
            label = (
                f"Room {r['facility_id']} — {r['guest_name']} "
                f"(Check-In: {str(r['check_in'])[:10]} | Advance Paid: ₹{float(r['advance_amount']):,.0f})"
            )
            booking_map[label] = r

        selected_booking_label = st.selectbox("🎯 Select Scheduled Booking to Check-In:", list(booking_map.keys()))
        b_row = booking_map[selected_booking_label]

        fid = str(b_row['facility_id']).strip()
        b_id = int(b_row['booking_id'])
        g_id = str(b_row['guest_id']).strip() if pd.notnull(b_row['guest_id']) else f"GST-{int(time.time())}"
        prev_advance = float(b_row['advance_amount'])
        base_mrp = float(b_row['base_mrp'])

        try:
            default_checkout = pd.to_datetime(b_row['check_out']).date() if pd.notnull(b_row['check_out']) else None
        except Exception:
            default_checkout = None

        with st.form("advance_checkin_form", clear_on_submit=False):
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("💳 Room & Payment Details")
                st.info(f"🚪 **Assigned Room:** {fid} | **Base MRP:** ₹{base_mrp:,.0f}/day | **Earlier Advance:** ₹{prev_advance:,.0f}")

                custom_rate = st.number_input(
                    "Confirmed Room Rate (₹ per day)",
                    value=float(base_mrp),
                    min_value=0.0,
                    step=100.0
                )
                if custom_rate != base_mrp and not can_override:
                    st.error("⚠️ Aapke account par price override permission disabled hai.")

                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    extra_advance = st.number_input("Additional Advance at Check-In (₹)", min_value=0.0, value=0.0, step=100.0)
                with col_p2:
                    payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI / Online", "Card", "Bank Transfer"])

                expected_checkout = st.date_input("Expected Check-Out Date", value=default_checkout)
                special_notes = st.text_area("📌 Booking / Check-In Notes", value=str(b_row['notes']))

            with col2:
                st.subheader("👤 Guest Verification & ID")
                primary_guest_name = st.text_input("Primary Guest Name *", value=str(b_row['guest_name']))
                additional_guests = st.text_area("Additional Guest Names (Optional)")

                col_g1, col_g2 = st.columns(2)
                with col_g1:
                    father_husband_name = st.text_input("Father / Husband Name")
                    age = st.number_input("Age", min_value=1, max_value=120, value=30)
                with col_g2:
                    mobile_no = st.text_input("Mobile Number *", value=str(b_row['mobile_no']))
                    purpose_of_visit = st.selectbox("Purpose of Visit", ["Business", "Leisure", "Marriage / Event", "Official", "Other"])

                uploaded_docs = st.file_uploader(
                    "Upload ID Documents (Aadhaar/Passport/Driving License)",
                    accept_multiple_files=True,
                    type=["png", "jpg", "jpeg", "pdf"]
                )

            st.divider()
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

            submit_adv = st.form_submit_button("✅ Confirm Arrival & Check-In", type="primary", use_container_width=True)

            if submit_adv:
                if not primary_guest_name.strip() or not mobile_no.strip():
                    st.error("⚠️ Primary Guest Name aur Mobile Number mandatory hain!")
                elif custom_rate != base_mrp and not can_override:
                    st.error("⚠️ Price override permission disabled hone ke kaaran check-in block kiya gaya hai.")
                else:
                    try:
                        timestamp = int(time.time())
                        doc_paths = []
                        if uploaded_docs:
                            os.makedirs("uploads", exist_ok=True)
                            for doc in uploaded_docs:
                                file_path = os.path.join("uploads", f"{timestamp}_{doc.name}")
                                with open(file_path, "wb") as f:
                                    f.write(doc.getbuffer())
                                doc_paths.append(file_path)
                        doc_paths_str = ",".join(doc_paths) if doc_paths else ""

                        total_advance = prev_advance + extra_advance
                        g_name_safe = primary_guest_name.strip()[:45]

                        # Update Guest Profile
                        execute_query("""
                            UPDATE guests
                            SET primary_guest_name = %s,
                                additional_guests = %s,
                                father_husband_name = %s,
                                age = %s,
                                mobile_no = %s,
                                full_address = %s,
                                origin = %s,
                                destination = %s,
                                company_name = %s,
                                company_gst = %s,
                                purpose_of_visit = %s,
                                id_proof_paths = %s
                            WHERE guest_id = %s;
                        """, (
                            g_name_safe, additional_guests.strip(), father_husband_name.strip()[:45],
                            int(age), mobile_no.strip()[:20], full_address.strip(),
                            origin.strip()[:45], destination.strip()[:45],
                            company_name.strip()[:45], company_gst.strip()[:25],
                            purpose_of_visit[:45], doc_paths_str, g_id
                        ))
                        ist_now = datetime.now(IST).replace(tzinfo=None)
                        # Convert Scheduled Booking to Active Check-In
                        execute_query("""
                            UPDATE bookings
                            SET status = 'Active',
                                check_in = NOW(),
                                expected_check_out = %s,
                                primary_guest_name = %s,
                                rate_applied = %s,
                                advance_amount = %s,
                                payment_mode = %s,
                                notes = %s
                            WHERE booking_id = %s;
                        """, (
                            expected_checkout if expected_checkout else None,
                            g_name_safe, custom_rate, total_advance,
                            payment_mode[:30], special_notes.strip(), b_id
                        ))

                        # Mark Facility as Occupied
                        execute_query("UPDATE facilities SET status = 'Occupied' WHERE facility_id = %s;", (fid,))

                        if current_user and 'user_id' in current_user:
                            try:
                                log_audit_action(
                                    current_user['user_id'],
                                    "ADVANCE_CHECKIN",
                                    facility_id=fid,
                                    details=f"Checked-in scheduled booking #{b_id} for {g_name_safe}"
                                )
                            except Exception:
                                pass

                        st.session_state['checkin_celebration'] = f"✅ Room {fid} Checked-In • {g_name_safe}"
                        st.session_state['redirect_to_menu'] = "💻 Live Room Matrix Grid"
                        st.rerun()

                    except Exception as e:
                        st.error(f"❌ Error during advance check-in: {e}")

    # =========================================================================
    # MODE 2: WALK-IN / DIRECT CHECK-IN
    # =========================================================================
    else:
        inspected_rooms = fetch_dataframe("""
            SELECT facility_id, facility_type, base_mrp 
            FROM facilities 
            WHERE status IN ('Inspected', 'Clean') 
            ORDER BY facility_id ASC;
        """)

        if inspected_rooms is None or inspected_rooms.empty:
            st.warning("⚠️ Koi bhi 'Inspected' ya 'Clean' room available nahi hai check-in ke liye.")
            return

        # Keep Room Selection outside form so Combined Base MRP calculates live
        selected_rooms = st.multiselect(
            "Select Inspected Room / Venue *",
            options=inspected_rooms['facility_id'].tolist(),
            placeholder="Ek ya multiple rooms choose karein..."
        )

        if selected_rooms:
            total_mrp = float(inspected_rooms[inspected_rooms['facility_id'].isin(selected_rooms)]['base_mrp'].sum())
            st.info(f"💡 Combined Base MRP ({len(selected_rooms)} Room/Venue): ₹{total_mrp:,.2f}/day")

            # Warn if any selected room already has an upcoming scheduled booking
            if scheduled_df is not None and not scheduled_df.empty:
                clash_adv = scheduled_df[scheduled_df['facility_id'].isin(selected_rooms)]
                if not clash_adv.empty:
                    warn_rooms = ", ".join(clash_adv['facility_id'].unique().tolist())
                    st.warning(f"⚠️ Dhyan dein: Room {warn_rooms} par Advance Booking scheduled hai! Agar wahi guest aaya hai toh upar 'Advance Booking Check-In' tab use karein.")
        else:
            total_mrp = 0.0

        with st.form("checkin_form", clear_on_submit=False):
            col1, col2 = st.columns(2)

            # --- COLUMN 1: Room, Financials & Stay Details ---
            with col1:
                st.subheader("💳 Room & Payment Details")

                booking_source = st.selectbox(
                    "🌐 Booking Source / Channel *",
                    options=["Direct / Walk-In", "MakeMyTrip (MMT)", "Goibibo", "Agoda", "Booking.com", "Phone Booking", "Corporate"],
                    index=0
                )

                special_notes = st.text_area(
                    "📌 Special Notes / Guest Remarks (Optional)",
                    placeholder="e.g. Extra mattress needed, Late check-out requested..."
                )

                custom_rate = st.number_input(
                    "Customized Overridden Rate (₹ Total per day)",
                    value=float(total_mrp),
                    min_value=0.0,
                    step=100.0
                )

                if custom_rate != total_mrp and not can_override:
                    st.error("⚠️ Aapke account par price override permission disabled hai.")

                col_pay1, col_pay2 = st.columns(2)
                with col_pay1:
                    advance_paid = st.number_input("Advance Paid (₹)", min_value=0.0, value=0.0, step=100.0)
                with col_pay2:
                    payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI / Online", "Card", "Bank Transfer"])

                expected_checkout = st.date_input("Expected Check-Out Date (Optional)", value=None)

            # --- COLUMN 2: Guest Profile & Documents ---
            with col2:
                st.subheader("👤 Guest Information")

                primary_guest_name = st.text_input("Primary Guest Name *", placeholder="Enter Full Name")
                additional_guests = st.text_area("Additional Guest Names & Details (Optional)", placeholder="Saath me rehne waale doosre guests ke naam...")

                col_g1, col_g2 = st.columns(2)
                with col_g1:
                    father_husband_name = st.text_input("Father / Husband Name")
                    age = st.number_input("Age", min_value=1, max_value=120, value=30)
                with col_g2:
                    mobile_no = st.text_input("Mobile Number *", placeholder="10 Digit Number")
                    purpose_of_visit = st.selectbox("Purpose of Visit", ["Business", "Leisure", "Marriage / Event", "Official", "Other"])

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

            submit_button = st.form_submit_button("🚀 Complete Check-In", use_container_width=True, type="primary")

            if submit_button:
                if not selected_rooms:
                    st.error("⚠️ Kam se kam ek room select karna zaroori hai!")
                elif not primary_guest_name.strip() or not mobile_no.strip():
                    st.error("⚠️ Primary Guest Name aur Mobile Number mandatory hain!")
                elif custom_rate != total_mrp and not can_override:
                    st.error("⚠️ Price override permission disabled hone ke kaaran check-in block kiya gaya hai.")
                else:
                    try:
                        timestamp = int(time.time())
                        guest_id = f"GST-{timestamp}"

                        doc_paths = []
                        if uploaded_docs:
                            os.makedirs("uploads", exist_ok=True)
                            for doc in uploaded_docs:
                                file_path = os.path.join("uploads", f"{timestamp}_{doc.name}")
                                with open(file_path, "wb") as f:
                                    f.write(doc.getbuffer())
                                doc_paths.append(file_path)

                        doc_paths_str = ",".join(doc_paths) if doc_paths else ""
                        g_name_safe = primary_guest_name.strip()[:45]

                        # 1. Primary Guest Profile Save
                        execute_query("""
                            INSERT INTO guests (
                                guest_id, primary_guest_name, additional_guests, father_husband_name,
                                age, mobile_no, full_address, origin, destination,
                                company_name, company_gst, purpose_of_visit, id_proof_paths
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                        """, (
                            guest_id, g_name_safe, additional_guests.strip(),
                            father_husband_name.strip()[:45], int(age), mobile_no.strip()[:20],
                            full_address.strip(), origin.strip()[:45], destination.strip()[:45],
                            company_name.strip()[:45], company_gst.strip()[:25],
                            purpose_of_visit[:45], doc_paths_str
                        ))

                        # 2. Per-Room Booking & Status Update Loop
                        num_rooms = len(selected_rooms)
                        per_room_rate = custom_rate / num_rooms if num_rooms > 0 else 0
                        per_room_advance = advance_paid / num_rooms if num_rooms > 0 else 0

                        ist_now = datetime.now(IST).replace(tzinfo=None)
                        for idx, r_id in enumerate(selected_rooms):
                            # Pure integer booking_id (works for rooms, basements & halls)
                            b_id = int(f"{int(time.time()) % 10000000}{idx+1}")
                            execute_query("""
                                INSERT INTO bookings (
                                    booking_id, facility_id, guest_id, primary_guest_name, check_in, expected_check_out,
                                    status, booking_source, rate_applied, advance_amount, payment_mode, notes
                                ) VALUES (%s, %s, %s, %s, NOW(), %s, 'Active', %s, %s, %s, %s, %s);
                            """, (
                                b_id, r_id, guest_id, g_name_safe,
                                expected_checkout if expected_checkout else None,
                                booking_source[:45], per_room_rate, per_room_advance,
                                payment_mode[:30], special_notes.strip()
                            ))

                            # Room Status 'Occupied' karein
                            execute_query("UPDATE facilities SET status = 'Occupied' WHERE facility_id = %s;", (r_id,))

                            ist_today = datetime.now(IST).date()
                            execute_query("""
                                UPDATE bookings
                                SET status = 'Completed'
                                WHERE LOWER(TRIM(facility_id)) = LOWER(TRIM(%s))
                                  AND UPPER(TRIM(status)) IN ('SCHEDULED', 'UPCOMING')
                                  AND DATE(check_in) <= CURRENT_DATE;
                            """, (r_id,))

                            if current_user and 'user_id' in current_user:
                                try:
                                    log_audit_action(
                                        current_user['user_id'],
                                        "WALKIN_CHECKIN",
                                        facility_id=r_id,
                                        details=f"Walk-in check-in #{b_id} for {g_name_safe}"
                                    )
                                except Exception:
                                    pass

                        st.session_state['checkin_celebration'] = f"✅ Room {fid} Checked-In • {g_name_safe}"
                        st.session_state['redirect_to_menu'] = "💻 Live Room Matrix Grid"
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error during check-in: {e}")