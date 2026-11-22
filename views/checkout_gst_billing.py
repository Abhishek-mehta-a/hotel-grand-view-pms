import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit
def render_checkout_billing_page(current_user=None, user_perms=None):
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
        # 🔥 Case-insensitive Column Extractor to fix N/A issue forever
        def get_val(r, possible_cols, default="N/A"):
            for col in r.index:
                if str(col).lower().strip() in possible_cols:
                    val = r[col]
                    if pd.notnull(val) and str(val).strip() not in ['', 'None', 'nan', 'null']:
                        return str(val).strip()
            return default

        booking_options = {}
        for _, row in active_b.iterrows():
            g_n = get_val(row, ['primary_guest_name', 'guest_name', 'name', 'customer_name'], "Guest")
            f_id = get_val(row, ['facility_id', 'room_no', 'room_number'], "N/A")
            b_id = row.get('booking_id')
            booking_options[f"Room {f_id} - {g_n} (Booking #{b_id})"] = b_id
        
        selected_label = st.selectbox("🎯 Select Room for Checkout:", list(booking_options.keys()))
        b_id = booking_options[selected_label]
        rec = active_b[active_b['booking_id'] == b_id].iloc[0]

        # Extract values directly from bookings table (fallback to guests table if needed)
        guest_name = get_val(rec, ['primary_guest_name', 'guest_name', 'name', 'customer_name'], "Guest")
        g_phone = get_val(rec, ['phone_number', 'phone', 'mobile', 'contact'], "N/A")
        g_id_type = get_val(rec, ['id_proof_type', 'id_type', 'proof_type'], "Aadhaar / ID")
        g_id_num = get_val(rec, ['id_proof_number', 'id_number', 'proof_number'], "N/A")
        comp_name = get_val(rec, ['company_name', 'company'], "N/A")
        comp_gst = get_val(rec, ['company_gst', 'gst_number', 'gstin'], "N/A")
        b_source = get_val(rec, ['booking_source', 'source'], "Direct / Walk-In")
        facility_id = get_val(rec, ['facility_id', 'room_no'], "N/A")

        # Fallback to guests table if phone/ID missing
        if (g_phone == "N/A" or g_id_num == "N/A") and 'guest_id' in rec.index and pd.notnull(rec['guest_id']):
            try:
                g_df = fetch_dataframe(f"SELECT * FROM guests WHERE guest_id = {int(rec['guest_id'])}")
                if not g_df.empty:
                    g_rec = g_df.iloc[0]
                    if g_phone == "N/A":
                        g_phone = get_val(g_rec, ['phone_number', 'phone', 'mobile', 'contact'], "N/A")
                    if g_id_num == "N/A":
                        g_id_num = get_val(g_rec, ['id_proof_number', 'id_number', 'proof_number'], "N/A")
                    if g_id_type == "Aadhaar / ID":
                        g_id_type = get_val(g_rec, ['id_proof_type', 'id_type', 'proof_type'], "Aadhaar / ID")
            except Exception:
                pass

        # Tariff Rate Math
        override_r = float(rec.get('override_rate', 0.0)) if pd.notnull(rec.get('override_rate')) else 0.0
        base_mrp_r = float(rec.get('base_mrp', 0.0)) if pd.notnull(rec.get('base_mrp')) else 0.0
        daily_rate = override_r if override_r > 0 else base_mrp_r
        advance_paid = float(rec.get('advance_amount', 0.0)) if pd.notnull(rec.get('advance_amount')) else 0.0

        # Stay Duration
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

        base_rent_total = daily_rate * days_stayed
        
        # 🔥 TAX MODIFICATION: 5% GST calculated strictly ONLY on Room Rent (Food & Water Excluded)
        total_tax = round(base_rent_total * 0.05, 2)

        grand_total = base_rent_total + food_sub + water_sub + total_tax
        net_payable = grand_total - advance_paid

        st.markdown("---")

        # Edit Section to Fix Check-in Mistakes
        with st.expander("✏️ Edit Guest & Booking Details (Correct Mistakes in Rate, Name, Phone, ID)"):
            st.info("💡 Agar check-in ke waqt koi detail missing ya galat entry hui thi, yahan se update karein:")
            with st.form(key=f"edit_form_{b_id}"):
                ec1, ec2 = st.columns(2)
                with ec1:
                    e_guest_name = st.text_input("Guest Full Name", value=guest_name)
                    e_phone = st.text_input("Mobile / Phone Number", value=g_phone if g_phone != 'N/A' else '')
                    e_id_type = st.selectbox("ID Proof Type", ["Aadhaar Card", "PAN Card", "Passport", "Driving License", "Voter ID", "Other ID"])
                    e_id_num = st.text_input("ID Proof Number", value=g_id_num if g_id_num != 'N/A' else '')
                with ec2:
                    e_rate = st.number_input("Daily Room Rate (₹)", value=float(daily_rate), min_value=0.0, step=100.0)
                    e_advance = st.number_input("Advance Amount Paid (₹)", value=float(advance_paid), min_value=0.0, step=100.0)
                    e_company = st.text_input("Company Name", value=comp_name if comp_name != 'N/A' else '')
                    e_gst = st.text_input("Company GST Number", value=comp_gst if comp_gst != 'N/A' else '')

                if st.form_submit_button("💾 Save & Update Details", type="primary"):
                    execute_query("""
                        UPDATE bookings 
                        SET primary_guest_name = %s, 
                            phone_number = %s,
                            id_proof_type = %s,
                            id_proof_number = %s,
                            override_rate = %s, 
                            advance_amount = %s, 
                            company_name = %s, 
                            company_gst = %s 
                        WHERE booking_id = %s
                    """, (e_guest_name, e_phone, e_id_type, e_id_num, e_rate, e_advance, e_company, e_gst, int(b_id)))
                    st.success("✅ Details updated successfully!")
                    st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)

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
                <b>📊 GST & Taxes (5% on Room Rent):</b> ₹{total_tax:,.2f}<br>
                <hr style="margin: 8px 0; border-color: #334155;">
                <b>💵 Grand Total:</b> ₹{grand_total:,.2f}<br>
                <b>💳 Advance Paid:</b> <span style="color:#f87171;">- ₹{advance_paid:,.2f}</span><br>
                <hr style="margin: 8px 0; border-color: #334155;">
                <b style="font-size: 16px; color: #4ade80;">💰 Net Payable Balance: ₹{net_payable:,.2f}</b>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        c_print, c_btc, c_checkout = st.columns([1, 1, 1.2])

        with c_print:
            show_print = st.button("🖨️ Print Guest Slip / ID Badge", use_container_width=True)

        with c_btc:
            is_btc = st.checkbox("🏢 Bill to Company (BTC)")

        with c_checkout:
            do_checkout = st.button("⚡ Complete Settlement & Checkout", type="primary", use_container_width=True)

        if show_print:
            st.markdown("---")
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
                <button onclick="window.print()" style="background-color: #0284c7; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold;">🖨️ Print Slip</button>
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