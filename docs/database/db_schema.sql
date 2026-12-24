-- ============================================================================
-- SQL SCHEMA DECLARATIONS FOR POSTGRESQL (GMAO / CMMS)
-- ============================================================================

-- Recommended: run as a single transaction when applying to production.
BEGIN;

-- Helper: timestamp trigger to auto-update `updated_at`
CREATE OR REPLACE FUNCTION trigger_set_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Enumerated types for stricter domain constraints
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'work_order_type') THEN
        CREATE TYPE work_order_type AS ENUM ('Corrective','Preventive','Inspection','Other');
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'work_order_status') THEN
        CREATE TYPE work_order_status AS ENUM ('Planifiée','En cours','Clôturée','Annulée');
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'priority_type') THEN
        CREATE TYPE priority_type AS ENUM ('Faible','Moyenne','Haute','Critique');
    END IF;
END$$;

-- Roles Table
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    -- store permissions as JSONB for structured policies and fast queries
    permissions JSONB DEFAULT '[]'::JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_roles_name ON roles(name);
CREATE TRIGGER roles_set_timestamp BEFORE UPDATE ON roles FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Users Table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(100) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role_id INTEGER REFERENCES roles(id) ON DELETE SET NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE TRIGGER users_set_timestamp BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Categories Table
CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_categories_name ON categories(name);

-- Departments Table
CREATE TABLE departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_departments_name ON departments(name);

-- Locations Table
CREATE TABLE locations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_locations_name ON locations(name);

-- Suppliers Table
CREATE TABLE suppliers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    address VARCHAR(255),
    contact_name VARCHAR(100),
    email VARCHAR(100),
    phone VARCHAR(50),
    website VARCHAR(255),
    delivery_time INTEGER DEFAULT 7,
    rating REAL DEFAULT 5.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_suppliers_name ON suppliers(name);
CREATE TRIGGER suppliers_set_timestamp BEFORE UPDATE ON suppliers FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Equipments Table
CREATE TABLE equipments (
    id SERIAL PRIMARY KEY,
    equipment_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    qr_code VARCHAR(200),
    barcode VARCHAR(100),
    serial_number VARCHAR(100),
    asset_number VARCHAR(100),
    photo_main VARCHAR(255),
    model VARCHAR(100),
    manufacturer VARCHAR(100),
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    location_id INTEGER REFERENCES locations(id) ON DELETE SET NULL,
    production_line VARCHAR(100),
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    date_manufactured TIMESTAMP WITH TIME ZONE,
    date_purchased TIMESTAMP WITH TIME ZONE,
    date_installed TIMESTAMP WITH TIME ZONE,
    date_warranty_end TIMESTAMP WITH TIME ZONE,
    status VARCHAR(50) DEFAULT 'En marche',
    description TEXT,
    notes TEXT
    ,created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    ,updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_equipments_equipment_id ON equipments(equipment_id);
CREATE INDEX IF NOT EXISTS idx_equipments_serial_number ON equipments(serial_number);
CREATE INDEX IF NOT EXISTS idx_equipments_asset_number ON equipments(asset_number);
CREATE TRIGGER equipments_set_timestamp BEFORE UPDATE ON equipments FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

CREATE TABLE equipment_photos (
    id SERIAL PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipments(id) ON DELETE CASCADE,
    file_url VARCHAR(255) NOT NULL,
    caption VARCHAR(255),
    is_main BOOLEAN DEFAULT FALSE,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_equipment_photos_equipment_id ON equipment_photos(equipment_id);

-- Spare Parts Table
CREATE TABLE spare_parts (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    photo VARCHAR(255),
    quantity INTEGER DEFAULT 0,
    min_stock INTEGER DEFAULT 5,
    max_stock INTEGER DEFAULT 100,
    location VARCHAR(100),
    -- currency-aware fixed precision for monetary values
    price NUMERIC(10,2) DEFAULT 0.00,
    lead_time INTEGER DEFAULT 5,
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL
    ,created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    ,updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_spare_parts_code ON spare_parts(code);
CREATE TRIGGER spare_parts_set_timestamp BEFORE UPDATE ON spare_parts FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Equipment <-> Spare Parts (N:N compatibility association)
CREATE TABLE equipment_spare_part (
    equipment_id INTEGER REFERENCES equipments(id) ON DELETE CASCADE,
    spare_part_id INTEGER REFERENCES spare_parts(id) ON DELETE CASCADE,
    PRIMARY KEY (equipment_id, spare_part_id)
);

-- Work Orders (Interventions)
CREATE TABLE work_orders (
    id SERIAL PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    type work_order_type DEFAULT 'Corrective',
    status work_order_status DEFAULT 'Planifiée',
    priority priority_type DEFAULT 'Moyenne',
    scheduled_date TIMESTAMP WITH TIME ZONE NOT NULL,
    estimated_duration REAL,
    actual_duration REAL,
    closed_at TIMESTAMP WITH TIME ZONE,
    equipment_id INTEGER REFERENCES equipments(id) ON DELETE CASCADE,
    assigned_tech_id INTEGER REFERENCES users(id) ON DELETE SET NULL
    ,created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    ,updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_work_orders_scheduled_date ON work_orders(scheduled_date);
CREATE INDEX IF NOT EXISTS idx_work_orders_status ON work_orders(status);
CREATE TRIGGER work_orders_set_timestamp BEFORE UPDATE ON work_orders FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Checklist Items
CREATE TABLE checklist_items (
    id SERIAL PRIMARY KEY,
    work_order_id INTEGER REFERENCES work_orders(id) ON DELETE CASCADE,
    description VARCHAR(255) NOT NULL,
    checked BOOLEAN DEFAULT FALSE,
    type VARCHAR(50) DEFAULT 'checkbox',
    numeric_value REAL,
    numeric_unit VARCHAR(20),
    pass_fail VARCHAR(20),
    comment TEXT,
    signature_data TEXT,
    photo_url VARCHAR(255)
);
CREATE INDEX IF NOT EXISTS idx_checklist_items_work_order_id ON checklist_items(work_order_id);

-- Purchase Orders (Bons de commande)
CREATE TABLE purchase_orders (
    id SERIAL PRIMARY KEY,
    order_number VARCHAR(50) UNIQUE NOT NULL,
    -- keep supplier if supplier deleted, set NULL to preserve PO record
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    order_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    delivery_date TIMESTAMP WITH TIME ZONE,
    status VARCHAR(50) DEFAULT 'Besoin',
    total_amount NUMERIC(12,2) DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_purchase_orders_order_number ON purchase_orders(order_number);
CREATE TRIGGER purchase_orders_set_timestamp BEFORE UPDATE ON purchase_orders FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Purchase Order Items
CREATE TABLE purchase_order_items (
    id SERIAL PRIMARY KEY,
    purchase_order_id INTEGER REFERENCES purchase_orders(id) ON DELETE CASCADE,
    spare_part_id INTEGER REFERENCES spare_parts(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(10,2) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_purchase_order_items_purchase_order_id ON purchase_order_items(purchase_order_id);

-- Maintenance Plans
CREATE TABLE maintenance_plans (
    id SERIAL PRIMARY KEY,
    equipment_id INTEGER REFERENCES equipments(id) ON DELETE CASCADE,
    title VARCHAR(100) NOT NULL,
    interval_days INTEGER NOT NULL,
    last_done TIMESTAMP WITH TIME ZONE,
    next_due TIMESTAMP WITH TIME ZONE NOT NULL,
    checklist_template TEXT
    ,created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    ,updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_maintenance_plans_next_due ON maintenance_plans(next_due);
CREATE TRIGGER maintenance_plans_set_timestamp BEFORE UPDATE ON maintenance_plans FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Documents
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    equipment_id INTEGER REFERENCES equipments(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL,
    file_url VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_documents_equipment_id ON documents(equipment_id);

-- Photos
CREATE TABLE photos (
    id SERIAL PRIMARY KEY,
    work_order_id INTEGER REFERENCES work_orders(id) ON DELETE CASCADE,
    file_url VARCHAR(255) NOT NULL,
    description VARCHAR(255),
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_photos_work_order_id ON photos(work_order_id);

-- Notifications
CREATE TABLE notifications (
    id SERIAL PRIMARY KEY,
    type VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER notifications_set_timestamp BEFORE UPDATE ON notifications FOR EACH ROW EXECUTE FUNCTION trigger_set_timestamp();

-- Audit Logs
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    target_type VARCHAR(50),
    target_id INTEGER,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id);

-- ============================================================================
-- INITIAL DATA INSERTIONS
-- ============================================================================
INSERT INTO roles (id, name, permissions) VALUES 
(1, 'Admin', '[("all")]'::jsonb),
(2, 'Responsable Maintenance', '["create","read","update","delete_equipments","assign_tech","validate"]'::jsonb),
(3, 'Technicien', '["read_work_orders","check_list","close_work_order"]'::jsonb);

COMMIT;
