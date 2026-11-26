import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import os
import time

from views.checkin import render_checkin_page
from views.room_matrix import render_room_matrix_page
from views.room_service_kot import render_room_service_kot_page
from views.checkout_gst_billing import render_checkout_billing_page
from views.audit_night_audit import render_audit_night_audit_page
from views.housekeeping_ooo_control import render_housekeeping_ooo_control_page
from views.operational_expenses import render_operational_expenses_page
from views.advance_booking import render_advance_booking_page

from database import fetch_dataframe, execute_query, log_audit_action
from auth import login_user, logout_user, get_user_permissions
from services import calculate_taxes, add_kot_order, add_water_bottles, add_expense_with_inventory_sync, run_night_audit

# Page Configuration
st.set_page_config(
    page_title="Hotel Grand View - Luxury PMS",
    page_icon="🏨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== UNIFIED LIGHT-GREY WORKSPACE + SLATE-DARK SIDEBAR ====================
st.markdown("""
<style>
    /* 1. Top Black Strip Hatayein aur Light-Grey Se Blend Karein */
    header[data-testid="stHeader"] {
        background-color: #F1F5F9 !important;
        height: 2.2rem !important;
    }
    [data-testid="stDecoration"] {
        display: none !important;
    }

    /* 2. Main Workspace & Compact Page Padding */
    .stApp, [data-testid="stAppViewContainer"] {
        background-color: #F1F5F9 !important;
        color: #0F172A !important;
        font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
    }
    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 0.8rem !important;
        max-width: 100% !important;
    }

    /* 3. Left Sidebar: Sleek Slate-Dark Theme */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1E293B 0%, #0F172A 100%) !important;
        border-right: 1px solid #334155 !important;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #F8FAFC !important;
    }
    [data-testid="stSidebar"] button {
        background-color: #334155 !important;
        color: #F8FAFC !important;
        border: 1px solid #475569 !important;
    }
    [data-testid="stSidebar"] button:hover {
        background-color: #475569 !important;
        border-color: #94A3B8 !important;
    }

    /* 4. Compact Top Header Bar */
    .top-brand-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        padding: 10px 20px;
        border-radius: 10px;
        border: 1px solid #CBD5E1;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.10);
    }
    .top-brand-header h1 { color: #F8FAFC !important; font-size: 1.3rem !important; }
    .top-brand-header p { color: #94A3B8 !important; font-size: 0.75rem !important; }

    /* 5. Dark Readable Labels & Headings on Light-Grey Screen */
    [data-testid="stMain"] [data-testid="stWidgetLabel"] p,
    [data-testid="stMain"] [data-testid="stWidgetLabel"] label,
    [data-testid="stMain"] [data-testid="stExpander"] summary,
    [data-testid="stMain"] [data-testid="stExpander"] summary span,
    [data-testid="stMain"] [data-testid="stCaptionContainer"] {
        color: #0F172A !important;
        font-weight: 600 !important;
    }
    [data-testid="stMain"] h1:not(.top-brand-header h1),
    [data-testid="stMain"] h2:not(.top-brand-header h2),
    [data-testid="stMain"] h3:not(.top-brand-header h3) {
        color: #0F172A !important;
    }

    /* 6. Compact KPI Metric Cards */
    [data-testid="stMetricValue"] {
        font-size: 1.45rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.75rem !important;
        color: #475569 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* 7. Custom Status Badges */
    .badge {
        display: inline-block;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .badge-clean { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
    .badge-occupied { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }
    .badge-upcoming { background: #FEF3C7; color: #92400E; border: 1px solid #FCD34D; }
    .badge-dirty { background: #FFEDD5; color: #9A3412; border: 1px solid #FDBA74; }
    .badge-ooo { background: #E2E8F0; color: #475569; border: 1px solid #CBD5E1; }

    /* 8. Zero White-Flash / No Screen Dimming on Click */
    [data-stale="true"],
    .stale-element,
    [data-testid="stAppViewBlockContainer"] {
        opacity: 1 !important;
        transition: none !important;
    }
    [data-testid="stStatusWidget"] {
        visibility: hidden !important;
    }

    /* 9. Sleek Rectangular Date Navigator & Popover Button */
    [data-testid="stMain"] .st-key-prev_day_btn button,
    [data-testid="stMain"] .st-key-next_day_btn button,
    [data-testid="stMain"] .st-key-today_btn button,
    [data-testid="stMain"] [data-testid="stPopover"] > button {
        height: 36px !important;
        min-height: 36px !important;
        padding: 0px 6px !important;
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.82rem !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
    }
    [data-testid="stMain"] .st-key-prev_day_btn button:hover,
    [data-testid="stMain"] .st-key-next_day_btn button:hover,
    [data-testid="stMain"] .st-key-today_btn button:hover,
    [data-testid="stMain"] [data-testid="stPopover"] > button:hover {
        background-color: #F8FAFC !important;
        border-color: #0284C7 !important;
        color: #0284C7 !important;
    }
    [data-testid="stDateInput"] > div > div {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 6px !important;
        height: 36px !important;
        min-height: 36px !important;
    }
    [data-testid="stDateInput"] input {
        color: #0F172A !important;
        font-weight: 600 !important;
        text-align: center !important;
    }
</style>
""", unsafe_allow_html=True)

# Authentication Session Check
if 'user' not in st.session_state or st.session_state['user'] is None:
    st.title("🏨 Hotel Grand View - System Login")
    col1, col2 = st.columns([1, 2])
    with col1:
        u_id = st.selectbox("Select User Account", ["Admin", "Ayaz", "Rishu", "Abhishek", "Shushanto"])
        pwd = st.text_input("Password", type="password")
        if st.button("Login"):
            if login_user(u_id, pwd):
                st.success("Login Successful!")
                st.rerun()
            else:
                st.error("Invalid Credentials")
    st.stop()

current_user = st.session_state['user']
user_perms = get_user_permissions(current_user['role'])

with st.sidebar:
    st.markdown("""
        <div style="padding: 10px 0 15px 0; border-bottom: 1px solid #334155; margin-bottom: 15px; text-align: center;">
            <h2 style="color: #F59E0B; font-size: 1.2rem; margin: 0; font-weight: 800; letter-spacing: 0.1em;">GRAND VIEW</h2>
            <span style="color: #94A3B8; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.1em;">Luxury Hospitality Suite</span>
        </div>
    """, unsafe_allow_html=True)

st.sidebar.title(f"👤 {current_user['username']}")
st.sidebar.caption(f"Role: {current_user['role']}")

if st.sidebar.button("Logout"):
    logout_user()
    st.rerun()

options = [
    "💻 Live Room Matrix Grid",
    "📅 Advance Booking Scheduler",
    "🔑 Guest Check-In",
    "🍽️ Room Service & KOT",
    "🧾 Checkout & GST Billing",
    "🧹 Housekeeping & OOO Control",
    "💸 Operational Expenses",
    "📊 Audit Logs & Night Audit"
]
if "redirect_to_menu" in st.session_state:
    st.session_state["menu"] = st.session_state.pop("redirect_to_menu")
menu = st.sidebar.radio("Main Navigation", options, key="menu")
if "checkin_celebration" in st.session_state:
    celeb_msg = st.session_state.pop("checkin_celebration")
    st.toast(celeb_msg, icon="🎉")
    st.markdown("""
    <style>
    @keyframes grandFall {
        0% { transform: translateY(-10vh) rotate(0deg); opacity: 1; }
        100% { transform: translateY(105vh) rotate(720deg); opacity: 0; }
    }
    .gv-confetti {
        position: fixed; top: -20px; width: 10px; height: 15px;
        border-radius: 3px; z-index: 999999; pointer-events: none;
        animation: grandFall 2.6s ease-out forwards;
    }
    </style>
    <div class="gv-confetti" style="left:8%; background:#F59E0B; animation-delay:0.0s;"></div>
    <div class="gv-confetti" style="left:18%; background:#10B981; animation-delay:0.2s;"></div>
    <div class="gv-confetti" style="left:28%; background:#FBBF24; animation-delay:0.1s;"></div>
    <div class="gv-confetti" style="left:40%; background:#34D399; animation-delay:0.3s;"></div>
    <div class="gv-confetti" style="left:52%; background:#F59E0B; animation-delay:0.15s;"></div>
    <div class="gv-confetti" style="left:64%; background:#10B981; animation-delay:0.25s;"></div>
    <div class="gv-confetti" style="left:76%; background:#FBBF24; animation-delay:0.05s;"></div>
    <div class="gv-confetti" style="left:88%; background:#34D399; animation-delay:0.2s;"></div>
    <div class="gv-confetti" style="left:95%; background:#F59E0B; animation-delay:0.12s;"></div>
    """, unsafe_allow_html=True)

# ==================== TOP BRANDING BANNER ====================
st.markdown("""
    <div class="top-brand-header">
        <div>
            <h1 style="color: #F8FAFC; margin: 0; font-size: 1.3rem; font-weight: 800; letter-spacing: 0.05em;">
                🏨 HOTEL GRAND VIEW
            </h1>
            <p style="color: #94A3B8; margin: 2px 0 0 0; font-size: 0.75rem; font-weight: 500;">
                Property Management System • Live Operational Control Center
            </p>
        </div>
        <div style="text-align: right;">
            <span style="background: rgba(16, 185, 129, 0.15); color: #34D399; padding: 6px 12px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; border: 1px solid rgba(16, 185, 129, 0.3);">
                ● SYSTEM LIVE
            </span>
        </div>
    </div>
""", unsafe_allow_html=True)

# ==================== MODULE ROUTER ====================
if menu == "💻 Live Room Matrix Grid":
    render_room_matrix_page()

elif menu == "📅 Advance Booking Scheduler":
    render_advance_booking_page(current_user)

elif menu == "🔑 Guest Check-In":
    render_checkin_page(current_user, user_perms)

elif menu == "🍽️ Room Service & KOT":
    render_room_service_kot_page(current_user)

elif "Checkout" in menu:
    render_checkout_billing_page(current_user, user_perms)

elif menu == "🧹 Housekeeping & OOO Control":
    render_housekeeping_ooo_control_page(current_user, user_perms)

elif menu == "💸 Operational Expenses":
    render_operational_expenses_page(current_user, user_perms)

elif menu == "📊 Audit Logs & Night Audit":
    render_audit_night_audit_page(current_user, user_perms)