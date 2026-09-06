import streamlit as st
from database import fetch_dataframe, log_audit_action

def login_user(username, password):
    df = fetch_dataframe(
        "SELECT user_id, username, role FROM user_profiles WHERE user_id = %s AND password_hash = %s AND is_active = TRUE;",
        (username, password)
    )
    if not df.empty:
        user = df.iloc[0].to_dict()
        st.session_state['user'] = user
        log_audit_action(user['user_id'], "LOGIN", details="User logged in")
        return True
    return False

def logout_user():
    if 'user' in st.session_state and st.session_state['user']:
        log_audit_action(st.session_state['user']['user_id'], "LOGOUT", details="User logged out")
        st.session_state['user'] = None

def get_user_permissions(role):
    df = fetch_dataframe("SELECT * FROM permissions WHERE role = %s;", (role,))
    if not df.empty:
        return df.iloc[0].to_dict()
    return {"can_override_price": False, "can_view_financials": False, "can_manage_users": False}