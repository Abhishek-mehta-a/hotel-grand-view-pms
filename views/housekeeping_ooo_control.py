import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit
def render_housekeeping_ooo_control_page(current_user=None, user_perms=None):
    st.title("🧹 Housekeeping Inspector Panel")
    rooms_df = fetch_dataframe("SELECT facility_id, status FROM facilities ORDER BY facility_id;")
    
    col1, col2 = st.columns(2)
    with col1:
        selected_f = st.selectbox("Select Asset", rooms_df['facility_id'].tolist())
    with col2:
        new_status = st.selectbox("Set Sub-state Status", ["Clean", "Inspected", "Dirty", "OOO"])
        
    if st.button("Update Housekeeping Status"):
        execute_query("UPDATE facilities SET status = %s WHERE facility_id = %s;", (new_status, selected_f))
        log_audit_action(current_user['user_id'], "STATUS_CHANGE", facility_id=selected_f, details=f"Status set to {new_status}")
        st.success(f"Room {selected_f} updated to {new_status}!")
        st.rerun()