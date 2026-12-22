-- Run in MySQL Workbench as an administrator.
CREATE DATABASE IF NOT EXISTS customer_management CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'cm_app'@'localhost' IDENTIFIED BY 'cm_app_123';
GRANT SELECT, INSERT, UPDATE, DELETE ON customer_management.* TO 'cm_app'@'localhost';
FLUSH PRIVILEGES;
USE customer_management;

CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY,
 username VARCHAR(50) NOT NULL UNIQUE,
 password_hash CHAR(64) NOT NULL,
 full_name VARCHAR(100) NOT NULL,
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS customers (
 id INT AUTO_INCREMENT PRIMARY KEY,
 full_name VARCHAR(150) NOT NULL,
 email VARCHAR(150),
 phone VARCHAR(30),
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS transactions (
 id INT AUTO_INCREMENT PRIMARY KEY,
 customer_id INT NOT NULL,
 transaction_type ENUM('Payment','Refund','Purchase') NOT NULL,
 amount DECIMAL(12,2) NOT NULL,
 notes VARCHAR(500),
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_transactions_customer FOREIGN KEY(customer_id) REFERENCES customers(id)
);

-- Demo login: admin / Admin@123. SHA-256 is used for this isolated POC only.
INSERT INTO users(username,password_hash,full_name)
VALUES('admin','e86f78a8a3caf0b60d8e74e5942aa6d86dc150cd3c03338aef25b7d2d7e3acc7','Demo Administrator')
ON DUPLICATE KEY UPDATE username=username;

INSERT INTO customers(full_name,email,phone)
SELECT 'Aarav Mehta','aarav@example.com','9876543210'
WHERE NOT EXISTS(SELECT 1 FROM customers WHERE email='aarav@example.com');
INSERT INTO customers(full_name,email,phone)
SELECT 'Priya Nair','priya@example.com','9876501234'
WHERE NOT EXISTS(SELECT 1 FROM customers WHERE email='priya@example.com');
