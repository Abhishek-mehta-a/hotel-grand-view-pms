import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from datetime import datetime, date, timedelta, timezone
import os
import time
import html
from database import fetch_dataframe, execute_query, log_audit_action

IST = timezone(timedelta(hours=5, minutes=30))

MEAL_PLANS = [
    "CP (Room + Complimentary Breakfast)",
    "EP (Room Only - No Meals)",
    "MAP (Breakfast + Lunch/Dinner)",
    "AP (All Meals Included)"
]


def _ensure_meal_plan_column():
    try:
        execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS meal_plan VARCHAR(60);")
    except Exception:
        pass


def render_printable_grc(grc_data):
    """Renders a clean, printable A4 Guest Registration Card (GRC) inside an isolated print frame."""
    safe = {k: html.escape(str(v)) if v is not None else "" for k, v in grc_data.items()}

    grc_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        * {{ box-sizing: border-box; font-family: 'Segoe UI', Arial, sans-serif; }}
        body {{ margin: 0; padding: 12px; background: #f3f4f6; color: #111827; }}
        .toolbar {{
            max-width: 820px; margin: 0 auto 12px auto; display: flex;
            justify-content: space-between; align-items: center;
            background: #111827; color: #f9fafb; padding: 10px 16px; border-radius: 8px;
        }}
        .print-btn {{
            background: #f59e0b; color: #111827; border: none; padding: 9px 18px;
            font-weight: 700; font-size: 14px; border-radius: 6px; cursor: pointer;
        }}
        .print-btn:hover {{ background: #fbbf24; }}
        .sheet {{
            max-width: 820px; margin: 0 auto; background: #ffffff;
            border: 2px solid #1f2937; padding: 22px 26px; border-radius: 4px;
        }}
        .header {{
            display: flex; justify-content: space-between; align-items: flex-start;
            border-bottom: 2px solid #1f2937; padding-bottom: 10px; margin-bottom: 12px;
        }}
        .hotel-title {{ font-size: 22px; font-weight: 800; letter-spacing: 1px; color: #111827; margin: 0; }}
        .hotel-sub {{ font-size: 11px; color: #4b5563; margin-top: 2px; }}
        .doc-badge {{
            text-align: right;
        }}
        .doc-badge h3 {{ margin: 0; font-size: 14px; text-transform: uppercase; color: #111827; }}
        .doc-badge p {{ margin: 2px 0 0 0; font-size: 11px; color: #374151; }}
        .copy-tag {{
            display: inline-block; margin-top: 4px; padding: 2px 8px;
            border: 1px solid #111827; font-size: 10px; font-weight: 700;
        }}
        .section-title {{
            background: #1f2937; color: #ffffff; font-size: 11px; font-weight: 700;
            padding: 4px 8px; text-transform: uppercase; letter-spacing: 0.6px; margin: 10px 0 6px 0;
        }}
        table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
        td, th {{ border: 1px solid #9ca3af; padding: 6px 8px; text-align: left; vertical-align: top; }}
        .lbl {{ font-weight: 700; color: #374151; width: 18%; background: #f9fafb; }}
        .val {{ color: #111827; width: 32%; }}
        .highlight-box {{
            background: #fffbeb; border: 1px solid #f59e0b; padding: 8px 10px;
            margin-top: 8px; font-size: 12px; display: flex; justify-content: space-between;
        }}
        .terms {{
            font-size: 10.5px; line-height: 1.45; color: #1f2937;
            margin: 6px 0 0 0; padding-left: 16px;
        }}
        .terms li {{ margin-bottom: 3px; }}
        .decl {{
            font-size: 11px; font-weight: 600; margin-top: 10px;
            padding: 6px 8px; background: #f3f4f6; border-left: 3px solid #111827;
        }}
        .sig-row {{
            display: flex; justify-content: space-between; margin-top: 34px; padding-top: 6px;
        }}
        .sig-box {{ width: 42%; text-align: center; font-size: 11.5px; }}
        .sig-line {{ border-top: 1px solid #111827; padding-top: 4px; font-weight: 700; }}

        @media print {{
            body {{ background: #ffffff; padding: 0; }}
            .toolbar {{ display: none !important; }}
            .sheet {{ border: 1.5px solid #000000; max-width: 100%; padding: 14px 18px; }}
            @page {{ size: A4 portrait; margin: 10mm; }}
        }}
    </style>
    </head>
    <body>
        <div class="toolbar">
            <span>📄 <b>Guest Registration Card (GRC)</b> — Print dialog me <b>Copies: 2</b> set karke ek Guest aur ek Reception par rakhein.</span>
            <button class="print-btn" onclick="window.print()">🖨️ Print Agreement Form</button>
        </div>

        <div class="sheet">
            <div class="header">
                <div>
                    <h1 class="hotel-title">HOTEL GRAND VIEW</h1>
                    <div class="hotel-sub">Luxury Hospitality Suite • Garhwa, Jharkhand</div>
                    <div class="hotel-sub">Standard Check-In: 12:00 PM | Standard Check-Out: <b>11:00 AM</b></div>
                </div>
                <div class="doc-badge">
                    <h3>Guest Registration Card</h3>
                    <p><b>GRC / Booking ID:</b> #{safe['booking_id']}</p>
                    <p><b>Date:</b> {safe['checkin_time']}</p>
                    <span class="copy-tag">RECEPTION / GUEST AGREEMENT COPY</span>
                </div>
            </div>

            <div class="section-title">1. Guest & Identity Details</div>
            <table>
                <tr>
                    <td class="lbl">Primary Guest</td>
                    <td class="val"><b>{safe['guest_name']}</b></td>
                    <td class="lbl">Mobile No.</td>
                    <td class="val"><b>{safe['mobile_no']}</b></td>
                </tr>
                <tr>
                    <td class="lbl">Father / Husband</td>
                    <td class="val">{safe['father_husband'] or '-'}</td>
                    <td class="lbl">Age / Purpose</td>
                    <td class="val">{safe['age']} Yrs • {safe['purpose']}</td>
                </tr>
                <tr>
                    <td class="lbl">Accompanying</td>
                    <td class="val" colspan="3">{safe['additional_guests'] or 'None'}</td>
                </tr>
                <tr>
                    <td class="lbl">Full Address</td>
                    <td class="val" colspan="3">{safe['address'] or '-'}</td>
                </tr>
                <tr>
                    <td class="lbl">Coming From</td>
                    <td class="val">{safe['origin'] or '-'}</td>
                    <td class="lbl">Going To</td>
                    <td class="val">{safe['destination'] or '-'}</td>
                </tr>
                <tr>
                    <td class="lbl">Company Name</td>
                    <td class="val">{safe['company_name'] or '-'}</td>
                    <td class="lbl">Company GSTIN</td>
                    <td class="val">{safe['company_gst'] or '-'}</td>
                </tr>
            </table>

            <div class="section-title">2. Room Tariff, Meal Plan & Stay Schedule</div>
            <table>
                <tr>
                    <td class="lbl">Room / Venue</td>
                    <td class="val"><b>{safe['rooms']}</b></td>
                    <td class="lbl">Booking Source</td>
                    <td class="val">{safe['source']}</td>
                </tr>
                <tr>
                    <td class="lbl">Check-In Time</td>
                    <td class="val">{safe['checkin_time']}</td>
                    <td class="lbl">Expected Check-Out</td>
                    <td class="val"><b>{safe['checkout_date']} (Before 11:00 AM)</b></td>
                </tr>
                <tr>
                    <td class="lbl">Agreed Tariff</td>
                    <td class="val"><b>₹{safe['rate']} / day</b> (+ GST as applicable)</td>
                    <td class="lbl">Meal Plan</td>
                    <td class="val"><b>{safe['meal_plan']}</b></td>
                </tr>
                <tr>
                    <td class="lbl">Advance Paid</td>
                    <td class="val"><b>₹{safe['advance']}</b> ({safe['payment_mode']})</td>
                    <td class="lbl">Special Notes</td>
                    <td class="val">{safe['notes'] or '-'}</td>
                </tr>
            </table>

            <div class="highlight-box">
                <span>🍳 <b>Meal Inclusion:</b> {safe['meal_plan']}</span>
                <span>⏰ <b>Check-Out Rule:</b> 11:00 AM Sharp</span>
            </div>

            <div class="section-title">3. Terms & Conditions of Stay</div>
            <ol class="terms">
                <li><b>Check-Out Time:</b> Standard check-out time is <b>11:00 AM</b>. Late check-out is subject to room availability and extra half-day / full-day tariff charges.</li>
                <li><b>Mandatory Government ID:</b> Valid original Government Photo ID (Aadhaar / Passport / Voter ID / Driving License) is mandatory for all adult occupants as per local police regulations.</li>
                <li><b>Meal Plan & Room Service:</b> Only items covered under the selected Meal Plan above are complimentary. Extra food, beverages, and minibar/KOT orders will be billed separately at checkout.</li>
                <li><b>Visitors Policy:</b> Outside visitors are not permitted inside guest rooms after <b>9:00 PM</b> and must register at the reception desk.</li>
                <li><b>Valuables & Belongings:</b> Management is not responsible for loss of cash, jewelry, or valuables left unattended in rooms.</li>
                <li><b>Property Damage & Conduct:</b> Any damage to hotel linen, furniture, electronics, or fixtures will be charged to the guest's final bill. Smoking inside non-smoking rooms and illegal activities are strictly prohibited.</li>
            </ol>

            <div class="decl">
                I have read, understood, and agreed to the above room tariff, meal plan inclusions, check-out timing, and hotel terms & conditions.
            </div>

            <div class="sig-row">
                <div class="sig-box">
                    <div class="sig-line">Signature of Primary Guest</div>
                    <div style="font-size:10px; color:#4b5563;">({safe['guest_name']})</div>
                </div>
                <div class="sig-box">
                    <div class="sig-line">Front Office / Duty Manager</div>
                    <div style="font-size:10px; color:#4b5563;">Checked-In By: {safe['staff_name']}</div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    components.html(grc_html, height=840, scrolling=True)


def render_checkin_page(current_user=None, user_perms=None):
    _ensure_meal_plan_column()
    st.title("🔑 Detailed Guest Onboarding & Room Assignment")

    can_override = user_perms.get('can_override_price', True) if user_perms else True
    staff_display = current_user.get('username', 'Reception') if current_user else 'Reception'

    # Show Printable GRC right after a Check-In is completed
    if "latest_grc_data" in st.session_state:
        st.success("✅ Check-In Saved! Neeche Guest Registration Card (GRC) print karke guest ka sign lein:")
        col_top1, col_top2 = st.columns([3, 1])
        with col_top2:
            if st.button("➡️ Done & Open Room Matrix", type="primary", use_container_width=True):
                grc_info = st.session_state.pop("latest_grc_data")
                st.session_state['checkin_celebration'] = f"✅ Room {grc_info['rooms']} Checked-In • {grc_info['guest_name']}"
                st.session_state['redirect_to_menu'] = "💻 Live Room Matrix Grid"
                st.rerun()
        render_printable_grc(st.session_state["latest_grc_data"])
        st.divider()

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
            f"📅 Advance Booking Check-In ({sched_count} Pending)",
            "🖨️ Reprint Guest Agreement (GRC)"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

    st.divider()

    # =========================================================================
    # MODE 3: REPRINT GRC FOR ANY ACTIVE OCCUPIED ROOM
    # =========================================================================
    if "Reprint Guest Agreement" in checkin_mode:
        active_df = fetch_dataframe("""
            SELECT
                b.booking_id,
                b.facility_id,
                b.check_in,
                b.expected_check_out,
                COALESCE(b.rate_applied, f.base_mrp, 0) AS rate_applied,
                COALESCE(b.advance_amount, 0) AS advance_amount,
                COALESCE(b.payment_mode, 'Cash') AS payment_mode,
                COALESCE(b.booking_source, 'Direct / Walk-In') AS booking_source,
                COALESCE(b.meal_plan, 'EP (Room Only - No Meals)') AS meal_plan,
                COALESCE(b.notes, '') AS notes,
                COALESCE(NULLIF(TRIM(b.primary_guest_name), ''), NULLIF(TRIM(g.primary_guest_name), ''), 'Guest') AS guest_name,
                COALESCE(g.father_husband_name, '') AS father_husband_name,
                COALESCE(g.age, 30) AS age,
                COALESCE(g.mobile_no, '') AS mobile_no,
                COALESCE(g.additional_guests, '') AS additional_guests,
                COALESCE(g.full_address, '') AS full_address,
                COALESCE(g.origin, '') AS origin,
                COALESCE(g.destination, '') AS destination,
                COALESCE(g.company_name, '') AS company_name,
                COALESCE(g.company_gst, '') AS company_gst,
                COALESCE(g.purpose_of_visit, 'Business') AS purpose_of_visit
            FROM bookings b
            LEFT JOIN guests g ON b.guest_id = g.guest_id
            LEFT JOIN facilities f ON LOWER(TRIM(b.facility_id)) = LOWER(TRIM(f.facility_id))
            WHERE UPPER(TRIM(b.status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED')
            ORDER BY b.facility_id ASC;
        """)

        if active_df is None or active_df.empty:
            st.info("ℹ️ Abhi koi bhi room Occupied nahi hai jiska GRC print kiya jaye.")
            return

        active_map = {
            f"Room {r['facility_id']} — {r['guest_name']} (Booking #{r['booking_id']})": r
            for _, r in active_df.iterrows()
        }
        chosen = st.selectbox("Select Occupied Room to Print Agreement Form:", list(active_map.keys()))
        row = active_map[chosen]

        grc_payload = {
            "booking_id": row["booking_id"],
            "checkin_time": str(row["check_in"])[:16],
            "checkout_date": str(row["expected_check_out"])[:10] if pd.notnull(row["expected_check_out"]) else "As per stay",
            "rooms": row["facility_id"],
            "source": row["booking_source"],
            "rate": f"{float(row['rate_applied']):,.0f}",
            "meal_plan": row["meal_plan"],
            "advance": f"{float(row['advance_amount']):,.0f}",
            "payment_mode": row["payment_mode"],
            "notes": row["notes"],
            "guest_name": row["guest_name"],
            "father_husband": row["father_husband_name"],
            "age": row["age"],
            "mobile_no": row["mobile_no"],
            "additional_guests": row["additional_guests"],
            "address": row["full_address"],
            "origin": row["origin"],
            "destination": row["destination"],
            "company_name": row["company_name"],
            "company_gst": row["company_gst"],
            "purpose": row["purpose_of_visit"],
            "staff_name": staff_display,
        }
        render_printable_grc(grc_payload)
        return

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
            default_checkout = pd.to_datetime(b_row['check_out']).date() if pd.notnull(b_row['check_out']) else (datetime.now(IST).date() + timedelta(days=1))
        except Exception:
            default_checkout = datetime.now(IST).date() + timedelta(days=1)

        with st.form("advance_checkin_form", clear_on_submit=False):
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("💳 Room, Tariff & Meal Plan")
                st.info(f"🚪 **Assigned Room:** {fid} | **Base MRP:** ₹{base_mrp:,.0f}/day | **Earlier Advance:** ₹{prev_advance:,.0f}")

                custom_rate = st.number_input(
                    "Confirmed Room Rate (₹ per day)",
                    value=float(base_mrp),
                    min_value=0.0,
                    step=100.0
                )
                if custom_rate != base_mrp and not can_override:
                    st.error("⚠️ Aapke account par price override permission disabled hai.")

                meal_plan = st.selectbox("🍳 Meal Plan / Breakfast Inclusion *", MEAL_PLANS, index=0)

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

            submit_adv = st.form_submit_button("✅ Confirm Arrival & Generate Agreement (GRC)", type="primary", use_container_width=True)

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
                        ist_now = datetime.now(IST).replace(tzinfo=None)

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

                        execute_query("""
                            UPDATE bookings
                            SET status = 'Active',
                                check_in = %s,
                                expected_check_out = %s,
                                primary_guest_name = %s,
                                rate_applied = %s,
                                meal_plan = %s,
                                advance_amount = %s,
                                payment_mode = %s,
                                notes = %s
                            WHERE booking_id = %s;
                        """, (
                            ist_now,
                            expected_checkout if expected_checkout else None,
                            g_name_safe, custom_rate, meal_plan[:55], total_advance,
                            payment_mode[:30], special_notes.strip(), b_id
                        ))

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

                        st.session_state["latest_grc_data"] = {
                            "booking_id": b_id,
                            "checkin_time": ist_now.strftime("%d-%b-%Y %I:%M %p"),
                            "checkout_date": expected_checkout.strftime("%d-%b-%Y") if expected_checkout else "As per stay",
                            "rooms": fid,
                            "source": b_row["booking_source"],
                            "rate": f"{custom_rate:,.0f}",
                            "meal_plan": meal_plan,
                            "advance": f"{total_advance:,.0f}",
                            "payment_mode": payment_mode,
                            "notes": special_notes.strip(),
                            "guest_name": g_name_safe,
                            "father_husband": father_husband_name.strip(),
                            "age": int(age),
                            "mobile_no": mobile_no.strip(),
                            "additional_guests": additional_guests.strip(),
                            "address": full_address.strip(),
                            "origin": origin.strip(),
                            "destination": destination.strip(),
                            "company_name": company_name.strip(),
                            "company_gst": company_gst.strip(),
                            "purpose": purpose_of_visit,
                            "staff_name": staff_display,
                        }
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

        selected_rooms = st.multiselect(
            "Select Inspected Room / Venue *",
            options=inspected_rooms['facility_id'].tolist(),
            placeholder="Ek ya multiple rooms choose karein..."
        )

        if selected_rooms:
            total_mrp = float(inspected_rooms[inspected_rooms['facility_id'].isin(selected_rooms)]['base_mrp'].sum())
            st.info(f"💡 Combined Base MRP ({len(selected_rooms)} Room/Venue): ₹{total_mrp:,.2f}/day")

            if scheduled_df is not None and not scheduled_df.empty:
                clash_adv = scheduled_df[scheduled_df['facility_id'].isin(selected_rooms)]
                if not clash_adv.empty:
                    warn_rooms = ", ".join(clash_adv['facility_id'].unique().tolist())
                    st.warning(f"⚠️ Dhyan dein: Room {warn_rooms} par Advance Booking scheduled hai! Agar wahi guest aaya hai toh upar 'Advance Booking Check-In' tab use karein.")
        else:
            total_mrp = 0.0

        ist_tomorrow = datetime.now(IST).date() + timedelta(days=1)
        # --- Repeat Guest Auto-Fill Lookup ---
        prefill_guest = {}
        lookup_mobile = st.text_input(
            "📱 Quick Repeat-Guest Lookup (10-Digit Mobile daal kar Enter dabayein)",
            max_chars=10,
            placeholder="Agar guest pehle aa chuka hai toh mobile number daalein..."
        )
        clean_lookup = "".join(ch for ch in lookup_mobile if ch.isdigit())
        if len(clean_lookup) == 10:
            rep_df = fetch_dataframe("""
                SELECT primary_guest_name, father_husband_name, age, mobile_no,
                       full_address, origin, destination, company_name, company_gst
                FROM guests
                WHERE RIGHT(REGEXP_REPLACE(COALESCE(mobile_no, ''), '[^0-9]', '', 'g'), 10) = %s
                ORDER BY guest_id DESC
                LIMIT 1;
            """, (clean_lookup,))
            if rep_df is not None and not rep_df.empty:
                prefill_guest = rep_df.iloc[0].to_dict()
                st.success(f"🌟 Repeat Guest Found: **{prefill_guest.get('primary_guest_name', '')}** — Purani details neeche auto-fill ho gayi hain!")
            else:
                st.caption("🆕 Naya guest hai — neeche details fill karein.")
        with st.form("checkin_form", clear_on_submit=False):
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("💳 Room, Tariff & Meal Plan")

                booking_source = st.selectbox(
                    "🌐 Booking Source / Channel *",
                    options=["Direct / Walk-In", "MakeMyTrip (MMT)", "Goibibo", "Agoda", "Booking.com", "Phone Booking", "Corporate"],
                    index=0
                )

                custom_rate = st.number_input(
                    "Customized Overridden Rate (₹ Total per day)",
                    value=float(total_mrp),
                    min_value=0.0,
                    step=100.0
                )

                if custom_rate != total_mrp and not can_override:
                    st.error("⚠️ Aapke account par price override permission disabled hai.")

                meal_plan = st.selectbox("🍳 Meal Plan / Breakfast Inclusion *", MEAL_PLANS, index=0)

                col_pay1, col_pay2 = st.columns(2)
                with col_pay1:
                    advance_paid = st.number_input("Advance Paid (₹)", min_value=0.0, value=0.0, step=100.0)
                with col_pay2:
                    payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI / Online", "Card", "Bank Transfer"])

                expected_checkout = st.date_input("Expected Check-Out Date", value=ist_tomorrow)

                special_notes = st.text_area(
                    "📌 Special Notes / Guest Remarks (Optional)",
                    placeholder="e.g. Extra mattress needed, Late check-out requested..."
                )

            with col2:
                st.subheader("👤 Guest Information")

                primary_guest_name = st.text_input(
                    "Primary Guest Name *",
                    value=str(prefill_guest.get("primary_guest_name") or ""),
                    placeholder="Enter Full Name"
                )
                additional_guests = st.text_area("Additional Guest Names & Details (Optional)", placeholder="Saath me rehne waale doosre guests ke naam...")

                col_g1, col_g2 = st.columns(2)
                with col_g1:
                    father_husband_name = st.text_input(
                        "Father / Husband Name",
                        value=str(prefill_guest.get("father_husband_name") or "")
                    )
                    age = st.number_input("Age", min_value=1, max_value=120, value=int(prefill_guest.get("age") or 30))
                with col_g2:
                    mobile_no = st.text_input(
                        "Mobile Number *",
                        value=clean_lookup if len(clean_lookup) == 10 else "",
                        max_chars=10,
                        placeholder="10 Digit Number"
                    )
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
                full_address = st.text_area("Full Address Tracking", value=str(prefill_guest.get("full_address") or ""), height=100)
            with col_a2:
                origin = st.text_input("Place of Origin (Coming From)", value=str(prefill_guest.get("origin") or ""))
                destination = st.text_input("Place of Destination (Going To)", value=str(prefill_guest.get("destination") or ""))
            with col_a3:
                company_name = st.text_input("Company Name (Corporate)", value=str(prefill_guest.get("company_name") or ""))
                company_gst = st.text_input("Company GSTIN", value=str(prefill_guest.get("company_gst") or ""))

            submit_button = st.form_submit_button("🚀 Complete Check-In & Generate Agreement (GRC)", use_container_width=True, type="primary")

            if submit_button:
                clean_mob = "".join(ch for ch in mobile_no if ch.isdigit())
                if not selected_rooms:
                    st.error("⚠️ Kam se kam ek room select karna zaroori hai!")
                elif not primary_guest_name.strip() or len(clean_mob) != 10:
                    st.error("⚠️ Primary Guest Name aur exact 10-digit Mobile Number mandatory hain!")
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
                        ist_now = datetime.now(IST).replace(tzinfo=None)
                        ist_today = datetime.now(IST).date()

                        execute_query("""
                            INSERT INTO guests (
                                guest_id, primary_guest_name, additional_guests, father_husband_name,
                                age, mobile_no, full_address, origin, destination,
                                company_name, company_gst, purpose_of_visit, id_proof_paths
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                        """, (
                            guest_id, g_name_safe, additional_guests.strip(),
                            father_husband_name.strip()[:45], int(age), clean_mob,
                            full_address.strip(), origin.strip()[:45], destination.strip()[:45],
                            company_name.strip()[:45], company_gst.strip()[:25],
                            purpose_of_visit[:45], doc_paths_str
                        ))

                        num_rooms = len(selected_rooms)
                        per_room_rate = custom_rate / num_rooms if num_rooms > 0 else 0
                        per_room_advance = advance_paid / num_rooms if num_rooms > 0 else 0
                        created_ids = []

                        for idx, r_id in enumerate(selected_rooms):
                            b_id = int(f"{int(time.time()) % 10000000}{idx+1}")
                            created_ids.append(str(b_id))
                            execute_query("""
                                INSERT INTO bookings (
                                    booking_id, facility_id, guest_id, primary_guest_name, check_in, expected_check_out,
                                    status, booking_source, rate_applied, meal_plan, advance_amount, payment_mode, notes
                                ) VALUES (%s, %s, %s, %s, %s, %s, 'Active', %s, %s, %s, %s, %s, %s);
                            """, (
                                b_id, r_id, guest_id, g_name_safe, ist_now,
                                expected_checkout if expected_checkout else None,
                                booking_source[:45], per_room_rate, meal_plan[:55], per_room_advance,
                                payment_mode[:30], special_notes.strip()
                            ))

                            execute_query("UPDATE facilities SET status = 'Occupied' WHERE facility_id = %s;", (r_id,))

                            execute_query("""
                                UPDATE bookings
                                SET status = 'Completed'
                                WHERE LOWER(TRIM(facility_id)) = LOWER(TRIM(%s))
                                  AND UPPER(TRIM(status)) IN ('SCHEDULED', 'UPCOMING')
                                  AND DATE(check_in) <= %s;
                            """, (r_id, ist_today))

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

                        st.session_state["latest_grc_data"] = {
                            "booking_id": ", ".join(created_ids),
                            "checkin_time": ist_now.strftime("%d-%b-%Y %I:%M %p"),
                            "checkout_date": expected_checkout.strftime("%d-%b-%Y") if expected_checkout else "As per stay",
                            "rooms": ", ".join(selected_rooms),
                            "source": booking_source,
                            "rate": f"{custom_rate:,.0f}",
                            "meal_plan": meal_plan,
                            "advance": f"{advance_paid:,.0f}",
                            "payment_mode": payment_mode,
                            "notes": special_notes.strip(),
                            "guest_name": g_name_safe,
                            "father_husband": father_husband_name.strip(),
                            "age": int(age),
                            "mobile_no": mobile_no.strip(),
                            "additional_guests": additional_guests.strip(),
                            "address": full_address.strip(),
                            "origin": origin.strip(),
                            "destination": destination.strip(),
                            "company_name": company_name.strip(),
                            "company_gst": company_gst.strip(),
                            "purpose": purpose_of_visit,
                            "staff_name": staff_display,
                        }
                        st.rerun()

                    except Exception as e:
                        st.error(f"❌ Error during check-in: {e}")