import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit
def render_room_service_kot_page(current_user=None):
    st.title("🍽️ Active Room Service Operations")
    active_b = fetch_dataframe("""
        SELECT b.booking_id, b.facility_id, g.primary_guest_name 
        FROM bookings b JOIN guests g ON b.guest_id = g.guest_id 
        WHERE b.status = 'Active';
    """)
    if active_b.empty:
        st.info("Koi active check-in room nahi hai.")
    else:
        selected_b_id = st.selectbox("Select Active Room", active_b['booking_id'].tolist(), format_func=lambda x: f"Room {active_b[active_b['booking_id']==x]['facility_id'].values[0]} ({active_b[active_b['booking_id']==x]['primary_guest_name'].values[0]})")
        
        tab1, tab2 = st.tabs(["Add Food KOT", "Add Water Bottles"])
        with tab1:
            kot_num = st.text_input("KOT Ticket Number", value=f"KOT-{int(datetime.now().timestamp())}")
            item = st.text_input("Item Name")
            qty = st.number_input("Qty", value=1, min_value=1)
            price = st.number_input("Item Price (₹)", value=100)
            if st.button("Submit KOT"):
                add_kot_order(selected_b_id, kot_num, [{"item": item, "qty": qty, "price": price}], qty * price, current_user['user_id'])
                st.success("KOT Added to Room Ledger!")
        
        with tab2:
            w_qty = st.number_input("Water Bottles Quantity", min_value=1, value=2)
            if st.button("Add Water Bottles"):
                add_water_bottles(selected_b_id, w_qty, 20, current_user['user_id'])
                st.success(f"{w_qty} Water Bottles added!")