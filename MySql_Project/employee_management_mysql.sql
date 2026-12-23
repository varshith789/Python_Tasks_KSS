-- =====================================================================
-- EMPLOYEE MANAGEMENT SYSTEM - MySQL 8.0+ Schema
-- 8 tables: departments, designations, employees, attendance,
--           leave_types, leave_requests, payroll, performance_reviews
-- (CHECK constraints are enforced from MySQL 8.0.16 onwards)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS employee_management
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE employee_management;

-- Drop in reverse dependency order so the script can be re-run safely.
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS performance_reviews;
DROP TABLE IF EXISTS payroll;
DROP TABLE IF EXISTS leave_requests;
DROP TABLE IF EXISTS leave_types;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS designations;
DROP TABLE IF EXISTS departments;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 1. Departments
--    head_employee_id is added later with ALTER TABLE, because
--    departments and employees reference each other (circular link).
-- ---------------------------------------------------------------------
CREATE TABLE departments (
    department_id    INT UNSIGNED NOT NULL AUTO_INCREMENT,
    department_name  VARCHAR(100) NOT NULL,
    location         VARCHAR(100),
    head_employee_id INT UNSIGNED NULL,
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (department_id),
    UNIQUE KEY uq_department_name (department_name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. Designations (job titles)
-- ---------------------------------------------------------------------
CREATE TABLE designations (
    designation_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    title          VARCHAR(100) NOT NULL,
    min_salary     DECIMAL(10,2) NOT NULL DEFAULT 0,
    max_salary     DECIMAL(10,2) NOT NULL DEFAULT 0,
    PRIMARY KEY (designation_id),
    UNIQUE KEY uq_designation_title (title),
    CONSTRAINT chk_salary_range CHECK (max_salary >= min_salary)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. Employees
--    manager_id is a self-reference (an employee's reporting manager).
-- ---------------------------------------------------------------------
CREATE TABLE employees (
    employee_id    INT UNSIGNED NOT NULL AUTO_INCREMENT,
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    email          VARCHAR(100) NOT NULL,
    phone          VARCHAR(20),
    hire_date      DATE NOT NULL,
    department_id  INT UNSIGNED NOT NULL,
    designation_id INT UNSIGNED NOT NULL,
    manager_id     INT UNSIGNED NULL,
    salary         DECIMAL(10,2) NOT NULL,
    status         ENUM('Active','On Leave','Resigned','Terminated')
                   NOT NULL DEFAULT 'Active',
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP NULL DEFAULT NULL
                   ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (employee_id),
    UNIQUE KEY uq_employee_email (email),
    CONSTRAINT chk_employee_salary CHECK (salary >= 0),
    CONSTRAINT fk_emp_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_emp_designation
        FOREIGN KEY (designation_id) REFERENCES designations(designation_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_emp_manager
        FOREIGN KEY (manager_id) REFERENCES employees(employee_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

-- Now that employees exists, link the department head.
ALTER TABLE departments
    ADD CONSTRAINT fk_dept_head
        FOREIGN KEY (head_employee_id) REFERENCES employees(employee_id)
        ON UPDATE CASCADE ON DELETE SET NULL;

-- ---------------------------------------------------------------------
-- 4. Attendance
--    One record per employee per day.
-- ---------------------------------------------------------------------
CREATE TABLE attendance (
    attendance_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
    employee_id     INT UNSIGNED NOT NULL,
    attendance_date DATE NOT NULL,
    check_in        TIME,
    check_out       TIME,
    status          ENUM('Present','Absent','Half Day','On Leave','Holiday')
                    NOT NULL DEFAULT 'Present',
    remarks         VARCHAR(255),
    PRIMARY KEY (attendance_id),
    UNIQUE KEY uq_attendance_emp_date (employee_id, attendance_date),
    CONSTRAINT fk_att_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. Leave types
-- ---------------------------------------------------------------------
CREATE TABLE leave_types (
    leave_type_id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
    type_name         VARCHAR(50) NOT NULL,
    max_days_per_year TINYINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (leave_type_id),
    UNIQUE KEY uq_leave_type_name (type_name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. Leave requests
--    approved_by is optional (NULL until someone approves/rejects).
-- ---------------------------------------------------------------------
CREATE TABLE leave_requests (
    leave_id      INT UNSIGNED NOT NULL AUTO_INCREMENT,
    employee_id   INT UNSIGNED NOT NULL,
    leave_type_id INT UNSIGNED NOT NULL,
    start_date    DATE NOT NULL,
    end_date      DATE NOT NULL,
    total_days    DECIMAL(4,1) NOT NULL,
    reason        VARCHAR(255),
    status        ENUM('Pending','Approved','Rejected','Cancelled')
                  NOT NULL DEFAULT 'Pending',
    approved_by   INT UNSIGNED NULL,
    applied_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (leave_id),
    CONSTRAINT chk_leave_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_leave_days  CHECK (total_days > 0),
    CONSTRAINT fk_leave_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_leave_type
        FOREIGN KEY (leave_type_id) REFERENCES leave_types(leave_type_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_leave_approver
        FOREIGN KEY (approved_by) REFERENCES employees(employee_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. Payroll
--    One payslip per employee per month; net_salary is calculated by MySQL.
-- ---------------------------------------------------------------------
CREATE TABLE payroll (
    payroll_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
    employee_id  INT UNSIGNED NOT NULL,
    pay_month    TINYINT UNSIGNED NOT NULL,
    pay_year     SMALLINT UNSIGNED NOT NULL,
    basic_salary DECIMAL(10,2) NOT NULL,
    allowances   DECIMAL(10,2) NOT NULL DEFAULT 0,
    deductions   DECIMAL(10,2) NOT NULL DEFAULT 0,
    net_salary   DECIMAL(10,2)
                 GENERATED ALWAYS AS (basic_salary + allowances - deductions) STORED,
    paid_on      DATE NULL,
    status       ENUM('Pending','Paid') NOT NULL DEFAULT 'Pending',
    PRIMARY KEY (payroll_id),
    UNIQUE KEY uq_payroll_emp_period (employee_id, pay_month, pay_year),
    CONSTRAINT chk_pay_month CHECK (pay_month BETWEEN 1 AND 12),
    CONSTRAINT fk_payroll_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. Performance reviews
--    employee_id = person reviewed, reviewer_id = person reviewing.
-- ---------------------------------------------------------------------
CREATE TABLE performance_reviews (
    review_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
    employee_id INT UNSIGNED NOT NULL,
    reviewer_id INT UNSIGNED NOT NULL,
    review_date DATE NOT NULL,
    rating      TINYINT UNSIGNED NOT NULL,
    comments    TEXT,
    PRIMARY KEY (review_id),
    CONSTRAINT chk_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT chk_not_self_review CHECK (employee_id <> reviewer_id),
    -- No ON UPDATE CASCADE here: MySQL forbids referential actions on
    -- columns that are used inside a CHECK constraint (chk_not_self_review).
    CONSTRAINT fk_review_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_review_reviewer
        FOREIGN KEY (reviewer_id) REFERENCES employees(employee_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- =====================================================================
-- SAMPLE DATA (optional)
-- =====================================================================
INSERT INTO departments (department_name, location) VALUES
    ('Human Resources', 'Floor 1'),
    ('Engineering',     'Floor 2'),
    ('Finance',         'Floor 3');

INSERT INTO designations (title, min_salary, max_salary) VALUES
    ('HR Manager',          50000,  120000),
    ('Software Engineer',   40000,  150000),
    ('Engineering Manager', 90000,  200000),
    ('Accountant',          30000,   90000);

INSERT INTO employees
    (first_name, last_name, email, phone, hire_date,
     department_id, designation_id, manager_id, salary) VALUES
    ('Anita', 'Rao',   'anita.rao@example.com',   '9000000001', '2020-01-15', 1, 1, NULL, 80000),
    ('Ravi',  'Kumar', 'ravi.kumar@example.com',  '9000000002', '2019-06-01', 2, 3, NULL, 150000),
    ('Sneha', 'Reddy', 'sneha.reddy@example.com', '9000000003', '2021-03-10', 2, 2, 2,    95000),
    ('Arjun', 'Mehta', 'arjun.mehta@example.com', '9000000004', '2022-08-22', 2, 2, 2,    90000),
    ('Priya', 'Nair',  'priya.nair@example.com',  '9000000005', '2021-11-05', 3, 4, NULL, 60000);

UPDATE departments SET head_employee_id = 1 WHERE department_id = 1;
UPDATE departments SET head_employee_id = 2 WHERE department_id = 2;

INSERT INTO leave_types (type_name, max_days_per_year) VALUES
    ('Casual Leave', 12),
    ('Sick Leave',   10),
    ('Earned Leave', 15);

INSERT INTO attendance (employee_id, attendance_date, check_in, check_out, status) VALUES
    (3, '2026-12-14', '09:02:00', '18:05:00', 'Present'),
    (3, '2026-12-15', '09:10:00', '18:00:00', 'Present'),
    (4, '2026-12-14', '09:30:00', '18:10:00', 'Present'),
    (4, '2026-12-15', NULL,       NULL,       'On Leave');

INSERT INTO leave_requests
    (employee_id, leave_type_id, start_date, end_date, total_days, reason, status, approved_by) VALUES
    (4, 2, '2026-12-15', '2026-12-15', 1, 'Fever', 'Approved', 2);

INSERT INTO payroll
    (employee_id, pay_month, pay_year, basic_salary, allowances, deductions, paid_on, status) VALUES
    (3, 11, 2026, 95000, 5000, 8000, '2026-11-30', 'Paid'),
    (4, 11, 2026, 90000, 4000, 7500, '2026-11-30', 'Paid');

INSERT INTO performance_reviews (employee_id, reviewer_id, review_date, rating, comments) VALUES
    (3, 2, '2026-06-30', 5, 'Excellent delivery and ownership.'),
    (4, 2, '2026-06-30', 4, 'Good progress; improve documentation.');

-- =====================================================================
-- USEFUL QUERIES
-- =====================================================================

-- Employee directory with department, designation and manager
SELECT e.employee_id,
       CONCAT(e.first_name, ' ', e.last_name) AS employee,
       d.department_name,
       g.title AS designation,
       CONCAT(m.first_name, ' ', m.last_name) AS manager
FROM employees e
JOIN departments  d ON d.department_id  = e.department_id
JOIN designations g ON g.designation_id = e.designation_id
LEFT JOIN employees m ON m.employee_id  = e.manager_id;

-- Headcount and average salary per department
SELECT d.department_name, COUNT(e.employee_id) AS headcount, AVG(e.salary) AS avg_salary
FROM departments d
LEFT JOIN employees e ON e.department_id = d.department_id
GROUP BY d.department_id, d.department_name;

-- Approved leave days taken per employee in a year
SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS employee,
       lt.type_name, SUM(lr.total_days) AS days_taken
FROM leave_requests lr
JOIN employees   e  ON e.employee_id   = lr.employee_id
JOIN leave_types lt ON lt.leave_type_id = lr.leave_type_id
WHERE lr.status = 'Approved' AND YEAR(lr.start_date) = 2026
GROUP BY e.employee_id, lt.type_name;
