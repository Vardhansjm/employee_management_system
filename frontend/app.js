const API_URL = "/api/employees";

const form = document.querySelector("#employeeForm");
const formTitle = document.querySelector("#formTitle");
const submitButton = document.querySelector("#submitButton");
const clearButton = document.querySelector("#clearButton");
const formMessage = document.querySelector("#formMessage");
const employeeCount = document.querySelector("#employeeCount");
const searchInput = document.querySelector("#searchInput");
const tableBody = document.querySelector("#employeeTableBody");
const emptyState = document.querySelector("#emptyState");

const fields = {
    employee_id: document.querySelector("#employeeId"),
    first_name: document.querySelector("#firstName"),
    last_name: document.querySelector("#lastName"),
    department: document.querySelector("#department"),
    salary: document.querySelector("#salary"),
    email: document.querySelector("#email"),
    phone_number: document.querySelector("#phoneNumber"),
};

let employees = [];
let editingId = null;
let searchTimer = null;

async function requestJson(url, options = {}) {
    const response = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    const data = await response.json();

    if (!response.ok) {
        const message = data.error || flattenErrors(data.errors) || "Request failed.";
        throw new Error(message);
    }

    return data;
}

function flattenErrors(errors) {
    if (!errors) {
        return "";
    }
    return Object.values(errors).join(" ");
}

async function loadEmployees() {
    const query = searchInput.value.trim();
    const url = query ? `${API_URL}?search=${encodeURIComponent(query)}` : API_URL;
    const data = await requestJson(url);
    employees = data.employees;
    renderEmployees();
}

function renderEmployees() {
    tableBody.innerHTML = "";
    employeeCount.textContent = employees.length;
    emptyState.classList.toggle("visible", employees.length === 0);

    for (const employee of employees) {
        const row = document.createElement("tr");
        row.innerHTML = `
            <td>${employee.employee_id}</td>
            <td class="employee-name">${escapeHtml(employee.first_name)} ${escapeHtml(employee.last_name)}</td>
            <td>${escapeHtml(employee.department)}</td>
            <td>${formatSalary(employee.salary)}</td>
            <td>${escapeHtml(employee.email)}</td>
            <td>${escapeHtml(employee.phone_number)}</td>
            <td>
                <div class="actions">
                    <button class="table-button" data-action="edit" data-id="${employee.employee_id}">Edit</button>
                    <button class="table-button danger-button" data-action="delete" data-id="${employee.employee_id}">Delete</button>
                </div>
            </td>
        `;
        tableBody.appendChild(row);
    }
}

function formatSalary(value) {
    return Number(value).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    });
}

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function getFormPayload() {
    return {
        first_name: fields.first_name.value.trim(),
        last_name: fields.last_name.value.trim(),
        department: fields.department.value.trim(),
        salary: fields.salary.value.trim(),
        email: fields.email.value.trim(),
        phone_number: fields.phone_number.value.trim(),
    };
}

function setFormMode(employee = null) {
    editingId = employee ? employee.employee_id : null;
    formTitle.textContent = employee ? "Edit Employee" : "Add Employee";
    submitButton.textContent = employee ? "Save Changes" : "Add Employee";

    fields.employee_id.value = employee?.employee_id || "";
    fields.first_name.value = employee?.first_name || "";
    fields.last_name.value = employee?.last_name || "";
    fields.department.value = employee?.department || "";
    fields.salary.value = employee?.salary || "";
    fields.email.value = employee?.email || "";
    fields.phone_number.value = employee?.phone_number || "";

    setMessage("");
}

function setMessage(message, isError = false) {
    formMessage.textContent = message;
    formMessage.classList.toggle("error", isError);
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (!form.checkValidity()) {
        form.reportValidity();
        return;
    }

    const payload = getFormPayload();
    const options = {
        method: editingId ? "PUT" : "POST",
        body: JSON.stringify(payload),
    };
    const url = editingId ? `${API_URL}/${editingId}` : API_URL;

    try {
        await requestJson(url, options);
        setMessage(editingId ? "Employee updated." : "Employee added.");
        setFormMode();
        await loadEmployees();
    } catch (error) {
        setMessage(error.message, true);
    }
});

clearButton.addEventListener("click", () => {
    form.reset();
    setFormMode();
});

searchInput.addEventListener("input", () => {
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(() => {
        loadEmployees().catch((error) => setMessage(error.message, true));
    }, 250);
});

tableBody.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) {
        return;
    }

    const id = Number(button.dataset.id);
    const employee = employees.find((item) => item.employee_id === id);

    if (button.dataset.action === "edit" && employee) {
        setFormMode(employee);
        fields.first_name.focus();
        return;
    }

    if (button.dataset.action === "delete") {
        const confirmed = window.confirm("Delete this employee record?");
        if (!confirmed) {
            return;
        }

        try {
            await requestJson(`${API_URL}/${id}`, { method: "DELETE" });
            setMessage("Employee deleted.");
            if (editingId === id) {
                setFormMode();
            }
            await loadEmployees();
        } catch (error) {
            setMessage(error.message, true);
        }
    }
});

loadEmployees().catch((error) => setMessage(error.message, true));
