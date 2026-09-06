-- ====================================================================
-- HOTEL GRAND VIEW - ENTERPRISE DATABASE SCHEMA & INITIAL SEEDING
-- ====================================================================

-- 1. DROP EXISTING TABLES IF RE-INITIALIZING
DROP TABLE IF EXISTS corporate_debtors CASCADE;
DROP TABLE IF EXISTS water_bottle_logs CASCADE;
DROP TABLE IF EXISTS kot_orders CASCADE;
DROP TABLE IF EXISTS laundry_logs CASCADE;
DROP TABLE IF EXISTS material_stocks CASCADE;
DROP TABLE IF EXISTS expenses CASCADE;
DROP TABLE IF EXISTS audit_logs CASCADE;
DROP TABLE IF EXISTS bookings CASCADE;
DROP TABLE IF EXISTS guests CASCADE;
DROP TABLE IF EXISTS facilities CASCADE;
DROP TABLE IF EXISTS user_profiles CASCADE;
DROP TABLE IF EXISTS permissions CASCADE;

-- 2. USER PROFILES & AUTHENTICATION (Module 1)
CREATE TABLE user_profiles (
    user_id VARCHAR(50) PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    role VARCHAR(30) NOT NULL, -- 'Admin', 'Manager', 'Receptionist'
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

-- Seed Staff & Admin Accounts
INSERT INTO user_profiles (user_id, username, role, password_hash) VALUES
('Admin', 'System Administrator', 'Admin', 'admin123'),
('Ayaz', 'Ayaz (Manager/Receptionist)', 'Manager', 'ayaz123'),
('Rishu', 'Rishu', 'Receptionist', 'rishu123'),
('Abhishek', 'Abhishek', 'Receptionist', 'abhi123'),
('Shushanto', 'Shushanto', 'Receptionist', 'shu123');

-- 3. PERMISSIONS TABLE (Module 1)
CREATE TABLE permissions (
    role VARCHAR(30) PRIMARY KEY,
    can_override_price BOOLEAN DEFAULT FALSE,
    can_view_financials BOOLEAN DEFAULT FALSE,
    can_manage_users BOOLEAN DEFAULT FALSE
);

INSERT INTO permissions (role, can_override_price, can_view_financials, can_manage_users) VALUES
('Admin', TRUE, TRUE, TRUE),
('Manager', TRUE, TRUE, FALSE),
('Receptionist', FALSE, FALSE, FALSE);

-- 4. ACTION AUDIT LOG ENGINE (Module 1)
CREATE TABLE audit_logs (
    log_id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    facility_id VARCHAR(50),
    action_type VARCHAR(100) NOT NULL,
    executed_by VARCHAR(50) REFERENCES user_profiles(user_id),
    details TEXT
);

-- 5. ROOMS AND VENUES INVENTORY (Module 2)
CREATE TABLE facilities (
    facility_id VARCHAR(50) PRIMARY KEY,
    facility_type VARCHAR(50) NOT NULL, -- 'Deluxe', 'Semi Deluxe', 'Non AC', 'Suite', 'Venue', 'Banquet Room'
    base_mrp NUMERIC NOT NULL,
    status VARCHAR(20) DEFAULT 'Inspected', -- 'Clean', 'Inspected', 'Occupied', 'Dirty', 'OOO'
    is_venue BOOLEAN DEFAULT FALSE
);

-- Seed Rooms & Venues Inventory
INSERT INTO facilities (facility_id, facility_type, base_mrp, status, is_venue) VALUES
-- Deluxe Rooms (Base MRP 2800)
('301', 'Deluxe', 2800, 'Inspected', FALSE),
('302', 'Deluxe', 2800, 'Inspected', FALSE),
('303', 'Deluxe', 2800, 'Inspected', FALSE),
('304', 'Deluxe', 2800, 'Inspected', FALSE),
('305', 'Deluxe', 2800, 'Inspected', FALSE),
('306', 'Deluxe', 2800, 'Inspected', FALSE),
('307', 'Deluxe', 2800, 'Inspected', FALSE),
('308', 'Deluxe', 2800, 'Inspected', FALSE),
('309', 'Deluxe', 2800, 'Inspected', FALSE),
('310', 'Deluxe', 2800, 'Inspected', FALSE),
-- Semi Deluxe Rooms (Base MRP 2300)
('312', 'Semi Deluxe', 2300, 'Inspected', FALSE),
('314', 'Semi Deluxe', 2300, 'Inspected', FALSE),
('315', 'Semi Deluxe', 2300, 'Inspected', FALSE),
('316', 'Semi Deluxe', 2300, 'Inspected', FALSE),
('317', 'Semi Deluxe', 2300, 'Inspected', FALSE),
-- Non AC Room (Base MRP 1800)
('311', 'Non AC', 1800, 'Inspected', FALSE),
-- Suite Room (Base MRP 4500)
('318', 'Suite Room', 4500, 'Inspected', FALSE),
-- Venues & Banquet Facilities
('Banquet Hall', 'Venue', 25000, 'Inspected', TRUE),
('Mini Hall', 'Venue', 15000, 'Inspected', TRUE),
('Party Lawn', 'Venue', 35000, 'Inspected', TRUE),
('B01', 'Banquet Room', 2500, 'Inspected', FALSE),
('B02', 'Banquet Room', 2500, 'Inspected', FALSE),
('B03', 'Banquet Room', 2500, 'Inspected', FALSE);

-- 6. GUEST PROFILES (Module 3)
CREATE TABLE guests (
    guest_id VARCHAR(50) PRIMARY KEY,
    primary_guest_name VARCHAR(150) NOT NULL,
    additional_guests TEXT, -- JSON string or comma separated names
    father_husband_name VARCHAR(150),
    age INT,
    mobile_no VARCHAR(15) NOT NULL,
    full_address TEXT,
    origin VARCHAR(100),
    destination VARCHAR(100),
    company_name VARCHAR(150),
    company_gst VARCHAR(30),
    purpose_of_visit VARCHAR(50),
    nationality VARCHAR(50) DEFAULT 'Indian',
    id_proof_paths TEXT NOT NULL -- Linked Scan/Photo Paths
);

-- 7. BOOKINGS & ADVANCE RESERVATIONS (Module 3 & 5)
CREATE TABLE bookings (
    booking_id SERIAL PRIMARY KEY,
    guest_id VARCHAR(50) REFERENCES guests(guest_id),
    facility_id VARCHAR(50) REFERENCES facilities(facility_id),
    check_in TIMESTAMP NOT NULL,
    check_out TIMESTAMP,
    override_rate NUMERIC NOT NULL,
    advance_amount NUMERIC DEFAULT 0,
    booking_type VARCHAR(20) DEFAULT 'Direct', -- 'Direct', 'Advance', 'OTA'
    status VARCHAR(20) DEFAULT 'Active', -- 'Active', 'Completed', 'Cancelled'
    is_bill_to_company BOOLEAN DEFAULT FALSE,
    created_by VARCHAR(50) REFERENCES user_profiles(user_id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. DAILY OPERATIONAL EXPENSES & MATERIAL STOCKS (Module 4 & 7)
CREATE TABLE expenses (
    expense_id SERIAL PRIMARY KEY,
    expense_date DATE DEFAULT CURRENT_DATE,
    category VARCHAR(50) NOT NULL, -- 'Diesel', 'Cleaning Stuff', 'Pantry Food', 'Salaries', 'Others'
    amount NUMERIC NOT NULL,
    description TEXT,
    created_by VARCHAR(50) REFERENCES user_profiles(user_id)
);

CREATE TABLE material_stocks (
    stock_id SERIAL PRIMARY KEY,
    item_name VARCHAR(100) UNIQUE NOT NULL,
    current_quantity NUMERIC DEFAULT 0,
    unit VARCHAR(20) NOT NULL
);

INSERT INTO material_stocks (item_name, current_quantity, unit) VALUES
('Diesel', 100, 'Liters'),
('Cleaning Soap/Chemicals', 50, 'Units');

-- 9. LAUNDRY TRACKING (Module 4)
CREATE TABLE laundry_logs (
    laundry_id SERIAL PRIMARY KEY,
    booking_id INT REFERENCES bookings(booking_id),
    facility_id VARCHAR(50) REFERENCES facilities(facility_id),
    item_type VARCHAR(50) NOT NULL,
    quantity INT NOT NULL,
    price_per_piece NUMERIC NOT NULL,
    total_cost NUMERIC GENERATED ALWAYS AS (quantity * price_per_piece) STORED,
    is_guest_facing BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 10. ROOM SERVICE KOT & WATER BOTTLE TRACKER (Module 6 & 7)
CREATE TABLE kot_orders (
    kot_id SERIAL PRIMARY KEY,
    booking_id INT REFERENCES bookings(booking_id),
    kot_number VARCHAR(50) UNIQUE NOT NULL,
    items_detail JSONB NOT NULL, -- Array of items: [{item: "Chicken Curry", qty: 1, price: 350}]
    net_total NUMERIC NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE water_bottle_logs (
    water_id SERIAL PRIMARY KEY,
    booking_id INT REFERENCES bookings(booking_id),
    quantity INT NOT NULL,
    unit_price NUMERIC DEFAULT 20,
    total_cost NUMERIC GENERATED ALWAYS AS (quantity * unit_price) STORED,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 11. CORPORATE DEBTORS CENTRAL TABLE (Module 7)
CREATE TABLE corporate_debtors (
    debtor_id SERIAL PRIMARY KEY,
    company_name VARCHAR(150) NOT NULL,
    company_gst VARCHAR(30),
    booking_id INT REFERENCES bookings(booking_id),
    amount_due NUMERIC NOT NULL,
    status VARCHAR(20) DEFAULT 'Pending', -- 'Pending', 'Settled'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
