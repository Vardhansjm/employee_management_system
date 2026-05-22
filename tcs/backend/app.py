from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
import json
import mimetypes
import os
import re
import sqlite3


ROOT_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT_DIR / "frontend"
DATABASE_DIR = ROOT_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "employee_management.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"

EMPLOYEE_FIELDS = (
    "first_name",
    "last_name",
    "department",
    "salary",
    "email",
    "phone_number",
)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^[0-9+\-()\s.]{7,20}$")


def initialize_database():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.commit()


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def employee_to_dict(row):
    return {
        "employee_id": row["employee_id"],
        "first_name": row["first_name"],
        "last_name": row["last_name"],
        "department": row["department"],
        "salary": row["salary"],
        "email": row["email"],
        "phone_number": row["phone_number"],
    }


def validate_employee(payload):
    errors = {}
    cleaned = {}

    for field in EMPLOYEE_FIELDS:
        value = payload.get(field)
        if value is None or str(value).strip() == "":
            errors[field] = "This field is required."
            continue
        cleaned[field] = str(value).strip()

    if "salary" in cleaned:
        try:
            salary = float(cleaned["salary"])
            if salary < 0:
                errors["salary"] = "Salary cannot be negative."
            cleaned["salary"] = salary
        except ValueError:
            errors["salary"] = "Salary must be a valid number."

    if "email" in cleaned and not EMAIL_PATTERN.match(cleaned["email"]):
        errors["email"] = "Enter a valid email address."

    if "phone_number" in cleaned and not PHONE_PATTERN.match(cleaned["phone_number"]):
        errors["phone_number"] = "Enter a valid phone number."

    return cleaned, errors


class EmployeeManagementHandler(BaseHTTPRequestHandler):
    server_version = "EmployeeManagementHTTP/1.0"

    def do_GET(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path == "/api/employees":
            self.list_employees(parsed_url)
            return

        employee_id = self.extract_employee_id(parsed_url.path)
        if employee_id is not None:
            self.get_employee(employee_id)
            return

        self.serve_frontend_file(parsed_url.path)

    def do_POST(self):
        parsed_url = urlparse(self.path)
        if parsed_url.path != "/api/employees":
            self.send_json({"error": "Endpoint not found."}, status=404)
            return

        payload = self.read_json_body()
        if payload is None:
            return

        cleaned, errors = validate_employee(payload)
        if errors:
            self.send_json({"errors": errors}, status=400)
            return

        try:
            with get_connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO employees
                        (first_name, last_name, department, salary, email, phone_number)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cleaned["first_name"],
                        cleaned["last_name"],
                        cleaned["department"],
                        cleaned["salary"],
                        cleaned["email"],
                        cleaned["phone_number"],
                    ),
                )
                connection.commit()
                created = self.fetch_employee(cursor.lastrowid)
        except sqlite3.IntegrityError:
            self.send_json({"errors": {"email": "Email address already exists."}}, status=409)
            return

        self.send_json({"employee": created}, status=201)

    def do_PUT(self):
        parsed_url = urlparse(self.path)
        employee_id = self.extract_employee_id(parsed_url.path)
        if employee_id is None:
            self.send_json({"error": "Endpoint not found."}, status=404)
            return

        payload = self.read_json_body()
        if payload is None:
            return

        cleaned, errors = validate_employee(payload)
        if errors:
            self.send_json({"errors": errors}, status=400)
            return

        if self.fetch_employee(employee_id) is None:
            self.send_json({"error": "Employee not found."}, status=404)
            return

        try:
            with get_connection() as connection:
                connection.execute(
                    """
                    UPDATE employees
                    SET first_name = ?,
                        last_name = ?,
                        department = ?,
                        salary = ?,
                        email = ?,
                        phone_number = ?
                    WHERE employee_id = ?
                    """,
                    (
                        cleaned["first_name"],
                        cleaned["last_name"],
                        cleaned["department"],
                        cleaned["salary"],
                        cleaned["email"],
                        cleaned["phone_number"],
                        employee_id,
                    ),
                )
                connection.commit()
        except sqlite3.IntegrityError:
            self.send_json({"errors": {"email": "Email address already exists."}}, status=409)
            return

        self.send_json({"employee": self.fetch_employee(employee_id)})

    def do_DELETE(self):
        parsed_url = urlparse(self.path)
        employee_id = self.extract_employee_id(parsed_url.path)
        if employee_id is None:
            self.send_json({"error": "Endpoint not found."}, status=404)
            return

        with get_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM employees WHERE employee_id = ?",
                (employee_id,),
            )
            connection.commit()

        if cursor.rowcount == 0:
            self.send_json({"error": "Employee not found."}, status=404)
            return

        self.send_json({"message": "Employee deleted successfully."})

    def list_employees(self, parsed_url):
        query = parse_qs(parsed_url.query).get("search", [""])[0].strip()
        parameters = []
        sql = """
            SELECT employee_id, first_name, last_name, department, salary, email, phone_number
            FROM employees
        """

        if query:
            search_term = f"%{query}%"
            sql += """
                WHERE CAST(employee_id AS TEXT) LIKE ?
                   OR first_name LIKE ?
                   OR last_name LIKE ?
                   OR (first_name || ' ' || last_name) LIKE ?
                   OR department LIKE ?
                   OR email LIKE ?
                   OR phone_number LIKE ?
            """
            parameters = [search_term] * 7

        sql += " ORDER BY employee_id ASC"

        with get_connection() as connection:
            rows = connection.execute(sql, parameters).fetchall()

        employees = [employee_to_dict(row) for row in rows]
        self.send_json({"employees": employees, "count": len(employees)})

    def get_employee(self, employee_id):
        employee = self.fetch_employee(employee_id)
        if employee is None:
            self.send_json({"error": "Employee not found."}, status=404)
            return

        self.send_json({"employee": employee})

    def fetch_employee(self, employee_id):
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT employee_id, first_name, last_name, department, salary, email, phone_number
                FROM employees
                WHERE employee_id = ?
                """,
                (employee_id,),
            ).fetchone()

        return employee_to_dict(row) if row else None

    def read_json_body(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length) if content_length else b"{}"

        try:
            return json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_json({"error": "Request body must be valid JSON."}, status=400)
            return None

    def serve_frontend_file(self, request_path):
        safe_path = unquote(request_path).lstrip("/")
        target = FRONTEND_DIR / ("index.html" if safe_path == "" else safe_path)

        try:
            target = target.resolve()
            target.relative_to(FRONTEND_DIR.resolve())
        except ValueError:
            self.send_json({"error": "Endpoint not found."}, status=404)
            return

        if target.is_dir():
            target = target / "index.html"

        if not target.exists() or not target.is_file():
            self.send_json({"error": "File not found."}, status=404)
            return

        mime_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload, status=200):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def extract_employee_id(self, path):
        match = re.fullmatch(r"/api/employees/(\d+)", path)
        return int(match.group(1)) if match else None


def main():
    initialize_database()
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))

    server = ThreadingHTTPServer((host, port), EmployeeManagementHandler)
    display_host = "127.0.0.1" if host == "0.0.0.0" else host
    print(f"Employee Management System running at http://{display_host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
