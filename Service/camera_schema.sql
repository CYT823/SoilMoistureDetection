USE soilmoisture;

CREATE TABLE IF NOT EXISTS camera_images (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  image_data MEDIUMBLOB NOT NULL,
  content_type VARCHAR(64) NOT NULL DEFAULT 'image/jpeg',
  image_size INT UNSIGNED NOT NULL,
  capture_type ENUM('scheduled', 'manual', 'startup', 'test') NOT NULL DEFAULT 'scheduled',
  request_id BIGINT UNSIGNED NULL,
  flash_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  captured_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP() + INTERVAL 8 HOUR),
  PRIMARY KEY (id),
  INDEX idx_camera_images_captured_at (captured_at),
  INDEX idx_camera_images_request_id (request_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS camera_control (
  id TINYINT UNSIGNED NOT NULL,
  capture_requested BOOLEAN NOT NULL DEFAULT FALSE,
  request_id BIGINT UNSIGNED NOT NULL DEFAULT 0,
  capture_interval_seconds INT UNSIGNED NOT NULL DEFAULT 600,
  flash_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  requested_flash_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  last_captured_at DATETIME NULL,
  updated_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP() + INTERVAL 8 HOUR),
  PRIMARY KEY (id),
  CONSTRAINT chk_camera_control_single_row CHECK (id = 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO camera_control (id, capture_interval_seconds)
VALUES (1, 600)
ON DUPLICATE KEY UPDATE id = id;

SET @column_exists = (
  SELECT COUNT(*)
  FROM INFORMATION_SCHEMA.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'camera_images'
    AND COLUMN_NAME = 'flash_enabled'
);
SET @statement = IF(
  @column_exists = 0,
  'ALTER TABLE camera_images ADD COLUMN flash_enabled BOOLEAN NOT NULL DEFAULT FALSE AFTER request_id',
  'SELECT 1'
);
PREPARE stmt FROM @statement;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @column_exists = (
  SELECT COUNT(*)
  FROM INFORMATION_SCHEMA.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'camera_control'
    AND COLUMN_NAME = 'flash_enabled'
);
SET @statement = IF(
  @column_exists = 0,
  'ALTER TABLE camera_control ADD COLUMN flash_enabled BOOLEAN NOT NULL DEFAULT FALSE AFTER capture_interval_seconds',
  'SELECT 1'
);
PREPARE stmt FROM @statement;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @column_exists = (
  SELECT COUNT(*)
  FROM INFORMATION_SCHEMA.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'camera_control'
    AND COLUMN_NAME = 'requested_flash_enabled'
);
SET @statement = IF(
  @column_exists = 0,
  'ALTER TABLE camera_control ADD COLUMN requested_flash_enabled BOOLEAN NOT NULL DEFAULT FALSE AFTER flash_enabled',
  'SELECT 1'
);
PREPARE stmt FROM @statement;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

DROP PROCEDURE IF EXISTS clean_camera_images;
DROP EVENT IF EXISTS clean_camera_images_daily;

DELIMITER //

CREATE PROCEDURE clean_camera_images(IN retention_days INT)
BEGIN
  DELETE FROM camera_images
  WHERE captured_at < (UTC_TIMESTAMP() + INTERVAL 8 HOUR) - INTERVAL retention_days DAY;
END//

CREATE EVENT IF NOT EXISTS clean_camera_images_daily
ON SCHEDULE EVERY 1 DAY
STARTS (UTC_TIMESTAMP() + INTERVAL 8 HOUR) + INTERVAL 1 DAY
DO
BEGIN
  CALL clean_camera_images(7);
END//

DELIMITER ;
