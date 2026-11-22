import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time
from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit
def render_operational_expenses_page(current_user=None, user_perms=None):
    st.title("💸 Daily Operational Expenses")
    with st.form("expense_form"):
        cat = st.selectbox("Category", ["Diesel", "Cleaning Stuff", "Pantry Food", "Salaries", "Others"])
        amt = st.number_input("Amount (₹)", min_value=1.0)
        desc = st.text_input("Description")
        if st.form_submit_button("Log Expense"):
            add_expense_with_inventory_sync(cat, amt, desc, current_user['user_id'])
            st.success("Expense Recorded!")
            
    if user_perms['can_view_financials']:
        st.subheader("Global Expense Summary (Manager / Admin Access)")
        st.dataframe(fetch_dataframe("SELECT * FROM expenses ORDER BY expense_id DESC;"))