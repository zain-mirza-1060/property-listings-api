-- CuddlyNest LYP Database Initialization Script
-- This script creates the lyp_test_db database and all necessary tables

-- Create the database if it doesn't exist
CREATE DATABASE IF NOT EXISTS lyp_test_db;
USE lyp_test_db;

-- Create the main product table
CREATE TABLE IF NOT EXISTS fc_product (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_name VARCHAR(255),
    product_title VARCHAR(255),
    user_id INT,
    status ENUM('Unfinish', 'InReview', 'Publish', 'Rejected', 'Blocked', 'OnHold', 'UnPublish') DEFAULT 'Unfinish',
    home_type VARCHAR(50),
    accommodates INT,
    bedrooms INT,
    beds INT,
    bathrooms DECIMAL(3,1),
    star_rating INT,
    property_size INT,
    property_size_unit VARCHAR(10),
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status)
);

-- Create property photos table
CREATE TABLE IF NOT EXISTS fc_rental_photos (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    unit_id INT,
    image_url VARCHAR(500),
    caption TEXT,
    image_type VARCHAR(50),
    sort_order INT DEFAULT 0,
    is_primary BOOLEAN DEFAULT FALSE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES fc_product(id) ON DELETE CASCADE,
    INDEX idx_product_id (product_id),
    INDEX idx_unit_id (unit_id)
);

-- Create availability schedule table
CREATE TABLE IF NOT EXISTS fc_schedule_v3 (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    unit_id INT,
    date_start DATE,
    date_end DATE,
    price DECIMAL(10,2),
    status ENUM('available', 'unavailable', 'booked') DEFAULT 'available',
    quantity INT,
    data JSON,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES fc_product(id) ON DELETE CASCADE,
    INDEX idx_product_id (product_id),
    INDEX idx_unit_id (unit_id),
    INDEX idx_dates (date_start, date_end)
);

-- Create units schedule table
CREATE TABLE IF NOT EXISTS fc_units_schedule_v2 (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    unit_id INT,
    date_start DATE,
    date_end DATE,
    price DECIMAL(10,2),
    status ENUM('available', 'unavailable', 'booked') DEFAULT 'available',
    quantity INT,
    data JSON,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES fc_product(id) ON DELETE CASCADE,
    INDEX idx_product_id (product_id),
    INDEX idx_unit_id (unit_id),
    INDEX idx_dates (date_start, date_end)
);

-- Create calendar events table
CREATE TABLE IF NOT EXISTS fc_calendar_events (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    unit_id INT,
    event_date DATE,
    event_type VARCHAR(50),
    event_data JSON,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES fc_product(id) ON DELETE CASCADE,
    INDEX idx_product_id (product_id),
    INDEX idx_unit_id (unit_id),
    INDEX idx_event_date (event_date)
);

-- Create product pricing table
CREATE TABLE IF NOT EXISTS fc_product_pricing (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    unit_id INT,
    base_price DECIMAL(10,2),
    currency VARCHAR(3) DEFAULT 'USD',
    weekly_discount DECIMAL(5,2) DEFAULT 0,
    monthly_discount DECIMAL(5,2) DEFAULT 0,
    cleaning_fee DECIMAL(10,2) DEFAULT 0,
    security_deposit DECIMAL(10,2) DEFAULT 0,
    extra_guest_charges DECIMAL(10,2) DEFAULT 0,
    damage_protection_fee DECIMAL(10,2) DEFAULT 0,
    damage_protection_covers DECIMAL(10,2) DEFAULT 0,
    after_guests INT DEFAULT 0,
    payment_rule VARCHAR(100),
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES fc_product(id) ON DELETE CASCADE,
    INDEX idx_product_id (product_id),
    INDEX idx_unit_id (unit_id)
);

-- Create availability log table
CREATE TABLE IF NOT EXISTS fc_log_ldp_availability (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    unit_id INT,
    log_data JSON,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES fc_product(id) ON DELETE CASCADE,
    INDEX idx_product_id (product_id),
    INDEX idx_unit_id (unit_id),
    INDEX idx_created (created)
);

-- Create property types table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_property_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    main_type_id INT,
    sub_type_id INT,
    child_type_id INT,
    name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create facilities table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_facilities (
    id INT PRIMARY KEY AUTO_INCREMENT,
    facility_id VARCHAR(50),
    name VARCHAR(255),
    group_id INT,
    fee_types JSON,
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_facility_id (facility_id)
);

-- Create amenities table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_amenities (
    id INT PRIMARY KEY AUTO_INCREMENT,
    amenity_id VARCHAR(50),
    name VARCHAR(255),
    group_id INT,
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_amenity_id (amenity_id)
);

-- Create bed types table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_bed_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    bed_type_id VARCHAR(50),
    name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_bed_type_id (bed_type_id)
);

-- Create fee types table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_fee_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    fee_type_id VARCHAR(50),
    name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_fee_type_id (fee_type_id)
);

-- Create currency table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_currency (
    id INT PRIMARY KEY AUTO_INCREMENT,
    country_name VARCHAR(255),
    seourl VARCHAR(255),
    currency_symbols JSON,
    network VARCHAR(255),
    currency_rate DECIMAL(10,4),
    currency_type VARCHAR(50),
    currency_name VARCHAR(255),
    meta_title TEXT,
    meta_keyword TEXT,
    meta_description TEXT,
    status ENUM('Active', 'Inactive') DEFAULT 'Active',
    is_displayable BOOLEAN DEFAULT TRUE,
    featured_currency BOOLEAN DEFAULT FALSE,
    crypto_currency BOOLEAN DEFAULT FALSE,
    icon VARCHAR(255),
    dateAdded TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    default_currency ENUM('Yes', 'No') DEFAULT 'No',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Create house rules table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_house_rules (
    id INT PRIMARY KEY AUTO_INCREMENT,
    rules VARCHAR(255),
    rules_en VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create languages table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_languages (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    lang_code VARCHAR(10),
    status ENUM('Active', 'Inactive') DEFAULT 'Active',
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create country table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_country (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    country_code VARCHAR(10),
    currency_type VARCHAR(10),
    status ENUM('Active', 'Inactive') DEFAULT 'Active',
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create sub property types table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_sub_property_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    main_property_type_id INT,
    status ENUM('Active', 'Inactive') DEFAULT 'Active',
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create list values table for bootstrap data
CREATE TABLE IF NOT EXISTS fc_list_values (
    id INT PRIMARY KEY AUTO_INCREMENT,
    list_name VARCHAR(255),
    list_value VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create bootstrap cache table
CREATE TABLE IF NOT EXISTS lnp_bootstrap_cache (
    id INT PRIMARY KEY AUTO_INCREMENT,
    cache_key VARCHAR(255) UNIQUE,
    cache_data JSON,
    version INT DEFAULT 1,
    refreshed_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_cache_key (cache_key)
);

-- Insert sample bootstrap data
INSERT IGNORE INTO fc_property_types (main_type_id, sub_type_id, child_type_id, name) VALUES
(1, 13, 7, 'Vacation Rental - Apartment'),
(2, 1, NULL, 'Hotel - Standard'),
(2, 2, NULL, 'Hotel - Luxury');

INSERT IGNORE INTO fc_facilities (facility_id, name, group_id, fee_types) VALUES
('86', 'WiFi', 1, '["1", "2"]'),
('421', 'Pool', 2, '["1"]'),
('225', 'Gym', 3, '["1", "2"]'),
('521', 'Parking', 4, '["1"]'),
('230', 'Spa', 5, '["1", "2"]'),
('125', 'Restaurant', 6, '["1"]'),
('126', 'Bar', 6, '["1", "2"]'),
('451', 'Concierge', 7, '["1"]'),
('108', 'Room Service', 8, '["1", "2"]'),
('526', 'Laundry', 9, '["1"]'),
('103', 'Business Center', 10, '["1"]'),
('118', 'Meeting Rooms', 10, '["1", "2"]'),
('102', 'Airport Shuttle', 11, '["1"]'),
('413', 'Pet Friendly', 12, '["1"]'),
('253', 'Beach Access', 13, '["1"]'),
('247', 'Mountain View', 14, '["1"]'),
('250', 'City View', 14, '["1"]'),
('418', 'Garden', 15, '["1"]'),
('222', 'Terrace', 16, '["1", "2"]'),
('241', 'Balcony', 16, '["1"]');

INSERT IGNORE INTO fc_amenities (amenity_id, name, group_id) VALUES
('43', 'Air Conditioning', 1),
('383', 'TV', 2),
('173', 'Minibar', 3),
('79', 'Safe', 4),
('101', 'Desk', 5),
('200', 'Wardrobe', 6),
('196', 'Sofa', 7),
('297', 'Coffee Machine', 8),
('201', 'Refrigerator', 9),
('179', 'Microwave', 10);

INSERT IGNORE INTO fc_bed_types (bed_type_id, name) VALUES
('32', 'Single Bed'),
('35', 'Double Bed'),
('36', 'Queen Bed'),
('37', 'King Bed'),
('38', 'Sofa Bed'),
('39', 'Bunk Bed'),
('40', 'Futon');

INSERT IGNORE INTO fc_fee_types (fee_type_id, name) VALUES
('1', 'Per Night'),
('2', 'One Time'),
('3', 'Per Person'),
('4', 'Per Stay');

INSERT IGNORE INTO fc_currency (country_name, seourl, currency_symbols, currency_rate, currency_type, currency_name, status, is_displayable, featured_currency, default_currency) VALUES
('United States', 'us-dollar', '["USD", "$"]', 1.0000, 'fiat', 'US Dollar', 'Active', TRUE, TRUE, 'Yes'),
('European Union', 'euro', '["EUR", "€"]', 0.8500, 'fiat', 'Euro', 'Active', TRUE, TRUE, 'No'),
('United Kingdom', 'british-pound', '["GBP", "£"]', 0.7300, 'fiat', 'British Pound', 'Active', TRUE, TRUE, 'No');

INSERT IGNORE INTO fc_house_rules (rules, rules_en) VALUES
('No Smoking', 'No Smoking'),
('No Pets', 'No Pets'),
('No Parties', 'No Parties'),
('Check-in Time', 'Check-in Time'),
('Check-out Time', 'Check-out Time');

INSERT IGNORE INTO fc_languages (name, lang_code, status) VALUES
('English', 'en', 'Active'),
('Spanish', 'es', 'Active'),
('French', 'fr', 'Active'),
('German', 'de', 'Active'),
('Italian', 'it', 'Active');

INSERT IGNORE INTO fc_country (name, country_code, currency_type, status) VALUES
('United States', 'US', 'USD', 'Active'),
('United Kingdom', 'GB', 'GBP', 'Active'),
('Germany', 'DE', 'EUR', 'Active');

INSERT IGNORE INTO fc_sub_property_types (name, main_property_type_id, status) VALUES
('Hotel', 2, 'Active'),
('Botel', 2, 'Active'),
('Boutique Hotel', 2, 'Active'),
('Capsule Hotel', 2, 'Active'),
('Condo Hotel', 2, 'Active');

-- Create indexes for better performance
CREATE INDEX idx_fc_product_status_created ON fc_product(status, created);
CREATE INDEX idx_fc_rental_photos_product_sort ON fc_rental_photos(product_id, sort_order);
CREATE INDEX idx_fc_schedule_v3_product_dates ON fc_schedule_v3(product_id, date_start, date_end);
CREATE INDEX idx_fc_units_schedule_v2_product_dates ON fc_units_schedule_v2(product_id, date_start, date_end);
