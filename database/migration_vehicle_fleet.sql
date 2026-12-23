USE sustainable_delivery;

-- ============================================================
-- ECO ROUTE - VEHICLE & FLEET MANAGEMENT MIGRATION
-- ============================================================

-- Add fuel type to vehicles
ALTER TABLE vehicles
ADD COLUMN fuel_type
ENUM('PETROL','DIESEL','ELECTRIC')
NOT NULL DEFAULT 'DIESEL'
AFTER vehicle_code;

-- Add maximum operating range
ALTER TABLE vehicles
ADD COLUMN max_range_km
DECIMAL(10,2)
NOT NULL DEFAULT 500
AFTER capacity_kg;

-- Assign vehicle to an Operations user
ALTER TABLE vehicles
ADD COLUMN assigned_user_id
INT NULL
AFTER status;

-- Vehicle creation timestamp
ALTER TABLE vehicles
ADD COLUMN created_at
TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

-- Foreign key: vehicle -> operations user
ALTER TABLE vehicles
ADD CONSTRAINT fk_vehicle_operator
FOREIGN KEY (assigned_user_id)
REFERENCES users(id)
ON DELETE SET NULL;

-- ============================================================
-- ROUTE RESULTS
-- Store the vehicle used for each optimization
-- ============================================================

ALTER TABLE route_results
ADD COLUMN vehicle_id
INT NULL
AFTER depot_delivery_id;

ALTER TABLE route_results
ADD CONSTRAINT fk_route_vehicle
FOREIGN KEY (vehicle_id)
REFERENCES vehicles(id)
ON DELETE SET NULL;