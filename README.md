# Employee Management System

A basic web-based Employee Management System for a single administrator. It stores employee records in SQLite and provides REST API endpoints plus a simple HTML, CSS, and JavaScript interface for CRUD operations and search.

## Technology Stack

- DBMS: SQLite
- Backend: Python HTTP server with SQLite integration
- Frontend: HTML, CSS, JavaScript

## Project Structure

- `backend/app.py` - REST API and static frontend server
- `database/schema.sql` - employee table schema and sample records
- `frontend/index.html` - administrator interface
- `frontend/styles.css` - interface styling
- `frontend/app.js` - API calls, CRUD interactions, search, and validation
- `docs/Project_Report.docx` - brief project report

## Setup and Run

1. Open a terminal in the project folder.
2. Run the application:

```bash
python backend/app.py
```

3. Open the app in a browser:

```text
http://127.0.0.1:8000
```

The SQLite database is created automatically at `database/employee_management.db` from `database/schema.sql` when the server starts.

## Deployment

For local deployment, run:

```powershell
$env:HOST="0.0.0.0"
$env:PORT="8000"
python backend/app.py
```

For platform deployment, use:

- Start command: `python backend/app.py`
- Port: read from the `PORT` environment variable
- Host: `0.0.0.0`

## API Endpoints

- `GET /api/employees` - list all employees
- `GET /api/employees?search=value` - search employees by ID, name, department, email, or phone
- `GET /api/employees/<id>` - view one employee
- `POST /api/employees` - add an employee
- `PUT /api/employees/<id>` - update an employee
- `DELETE /api/employees/<id>` - delete an employee

## Employee Fields

- `employee_id` - primary key
- `first_name` - required
- `last_name` - required
- `department` - required
- `salary` - required, non-negative number
- `email` - required, unique email address
- `phone_number` - required phone number

## Final Testing Checklist

- Add a new employee from the form.
- View the employee in the table.
- Search by name, department, email, or phone number.
- Edit an existing employee.
- Delete an employee.
- Confirm required field and email validation.
