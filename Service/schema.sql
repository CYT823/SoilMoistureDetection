CREATE DATABASE IF NOT EXISTS soilmoisture
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'soil_user'@'localhost' IDENTIFIED BY 'change-this-password';
GRANT ALL PRIVILEGES ON soilmoisture.* TO 'soil_user'@'localhost';
FLUSH PRIVILEGES;

-- Create tables for moisture data and watering events
USE soilmoisture;

CREATE TABLE IF NOT EXISTS moisture_data (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  moisture INT NOT NULL,
  is_watering BOOLEAN NULL,
  is_fan_on BOOLEAN NULL,
  created_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP() + INTERVAL 8 HOUR),
  PRIMARY KEY (id),
  INDEX idx_moisture_data_created_at (created_at),
  INDEX idx_moisture_data_chart (created_at, moisture, is_watering, is_fan_on)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS watering_events (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  started_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP() + INTERVAL 8 HOUR),
  ended_at DATETIME NULL,
  duration_seconds INT UNSIGNED NULL,
  PRIMARY KEY (id),
  INDEX idx_watering_events_started_at (started_at),
  INDEX idx_watering_events_ended_at (ended_at),
  INDEX idx_watering_events_summary (started_at, duration_seconds)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS device_control (
  id TINYINT UNSIGNED NOT NULL,
  pump_mode ENUM('auto', 'on', 'off') NOT NULL DEFAULT 'auto',
  fan_mode ENUM('auto', 'on', 'off') NOT NULL DEFAULT 'auto',
  updated_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP() + INTERVAL 8 HOUR),
  PRIMARY KEY (id),
  CONSTRAINT chk_device_control_single_row CHECK (id = 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Create procedure and event to clean up old moisture data
DROP PROCEDURE IF EXISTS clean_moisture_data;
DROP EVENT IF EXISTS clean_moisture_data_daily;

DELIMITER //

CREATE PROCEDURE clean_moisture_data(IN retention_days INT)
BEGIN
  DELETE FROM moisture_data
  WHERE created_at < (UTC_TIMESTAMP() + INTERVAL 8 HOUR) - INTERVAL retention_days DAY;
END//

CREATE EVENT IF NOT EXISTS clean_moisture_data_daily
ON SCHEDULE EVERY 1 DAY
STARTS (UTC_TIMESTAMP() + INTERVAL 8 HOUR) + INTERVAL 1 DAY
DO
BEGIN
  CALL clean_moisture_data(7);
END//

DELIMITER ;
