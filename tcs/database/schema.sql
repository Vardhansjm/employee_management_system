CREATE TABLE IF NOT EXISTS employees (
    employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    department TEXT NOT NULL,
    salary REAL NOT NULL CHECK (salary >= 0),
    email TEXT NOT NULL UNIQUE,
    phone_number TEXT NOT NULL
);

INSERT OR IGNORE INTO employees
    (employee_id, first_name, last_name, department, salary, email, phone_number)
VALUES
    (1, 'Aarav', 'Sharma', 'Engineering', 720000, 'aarav.sharma@example.com', '+91 98765 43210'),
    (2, 'Meera', 'Iyer', 'Human Resources', 540000, 'meera.iyer@example.com', '+91 98765 43211'),
    (3, 'Rohan', 'Verma', 'Finance', 630000, 'rohan.verma@example.com', '+91 98765 43212'),
    (4, 'Nisha', 'Patel', 'Sales', 580000, 'nisha.patel@example.com', '+91 98765 43213'),
    (5, 'Kabir', 'Singh', 'Operations', 610000, 'kabir.singh@example.com', '+91 98765 43214');
