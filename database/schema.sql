CREATE DATABASE IF NOT EXISTS sustainable_delivery;
USE sustainable_delivery;
CREATE TABLE IF NOT EXISTS users(id INT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(120) NOT NULL,email VARCHAR(190) UNIQUE NOT NULL,password_hash VARCHAR(255) NOT NULL,role ENUM('ADMIN','OPERATIONS') NOT NULL DEFAULT 'OPERATIONS',active BOOLEAN DEFAULT TRUE,must_change_password BOOLEAN NOT NULL DEFAULT FALSE,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS archived_users(
    archive_id INT AUTO_INCREMENT PRIMARY KEY,
    original_user_id INT NOT NULL,
    name VARCHAR(120),
    email VARCHAR(190) NOT NULL,
    role VARCHAR(30),
    original_created_at TIMESTAMP NULL,
    archived_by INT NULL,
    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    archive_reason VARCHAR(255) DEFAULT 'Removed by administrator',
    INDEX(email), INDEX(original_user_id), INDEX(archived_at)
);
CREATE TABLE IF NOT EXISTS datasets(id INT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(180) NOT NULL,source_type ENUM('UPLOAD','DATABASE') NOT NULL,description TEXT,created_by INT NULL,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS delivery_locations(id INT AUTO_INCREMENT PRIMARY KEY,dataset_id INT NULL,delivery_id VARCHAR(50) NOT NULL,location_name VARCHAR(200) NOT NULL,address TEXT NOT NULL,city VARCHAR(100),state VARCHAR(100),pincode VARCHAR(20),latitude DECIMAL(10,7) NOT NULL,longitude DECIMAL(10,7) NOT NULL,package_weight DECIMAL(10,2) DEFAULT 1,priority VARCHAR(20) DEFAULT 'Normal',status VARCHAR(30) DEFAULT 'Pending',created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE,INDEX(dataset_id));
CREATE TABLE IF NOT EXISTS vehicles(id INT AUTO_INCREMENT PRIMARY KEY,vehicle_code VARCHAR(50) UNIQUE NOT NULL,vehicle_type VARCHAR(80) NOT NULL,fuel_efficiency_km_per_l DECIMAL(10,3) DEFAULT 15,capacity_kg DECIMAL(10,2) DEFAULT 1000,status VARCHAR(30) DEFAULT 'Active');
CREATE TABLE IF NOT EXISTS system_settings(setting_key VARCHAR(100) PRIMARY KEY,setting_value VARCHAR(255) NOT NULL);
CREATE TABLE IF NOT EXISTS route_results(id INT AUTO_INCREMENT PRIMARY KEY,dataset_id INT,depot_delivery_id VARCHAR(50),baseline_distance_km DECIMAL(14,3),optimized_distance_km DECIMAL(14,3),baseline_fuel_l DECIMAL(14,3),optimized_fuel_l DECIMAL(14,3),baseline_co2_kg DECIMAL(14,3),optimized_co2_kg DECIMAL(14,3),baseline_route_json JSON,optimized_route_json JSON,created_by INT NULL,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE SET NULL,FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS activity_logs(id INT AUTO_INCREMENT PRIMARY KEY,user_id INT NULL,action VARCHAR(100) NOT NULL,description TEXT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL);
INSERT INTO system_settings VALUES('default_fuel_efficiency_km_per_l','15') ON DUPLICATE KEY UPDATE setting_value='15';
INSERT INTO system_settings VALUES('co2_kg_per_litre','2.31') ON DUPLICATE KEY UPDATE setting_value='2.31';
INSERT INTO vehicles(vehicle_code,vehicle_type,fuel_efficiency_km_per_l,capacity_kg) VALUES('VH-001','Delivery Van',15,1000) ON DUPLICATE KEY UPDATE vehicle_code=vehicle_code;

-- Access request and administrator in-app notification feature
CREATE TABLE IF NOT EXISTS access_requests(
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL,
    organization VARCHAR(180) NULL,
    reason TEXT NOT NULL,
    status ENUM('PENDING','APPROVED','REJECTED') NOT NULL DEFAULT 'PENDING',
    reviewed_by INT NULL,
    reviewed_at TIMESTAMP NULL DEFAULT NULL,
    decision_note VARCHAR(500) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY(reviewed_by) REFERENCES users(id) ON DELETE SET NULL,
    INDEX(status), INDEX(email), INDEX(created_at)
);
CREATE TABLE IF NOT EXISTS notifications(
    id INT AUTO_INCREMENT PRIMARY KEY,
    recipient_role VARCHAR(30) NOT NULL DEFAULT 'ADMIN',
    title VARCHAR(180) NOT NULL,
    message VARCHAR(500) NOT NULL,
    notification_type VARCHAR(50) NOT NULL DEFAULT 'ACCESS_REQUEST',
    related_request_id INT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(related_request_id) REFERENCES access_requests(id) ON DELETE SET NULL,
    INDEX(recipient_role, is_read), INDEX(created_at)
);
