import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit
def render_audit_logs_night_audit_page(current_user=None, user_perms=None):
    st.title("📊 System Audit Trail & End of Day Audit")
    if st.button("Run Night Audit Program"):
        run_night_audit(current_user['user_id'])
        st.success("Night Audit execution complete!")
        
    if user_perms['can_view_financials']:
        st.subheader("System Action Audit Logs")
        st.dataframe(fetch_dataframe("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT 50;"))