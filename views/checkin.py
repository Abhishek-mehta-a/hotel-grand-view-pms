import streamlit as st
import pandas as pd
from datetime import datetime, date
from database import fetch_dataframe, execute_query  # Jo bhi DB functions checkin me use ho rahe hain

def render_checkin_page(current_user=None, user_perms=None):

    st.title("🔑 Detailed Guest Onboarding & Room Assignment")

    inspected_rooms = fetch_dataframe("""
    SELECT facility_id, facility_type, base_mrp 
    FROM facilities 
    WHERE status IN ('Inspected', 'Clean') 
    ORDER BY facility_id ASC;
    """)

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
                    options=["Direct / Walk-In", "MakeMyTrip (MMT)", "Goibibo", "Agoda", "Booking.com", "Phone Booking", "Corporate"],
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

                custom_rate = st.number_input("Customized Overridden Rate (₹ Total per day)", value=float(total_mrp), min_value=0.0, step=100.0)

                # Permission check
                can_override = user_perms.get('can_override_price', True) if user_perms else True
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
                elif not primary_guest_name or not mobile_no:
                    st.error("⚠️ Primary Guest Name aur Mobile Number mandatory hain!")
                else:
                    try:
                        import time, os
                        timestamp = int(time.time())
                        guest_id = f"GST-{timestamp}"

                        # Document Upload Handling
                        doc_paths = []
                        if uploaded_docs:
                            os.makedirs("uploads", exist_ok=True)
                            for doc in uploaded_docs:
                                file_path = os.path.join("uploads", f"{timestamp}_{doc.name}")
                                with open(file_path, "wb") as f:
                                    f.write(doc.getbuffer())
                                doc_paths.append(file_path)

                        doc_paths_str = ",".join(doc_paths) if doc_paths else ""

                        # 1. Primary Guest Profile Save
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
                        num_rooms = len(selected_rooms)
                        per_room_rate = custom_rate / num_rooms if num_rooms > 0 else 0
                        per_room_advance = advance_paid / num_rooms if num_rooms > 0 else 0

                        for r_id in selected_rooms:
                            b_id = int(f"{r_id}{int(time.time()) % 10000}")
                            execute_query("""
                                INSERT INTO bookings (
                                    booking_id, facility_id, guest_id, check_in, expected_check_out,
                                    status, booking_source, rate_applied, advance_amount, payment_mode, notes
                                ) VALUES (%s, %s, %s, NOW(), %s, 'Active', %s, %s, %s, %s, %s);
                            """, (
                                b_id, r_id, guest_id, 
                                expected_checkout if expected_checkout else None,
                                booking_source, per_room_rate, per_room_advance, payment_mode, special_notes
                            ))

                            # Room Status 'Occupied' karein
                            execute_query(f"UPDATE facilities SET status = 'Occupied' WHERE facility_id = '{r_id}';")

                        st.success(f"✅ Check-In Successful! Guest '{primary_guest_name}' allocated to Room(s): {', '.join(selected_rooms)}")
                        time.sleep(1)
                        st.session_state['menu'] = "📊 Live Room Matrix Grid"
                        st.rerun()

                    except Exception as e:
                        st.error(f"❌ Error during check-in: {e}")