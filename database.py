import streamlit as st
import psycopg2
from psycopg2 import pool
import pandas as pd
from contextlib import contextmanager

try:
    DB_CONFIG = {
        "host": st.secrets["DB_HOST"],
        "database": st.secrets["DB_NAME"],
        "user": st.secrets["DB_USER"],
        "password": st.secrets["DB_PASSWORD"],
        "port": st.secrets["DB_PORT"],
        "sslmode": "require",
        "keepalives": 1,
        "keepalives_idle": 30,
        "keepalives_interval": 10,
        "keepalives_count": 5,
    }
    connection_pool = psycopg2.pool.SimpleConnectionPool(1, 20, **DB_CONFIG)
except Exception as e:
    st.error(f"Asli Database Error ye hai: {e}")
    connection_pool = None


def _get_healthy_conn():
    conn = connection_pool.getconn()
    try:
        if conn.closed != 0:
            connection_pool.putconn(conn, close=True)
            conn = connection_pool.getconn()
        with conn.cursor() as cur:
            cur.execute("SET TIME ZONE 'Asia/Kolkata';")
        return conn
    except Exception:
        try:
            connection_pool.putconn(conn, close=True)
        except Exception:
            pass
        conn = connection_pool.getconn()
        with conn.cursor() as cur:
            cur.execute("SET TIME ZONE 'Asia/Kolkata';")
        return conn


@contextmanager
def get_db_connection():
    if connection_pool is None:
        raise Exception("Database connection pool is not initialized.")
    conn = _get_healthy_conn()
    broken = False
    try:
        yield conn
    except (psycopg2.InterfaceError, psycopg2.OperationalError):
        broken = True
        raise
    except Exception:
        if conn.closed == 0:
            conn.rollback()
        else:
            broken = True
        raise
    finally:
        try:
            connection_pool.putconn(conn, close=broken or (conn.closed != 0))
        except Exception:
            pass


def execute_query(query, params=None, fetch=False, commit=True):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            if commit:
                conn.commit()
            if fetch:
                return cur.fetchall()


def fetch_dataframe(query, params=None):
    with get_db_connection() as conn:
        return pd.read_sql(query, conn, params=params)


def log_audit_action(executed_by, action_type, facility_id=None, details=None):
    """Module 1.2: Global Automated Action Audit Log Engine."""
    query = """
        INSERT INTO audit_logs (executed_by, action_type, facility_id, details)
        VALUES (%s, %s, %s, %s);
    """
    execute_query(query, (executed_by, action_type, facility_id, details))


def get_live_room_matrix():
    query = """
        SELECT 
            f.facility_id,
            f.facility_type,
            f.base_mrp,
            f.status AS facility_status,
            b.booking_id,
            b.primary_guest_name AS guest_name,
            b.expected_check_out AS check_out,
            b.check_in,
            b.booking_source,
            b.notes,
            b.status AS booking_status
        FROM facilities f
        LEFT JOIN (
            SELECT DISTINCT ON (LOWER(TRIM(facility_id))) *
            FROM bookings
            WHERE UPPER(TRIM(status)) IN ('ACTIVE', 'CHECKED-IN', 'CHECKED IN', 'OCCUPIED', 'SCHEDULED')
            ORDER BY LOWER(TRIM(facility_id)), booking_id DESC
        ) b ON LOWER(TRIM(f.facility_id)) = LOWER(TRIM(b.facility_id))
        ORDER BY 
            CASE 
                WHEN f.facility_id ~ '^[0-9]+$' THEN CAST(f.facility_id AS INTEGER)
                ELSE 99999
            END,
            f.facility_id;
    """
    return fetch_dataframe(query)


try:
    execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS expected_check_out DATE;")
    execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS advance_amount NUMERIC DEFAULT 0;")
    execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payment_mode VARCHAR(50);")
except Exception as e:
    print(f"Migration note: {e}")