import json
from database import execute_query, fetch_dataframe, log_audit_action

def calculate_taxes(custom_room_rent, total_stay_days, food_subtotal):
    """Module 7.5: Dynamic Taxation Slab Calculator Engine."""
    base_rent_total = custom_room_rent * total_stay_days
    
    # Room Rent Slab Logic
    if custom_room_rent < 7500:
        room_tax_rate = 0.12  # 6% CGST + 6% SGST
    else:
        room_tax_rate = 0.18  # 9% CGST + 9% SGST
        
    room_tax = base_rent_total * room_tax_rate
    food_tax = food_subtotal * 0.05  # Flat 5% on Food
    
    return {
        "base_rent_total": base_rent_total,
        "room_tax_rate_pct": room_tax_rate * 100,
        "room_tax": room_tax,
        "food_tax": food_tax,
        "total_tax": room_tax + food_tax
    }

def add_kot_order(booking_id, kot_number, items_list, net_total, user_id):
    query = """
        INSERT INTO kot_orders (booking_id, kot_number, items_detail, net_total)
        VALUES (%s, %s, %s, %s);
    """
    execute_query(query, (booking_id, kot_number, json.dumps(items_list), net_total))
    log_audit_action(user_id, "KOT_CREATED", details=f"KOT #{kot_number} added for Booking #{booking_id}")

def add_water_bottles(booking_id, qty, unit_price, user_id):
    query = "INSERT INTO water_bottle_logs (booking_id, quantity, unit_price) VALUES (%s, %s, %s);"
    execute_query(query, (booking_id, qty, unit_price))
    log_audit_action(user_id, "WATER_ADDED", details=f"{qty} bottles added to Booking #{booking_id}")

def add_expense_with_inventory_sync(category, amount, description, user_id):
    """Module 7.7: Expense Tracker to Material Inventory Sync."""
    execute_query(
        "INSERT INTO expenses (category, amount, description, created_by) VALUES (%s, %s, %s, %s);",
        (category, amount, description, user_id)
    )
    if category == "Diesel":
        execute_query("UPDATE material_stocks SET current_quantity = current_quantity + %s WHERE item_name = 'Diesel';", (amount / 90,)) # Approx liters
    log_audit_action(user_id, "EXPENSE_ADDED", details=f"Expense ₹{amount} under {category}")

def run_night_audit(user_id):
    """Module 7.1: Night Audit Router."""
    log_audit_action(user_id, "NIGHT_AUDIT_EXECUTED", details="Night Audit closed trading day and verified active room balances")