import psycopg2
from psycopg2 import pool
import pandas as pd
from contextlib import contextmanager

DB_CONFIG = {
    "host": "127.0.0.1",
    "database": "hotel_db",
    "user": "postgres",
    "password": "admin123",  # Apna pgAdmin password yahan rakhein
    "port": "5432"
}

try:
    connection_pool = psycopg2.pool.SimpleConnectionPool(1, 20, **DB_CONFIG)
except Exception as e:
    connection_pool = None

@contextmanager
def get_db_connection():
    if connection_pool is None:
        raise Exception("Database connection pool is not initialized.")
    conn = connection_pool.getconn()
    try:
        yield conn
    finally:
        connection_pool.putconn(conn)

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
        INSERT INTO audit_logs (facility_id, action_type, executed_by, details)
        VALUES (%s, %s, %s, %s);
    """
    execute_query(query, (facility_id, action_type, executed_by, details))

def get_live_room_matrix():
    query = """
        SELECT 
            f.facility_id, 
            f.facility_type, 
            f.daily_rate, 
            f.status,
            g.guest_name,
            b.check_out
        FROM facilities f
        LEFT JOIN bookings b ON f.facility_id = b.facility_id AND b.status = 'Active'
        LEFT JOIN guests g ON b.guest_id = g.guest_id
        ORDER BY f.facility_id;
    """
    return fetch_dataframe(query)

# database.py ke end me paste karein:
try:
    execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS expected_check_out DATE;")
    execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS advance_amount NUMERIC DEFAULT 0;")
    execute_query("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payment_mode VARCHAR(50);")
except Exception as e:
    print(f"Migration note: {e}")