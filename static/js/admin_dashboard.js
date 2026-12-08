const navigation = document.getElementById("admin-navigation");
const menuToggle = document.querySelector(".menu-toggle");
const navLinks = [...navigation.querySelectorAll(".nav-link")];
const sections = [...document.querySelectorAll(".admin-section")];

function setMenuOpen(isOpen) {
    navigation.classList.toggle("is-open", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
}

function showSection(hash, moveFocus = false) {
    const selected = sections.find(section => "#" + section.id === hash) || sections[0];

    sections.forEach(section => {
        section.hidden = section !== selected;
    });

    navLinks.forEach(link => {
        const current = link.hash === "#" + selected.id;
        link.classList.toggle("active", current);
        if (current) {
            link.setAttribute("aria-current", "location");
        } else {
            link.removeAttribute("aria-current");
        }
    });

    setMenuOpen(false);
    if (moveFocus) {
        document.getElementById(selected.getAttribute("aria-labelledby")).focus();
    }
}

document.querySelectorAll("#admin-navigation a, [data-section-link]").forEach(link => {
    link.addEventListener("click", event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;

        event.preventDefault();
        if (location.hash !== link.hash) {
            history.pushState(null, "", link.hash);
        }
        showSection(link.hash, true);
    });
});

window.addEventListener("hashchange", () => showSection(location.hash, true));
menuToggle.addEventListener("click", () => {
    setMenuOpen(menuToggle.getAttribute("aria-expanded") === "false");
});

document.querySelector(".sidebar").addEventListener("keydown", event => {
    if (event.key === "Escape" && menuToggle.getAttribute("aria-expanded") === "true") {
        setMenuOpen(false);
        menuToggle.focus();
    }
});

const DEMO_ADMIN_ID = "USR007";
const OFFICER = "Department Officer";
const ENTREPRENEUR = "Entrepreneur";
const roles = [ENTREPRENEUR, OFFICER, "Administrator"];
const accountStatuses = ["Active", "Inactive"];
const applicationStatuses = ["Pending", "Under Review", "Approved", "Rejected"];

const data = {
    users: [
        { id: "USR001", name: "Ananya Rao", email: "ananya.rao@example.com", role: ENTREPRENEUR, status: "Active" },
        { id: "USR002", name: "Kabir Sen", email: "kabir.sen@example.com", role: ENTREPRENEUR, status: "Active" },
        { id: "USR003", name: "Meera Kulkarni", email: "meera.kulkarni@example.com", role: ENTREPRENEUR, status: "Active" },
        { id: "USR004", name: "Vikram Das", email: "vikram.das@example.com", role: ENTREPRENEUR, status: "Inactive" },
        { id: "USR005", name: "Priya Nair", email: "priya.nair@example.com", role: OFFICER, status: "Active", departmentId: "DEP001" },
        { id: "USR006", name: "Arjun Patel", email: "arjun.patel@example.com", role: OFFICER, status: "Active", departmentId: "DEP002" },
        { id: DEMO_ADMIN_ID, name: "Neha Iyer", email: "neha.iyer@example.com", role: "Administrator", status: "Active" }
    ],
    departments: [
        { id: "DEP001", name: "Department of Industries", description: "Registers industrial units and reviews factory license applications." },
        { id: "DEP002", name: "Pollution Control Board", description: "Reviews environmental clearance and monitors emissions compliance." },
        { id: "DEP003", name: "Urban Development Department", description: "Reviews site development and industrial building plans." }
    ],
    categories: [
        {
            id: "APR001", name: "Factory License", departmentId: "DEP001",
            description: "License for operating an industrial facility.",
            documents: "Registration certificate, site layout"
        },
        {
            id: "APR002", name: "Environmental Clearance", departmentId: "DEP002",
            description: "Review of a project's environmental impact.",
            documents: "Project report, environmental impact assessment"
        },
        {
            id: "APR003", name: "Building Plan Approval", departmentId: "DEP003",
            description: "Review of plans for an industrial building.",
            documents: "Site ownership proof, building plans"
        }
    ],
    industries: [
        { id: "IND001", name: "BluePeak Textiles", ownerId: "USR001" },
        { id: "IND002", name: "GreenArc Components", ownerId: "USR002" },
        { id: "IND003", name: "Cedarline Packaging", ownerId: "USR003" },
        { id: "IND004", name: "Ironbrook Tools", ownerId: "USR004" }
    ],
    requirements: [
        { id: "CMP001", industryId: "IND001", requirement: "Factory license renewal", dueDate: "2027-01-15", description: "Provide the current safety inspection report." },
        { id: "CMP002", industryId: "IND002", requirement: "Emissions monitoring", dueDate: "2027-01-31", description: "File the quarterly monitoring report." },
        { id: "CMP003", industryId: "IND003", requirement: "Building plan compliance", dueDate: "2027-02-12", description: "Provide the signed site inspection checklist." }
    ],
    schemes: [
        {
            id: "SCH001", name: "Clean Manufacturing Grant", description: "Supports upgrades that reduce industrial energy use.",
            eligibility: "Registered small manufacturing units", benefits: "Partial reimbursement for eligible equipment"
        },
        {
            id: "SCH002", name: "Industrial Skills Programme", description: "Supports workforce training for new industrial units.",
            eligibility: "Newly registered industrial units", benefits: "Subsidised training and safety certification"
        }
    ],
    applications: [
        { id: "APP101", entrepreneurId: "USR001", industryId: "IND001", categoryId: "APR001", submitted: "2026-12-07", status: "Pending" },
        { id: "APP102", entrepreneurId: "USR002", industryId: "IND002", categoryId: "APR002", submitted: "2026-12-05", status: "Under Review" },
        { id: "APP103", entrepreneurId: "USR003", industryId: "IND003", categoryId: "APR003", submitted: "2026-12-02", status: "Approved" },
        { id: "APP104", entrepreneurId: "USR004", industryId: "IND004", categoryId: "APR001", submitted: "2026-11-30", status: "Rejected" },
        { id: "APP105", entrepreneurId: "USR002", industryId: "IND002", categoryId: "APR003", submitted: "2026-11-26", status: "Pending" }
    ]
};

const idPrefixes = { departments: "DEP", categories: "APR", requirements: "CMP", schemes: "SCH" };
const nextNumbers = Object.fromEntries(Object.entries(idPrefixes).map(([collection, prefix]) => [
    collection, Math.max(0, ...data[collection].map(record => Number(record.id.slice(prefix.length)))) + 1
]));

function nextId(collection) {
    return idPrefixes[collection] + String(nextNumbers[collection]).padStart(3, "0");
}

function findRecord(collection, id) {
    return data[collection].find(record => record.id === id);
}

function recordName(collection, id) {
    return findRecord(collection, id).name;
}

function normalize(value) {
    return value.trim().toLowerCase();
}

function hasDuplicate(collection, field, values, original, match = () => true) {
    return data[collection].some(record => record.id !== original?.id && match(record)
        && normalize(record[field]) === normalize(values[field]));
}

function isValidDate(value) {
    if (!/^(?!0000)[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)) return false;
    const date = new Date(value + "T00:00:00Z");
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

function validateRecord(collection, values, original) {
    if (collection === "users") {
        if (hasDuplicate(collection, "email", values, original)) {
            return ["email", "That email address already belongs to another user."];
        }
        if (original.id === DEMO_ADMIN_ID && (values.role !== original.role || values.status !== "Active")) {
            return ["role", "The demonstration administrator must remain active and keep the Administrator role."];
        }
        if (!roles.includes(values.role)) return ["role", "Select a valid role."];
        if (!accountStatuses.includes(values.status)) return ["status", "Select a valid account status."];
        if (values.role !== ENTREPRENEUR && (data.industries.some(industry => industry.ownerId === original.id)
            || data.applications.some(application => application.entrepreneurId === original.id))) {
            return ["role", "This user must remain an entrepreneur because they own an industry or have applications."];
        }
        if (values.role === OFFICER && !findRecord("departments", values.departmentId)) {
            return ["departmentId", "Select a valid department for the department officer."];
        }
    }
    if (collection === "departments" && hasDuplicate(collection, "name", values, original)) {
        return ["name", "A department with that name already exists."];
    }
    if (collection === "categories") {
        if (!findRecord("departments", values.departmentId)) {
            return ["departmentId", "Select a valid responsible department."];
        }
        if (original && values.departmentId !== original.departmentId
            && data.applications.some(application => application.categoryId === original.id)) {
            return ["departmentId", "This department cannot change because applications are already assigned to this category."];
        }
        if (hasDuplicate(collection, "name", values, original, record => record.departmentId === values.departmentId)) {
            return ["name", "An approval category with that name already exists in this department."];
        }
    }
    if (collection === "requirements") {
        if (!findRecord("industries", values.industryId)) return ["industryId", "Select a valid industry."];
        if (!isValidDate(values.dueDate)) return ["dueDate", "Enter a valid due date."];
    }
    if (collection === "schemes" && hasDuplicate(collection, "name", values, original)) {
        return ["name", "A government scheme with that name already exists."];
    }
    return null;
}

function saveRecord(collection, values, original) {
    if (collection === "users" && values.role !== OFFICER) values.departmentId = null;
    if (original) {
        Object.assign(original, values);
    } else {
        data[collection].push({ id: nextId(collection), ...values });
        nextNumbers[collection] += 1;
    }
}

function removeScheme(id) {
    data.schemes = data.schemes.filter(scheme => scheme.id !== id);
}

function applicationDetails(application) {
    const category = findRecord("categories", application.categoryId);
    return {
        entrepreneur: recordName("users", application.entrepreneurId),
        industry: recordName("industries", application.industryId),
        approval: category.name,
        department: recordName("departments", category.departmentId),
        departmentId: category.departmentId
    };
}

const dateFormat = new Intl.DateTimeFormat("en-GB", {
    day: "2-digit", month: "short", year: "numeric", timeZone: "UTC"
});

function formatDate(value) {
    return dateFormat.format(new Date(value + "T00:00:00Z"));
}

const statusStyles = {
    Pending: "pending", "Under Review": "review", Approved: "approved",
    Rejected: "rejected", Active: "approved", Inactive: "inactive"
};

function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

function statusBadge(status) {
    return element("span", status, "status " + statusStyles[status]);
}

function applicationCells(record, includeEntrepreneur = true) {
    const details = applicationDetails(record);
    return [
        ...(includeEntrepreneur ? [details.entrepreneur] : []), details.industry, details.approval, details.department,
        element("span", formatDate(record.submitted), "date-cell"), statusBadge(record.status)
    ];
}

const tableViews = {
    "manage-users": {
        collection: "users", label: "User",
        cells: record => [record.name, record.email, record.role, statusBadge(record.status)],
        search: record => [record.name, record.email],
        actions: record => [
            ["view", "View"], ["edit", "Edit"],
            ...(record.id === DEMO_ADMIN_ID ? [] : [["toggle", record.status === "Active" ? "Deactivate" : "Activate"]])
        ]
    },
    departments: {
        collection: "departments", label: "Department",
        cells: record => [record.name, record.description]
    },
    "approval-categories": {
        collection: "categories", label: "Approval Category",
        cells: record => [record.name, recordName("departments", record.departmentId), record.documents],
        search: record => [record.description]
    },
    compliance: {
        collection: "requirements", label: "Compliance Requirement",
        cells: record => [recordName("industries", record.industryId), record.requirement,
            element("span", formatDate(record.dueDate), "date-cell"), record.description]
    },
    "government-schemes": {
        collection: "schemes", label: "Scheme",
        cells: record => [record.name, record.description, record.eligibility, record.benefits],
        actions: () => [["edit", "Edit"], ["remove", "Remove"]]
    },
    applications: {
        collection: "applications", label: "Application", cells: applicationCells,
        actions: () => [["view", "View"]]
    }
};

function choiceOptions(values) {
    return values.map(value => [value, value]);
}

function recordOptions(collection) {
    return data[collection].map(record => [record.id, record.name]);
}

function setOptions(control, options, placeholder, selected) {
    control.replaceChildren(new Option(placeholder, ""), ...options.map(([value, label]) => new Option(label, value)));
    control.value = options.some(([value]) => value === selected) ? selected : "";
}

const tableControls = Object.fromEntries(Object.keys(tableViews).map(id => {
    const section = document.getElementById(id);
    return [id, {
        tbody: section.querySelector("tbody"),
        search: section.querySelector("[data-search]"),
        filters: [...section.querySelectorAll("[data-filter]")],
        empty: section.querySelector("[data-empty]"),
        results: section.querySelector("[data-results]")
    }];
}));

function filterOptions(sectionId, field) {
    if (field === "role") return choiceOptions(roles);
    if (field === "status") return choiceOptions(sectionId === "applications" ? applicationStatuses : accountStatuses);
    return recordOptions(field === "departmentId" ? "departments" : "industries");
}

function filterValue(record, sectionId, key) {
    if (sectionId === "applications" && key === "departmentId") return applicationDetails(record).departmentId;
    return record[key];
}

function applicationOrder(records) {
    return [...records].sort((first, second) => second.submitted.localeCompare(first.submitted));
}

function recordRow(record, cells, actions = []) {
    const row = element("tr");
    row.dataset.record = record.id;

    const heading = element("th", record.id);
    heading.scope = "row";
    row.append(heading);

    cells.forEach(value => {
        const cell = element("td");
        cell.append(value);
        row.append(cell);
    });

    if (actions.length) {
        const cell = element("td");
        const controls = element("div", undefined, "row-actions");
        actions.forEach(([action, label]) => {
            const button = element("button", label, "admin-button");
            button.type = "button";
            button.dataset.action = action;
            button.setAttribute("aria-label", label + " " + record.id);
            controls.append(button);
        });
        cell.append(controls);
        row.append(cell);
    }
    return row;
}

function renderTable(sectionId, announce = false) {
    const view = tableViews[sectionId];
    const controls = tableControls[sectionId];
    const query = normalize(controls.search.value);
    const records = sectionId === "applications" ? applicationOrder(data.applications) : data[view.collection];
    const rows = [];

    for (const record of records) {
        if (controls.filters.some(filter => filter.value && filter.value !== filterValue(record, sectionId, filter.dataset.filter))) {
            continue;
        }

        const cells = view.cells(record);
        const searchValues = view.search ? view.search(record) : [];
        const visibleValues = sectionId === "manage-users" ? [] : cells;
        const matches = [record.id, ...searchValues, ...visibleValues].some(value =>
            normalize(typeof value === "string" ? value : value.textContent).includes(query)
        );
        if (matches) rows.push(recordRow(record, cells, view.actions?.(record) ?? [["edit", "Edit"]]));
    }

    controls.tbody.replaceChildren(...rows);
    controls.empty.hidden = rows.length !== 0;
    if (announce) {
        controls.results.textContent = rows.length ? String(rows.length) + " matching records." : controls.empty.textContent;
    }
}

function renderDashboard() {
    const counts = {
        users: data.users.length,
        departments: data.departments.length,
        applications: data.applications.length,
        pending: data.applications.filter(application => application.status === "Pending").length
    };
    document.querySelectorAll("[data-stat]").forEach(card => {
        card.textContent = counts[card.dataset.stat];
    });
    const recent = applicationOrder(data.applications).slice(0, 4);
    document.querySelector("#recent-applications tbody").replaceChildren(
        ...recent.map(record => recordRow(record, applicationCells(record, false)))
    );
}

function refreshTables() {
    Object.entries(tableControls).forEach(([id, controls]) => {
        controls.filters.forEach(filter => {
            setOptions(filter, filterOptions(id, filter.dataset.filter), filter.options[0].textContent, filter.value);
        });
        renderTable(id);
    });
    renderDashboard();
}

Object.entries(tableControls).forEach(([id, controls]) => {
    controls.search.addEventListener("input", () => renderTable(id, true));
    controls.filters.forEach(filter => filter.addEventListener("change", () => renderTable(id, true)));
});

const formFields = {
    users: [
        ["name", "Full name"], ["email", "Email address", "email"],
        ["role", "Role", "select", () => choiceOptions(roles)],
        ["departmentId", "Department", "select", () => recordOptions("departments")],
        ["status", "Account status", "select", () => choiceOptions(accountStatuses)]
    ],
    departments: [["name", "Department name"], ["description", "Description", "textarea"]],
    categories: [
        ["name", "Approval name"], ["departmentId", "Responsible department", "select", () => recordOptions("departments")],
        ["description", "Description", "textarea"], ["documents", "Required documents", "textarea"]
    ],
    requirements: [
        ["industryId", "Industry", "select", () => recordOptions("industries")], ["requirement", "Requirement"],
        ["dueDate", "Due date", "date"], ["description", "Description", "textarea"]
    ],
    schemes: [
        ["name", "Scheme name"], ["description", "Description", "textarea"],
        ["eligibility", "Eligibility", "textarea"], ["benefits", "Benefits", "textarea"]
    ]
};

const dialog = document.querySelector(".admin-dialog");
const modalForm = document.getElementById("admin-modal-form");
const modalHeading = document.getElementById("modal-heading");
const modalContent = document.getElementById("modal-content");
const modalError = document.getElementById("modal-error");
const modalCancel = document.getElementById("modal-cancel");
const modalSubmit = document.getElementById("modal-submit");
const modalClose = dialog.querySelector(".modal-header button");
const feedback = document.querySelector(".admin-feedback");
let modalState;
let feedbackTimer;

function showFeedback(message) {
    clearTimeout(feedbackTimer);
    feedback.textContent = message;
    feedbackTimer = setTimeout(() => { feedback.textContent = ""; }, 6500);
}

function createField([key, label, type = "text", options], value, { readOnly = false, disabled = false } = {}) {
    const field = element("div", undefined, "modal-field");
    const id = "modal-field-" + key;
    const title = element("label", label + (readOnly ? "" : " *"));
    title.htmlFor = id;
    const control = element(type === "select" || type === "textarea" ? type : "input");
    control.id = id;
    control.name = key;
    control.required = !readOnly;
    control.disabled = disabled;
    if (type === "select") {
        setOptions(control, options(), "Select " + label.toLowerCase(), value);
    } else {
        if (control.tagName === "INPUT") control.type = type;
        if (control.tagName === "TEXTAREA") control.rows = 2;
        control.value = value ?? "";
        control.readOnly = readOnly;
    }

    const error = element("p", "", "field-error");
    error.id = id + "-error";
    error.hidden = true;
    control.setAttribute("aria-describedby", error.id);
    field.append(title, control, error);
    modalContent.append(field);
    return { field, control, error, label };
}

function syncUserDepartment(fields) {
    const officerRole = fields.role.control.value === OFFICER;
    const department = fields.departmentId;
    department.field.hidden = !officerRole;
    department.control.disabled = !officerRole;
    department.control.required = officerRole;
}

function populateForm(collection, original) {
    const idLabels = { users: "User", departments: "Department", categories: "Approval", requirements: "Compliance", schemes: "Scheme" };
    createField(["id", idLabels[collection] + " ID"], original?.id ?? nextId(collection), { readOnly: true });
    const isDemoAdmin = original?.id === DEMO_ADMIN_ID;
    const fields = Object.fromEntries(formFields[collection].map(definition => {
        const key = definition[0];
        const disabled = isDemoAdmin && (key === "role" || key === "status");
        return [key, createField(definition, original?.[key], { disabled })];
    }));

    if (collection === "users") {
        syncUserDepartment(fields);
        fields.role.control.addEventListener("change", () => syncUserDepartment(fields));
        if (isDemoAdmin) {
            modalContent.append(element("p", "The demonstration administrator must keep the Administrator role and remain active."));
        }
    }
    return fields;
}

function showDetails(collection, record) {
    let details;
    if (collection === "users") {
        details = [
            ["User ID", record.id], ["Full name", record.name], ["Email address", record.email], ["Role", record.role]
        ];
        if (record.role === OFFICER) details.push(["Department", recordName("departments", record.departmentId)]);
        details.push(["Account status", statusBadge(record.status)]);
    } else {
        const application = applicationDetails(record);
        details = [
            ["Application ID", record.id], ["Entrepreneur name", application.entrepreneur], ["Industry name", application.industry],
            ["Approval type", application.approval], ["Responsible department", application.department],
            ["Submission date", formatDate(record.submitted)], ["Current status", statusBadge(record.status)]
        ];
    }

    const list = element("dl", undefined, "modal-details");
    details.forEach(([label, value]) => {
        const description = element("dd");
        description.append(value);
        list.append(element("dt", label), description);
    });
    modalContent.append(list);
}

function openModal(section, view, action, record, trigger) {
    if (dialog.open) return;
    modalState = { section, view, action, record, trigger, submitting: false };
    modalContent.replaceChildren();
    modalError.textContent = "";
    modalSubmit.disabled = false;
    modalSubmit.hidden = action === "view";
    modalCancel.hidden = action === "view";

    const title = { add: "Add", edit: "Edit", view: "View", remove: "Remove" }[action];
    modalHeading.textContent = title + " " + view.label;

    if (action === "view") {
        showDetails(view.collection, record);
    } else if (action === "remove") {
        const message = element("p");
        message.append("Remove ", element("strong", record.name), " from the prototype?");
        modalContent.append(message);
    } else {
        modalState.fields = populateForm(view.collection, record);
    }

    modalSubmit.textContent = { add: "Add", edit: "Save", remove: "Remove" }[action] ?? "";
    dialog.showModal();
    dialog.querySelector(".modal-body").scrollTop = 0;
    if (action === "view") {
        modalClose.focus();
    } else if (action === "remove") {
        modalCancel.focus();
    } else {
        Object.values(modalState.fields)[0].control.focus();
    }
}

function restoreFocus(section, trigger, id) {
    if (trigger.isConnected) {
        trigger.focus();
    } else {
        const row = [...section.querySelectorAll("tbody tr")].find(item => item.dataset.record === id);
        const replacement = [...(row?.querySelectorAll("button") ?? [])].find(button => button.dataset.action === trigger.dataset.action);
        (replacement ?? section.querySelector("[data-search]")).focus();
    }
}

dialog.querySelectorAll("[data-dismiss]").forEach(button => {
    button.addEventListener("click", () => dialog.close());
});

dialog.addEventListener("close", () => {
    const { section, trigger, record } = modalState;
    modalState = undefined;
    restoreFocus(section, trigger, record?.id);
});

function fieldValues(fields) {
    return Object.fromEntries(Object.entries(fields).map(([key, { control }]) => [key, control.value.trim()]));
}

function validateFields(fields, values) {
    for (const [key, { control, label }] of Object.entries(fields)) {
        if (control.disabled) continue;
        if (!values[key]) return [key, label + " is required."];
        if (control.validity.typeMismatch) return [key, "Enter a valid email address."];
    }
    return null;
}

function clearErrors(fields) {
    modalError.textContent = "";
    Object.values(fields).forEach(({ control, error }) => {
        control.removeAttribute("aria-invalid");
        error.hidden = true;
    });
}

function showFieldError(fields, [key, message]) {
    const { control, error } = fields[key];
    error.hidden = false;
    error.textContent = message;
    control.setAttribute("aria-invalid", "true");
    modalError.textContent = message;
    control.focus();
}

modalForm.addEventListener("submit", event => {
    event.preventDefault();
    if (!dialog.open || modalState.submitting || modalState.action === "view") return;

    const { view, action, record, fields } = modalState;
    let values;
    if (fields) {
        clearErrors(fields);
        values = fieldValues(fields);
        const error = validateFields(fields, values) || validateRecord(view.collection, values, record);
        if (error) {
            showFieldError(fields, error);
            return;
        }
    }

    modalState.submitting = true;
    modalSubmit.disabled = true;
    if (action === "remove") {
        removeScheme(record.id);
    } else {
        saveRecord(view.collection, values, record);
    }

    refreshTables();
    dialog.close();
    const outcome = { add: "added", edit: "updated", remove: "removed" }[action];
    showFeedback(view.label + " " + outcome + " in the prototype.");
});

document.querySelector(".main-content").addEventListener("click", event => {
    const trigger = event.target.closest("button[data-action]");
    if (!trigger) return;

    const section = trigger.closest(".admin-section");
    const view = tableViews[section.id];
    const { action } = trigger.dataset;
    const id = trigger.closest("tr")?.dataset.record;
    const record = id && findRecord(view.collection, id);

    if (action === "toggle") {
        if (!record || record.id === DEMO_ADMIN_ID) return;
        record.status = record.status === "Active" ? "Inactive" : "Active";
        refreshTables();
        restoreFocus(section, trigger, id);
        showFeedback("Account " + (record.status === "Active" ? "activated" : "deactivated") + " in the prototype.");
    } else {
        openModal(section, view, action, record, trigger);
    }
});

refreshTables();
showSection(location.hash);

