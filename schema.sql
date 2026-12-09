CREATE TABLE IF NOT EXISTS departments (
    department_id TEXT PRIMARY KEY NOT NULL,
    department_name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(trim(department_name)) > 0),
    description TEXT NOT NULL CHECK (length(trim(description)) > 0)
);

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    email TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (email = trim(email) AND length(email) > 0),
    password_hash TEXT NOT NULL CHECK (length(trim(password_hash)) > 0),
    phone TEXT,
    role TEXT NOT NULL CHECK (role IN ('entrepreneur', 'department_officer', 'administrator')),
    account_status TEXT NOT NULL DEFAULT 'active' CHECK (account_status IN ('active', 'inactive')),
    department_id TEXT REFERENCES departments (department_id),
    designation TEXT,
    CHECK (
        (role = 'department_officer' AND department_id IS NOT NULL)
        OR (role <> 'department_officer' AND department_id IS NULL)
    )
);

CREATE TABLE IF NOT EXISTS industries (
    industry_id TEXT PRIMARY KEY NOT NULL,
    entrepreneur_id TEXT NOT NULL REFERENCES users (user_id),
    industry_name TEXT NOT NULL CHECK (length(trim(industry_name)) > 0),
    industry_type TEXT,
    location TEXT,
    registration_number TEXT,
    UNIQUE (industry_id, entrepreneur_id)
);

CREATE TABLE IF NOT EXISTS approvals (
    approval_id TEXT PRIMARY KEY NOT NULL,
    department_id TEXT NOT NULL REFERENCES departments (department_id),
    approval_name TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(approval_name)) > 0),
    description TEXT NOT NULL CHECK (length(trim(description)) > 0),
    UNIQUE (department_id, approval_name)
);

CREATE TABLE IF NOT EXISTS approval_required_documents (
    required_document_id TEXT PRIMARY KEY NOT NULL,
    approval_id TEXT NOT NULL REFERENCES approvals (approval_id),
    document_name TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(document_name)) > 0),
    UNIQUE (approval_id, document_name)
);

CREATE TABLE IF NOT EXISTS applications (
    application_id TEXT PRIMARY KEY NOT NULL,
    entrepreneur_id TEXT NOT NULL REFERENCES users (user_id),
    industry_id TEXT NOT NULL,
    approval_id TEXT NOT NULL REFERENCES approvals (approval_id),
    assigned_officer_id TEXT REFERENCES users (user_id),
    submission_date TEXT NOT NULL CHECK (date(submission_date, '+0 days') IS submission_date),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'under_review', 'approved', 'rejected', 'additional_info_required')),
    remarks TEXT CHECK (length(remarks) <= 1000),
    decision_date TEXT CHECK (
        decision_date IS NULL OR (
            status IN ('approved', 'rejected')
            AND date(decision_date, '+0 days') IS decision_date
            AND decision_date >= submission_date
        )
    ),
    project_description TEXT CHECK (length(trim(project_description)) > 0),
    declaration_accepted INTEGER CHECK (declaration_accepted IN (0, 1)),
    resubmission_note TEXT CHECK (length(resubmission_note) <= 1000),
    FOREIGN KEY (industry_id, entrepreneur_id) REFERENCES industries (industry_id, entrepreneur_id)
);

CREATE TABLE IF NOT EXISTS application_drafts (
    entrepreneur_id TEXT PRIMARY KEY NOT NULL REFERENCES users (user_id),
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY NOT NULL,
    application_id TEXT NOT NULL REFERENCES applications (application_id),
    required_document_id TEXT REFERENCES approval_required_documents (required_document_id),
    document_name TEXT NOT NULL CHECK (length(trim(document_name)) > 0),
    document_type TEXT,
    file_path TEXT,
    verification_status TEXT NOT NULL DEFAULT 'not_verified'
        CHECK (verification_status IN ('not_verified', 'verified', 'invalid')),
    UNIQUE (application_id, required_document_id)
);

CREATE TABLE IF NOT EXISTS compliance (
    compliance_id TEXT PRIMARY KEY NOT NULL,
    industry_id TEXT NOT NULL REFERENCES industries (industry_id),
    requirement TEXT NOT NULL CHECK (length(trim(requirement)) > 0),
    due_date TEXT NOT NULL CHECK (date(due_date, '+0 days') IS due_date),
    description TEXT NOT NULL CHECK (length(trim(description)) > 0)
);

CREATE TABLE IF NOT EXISTS government_schemes (
    scheme_id TEXT PRIMARY KEY NOT NULL,
    scheme_name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(trim(scheme_name)) > 0),
    description TEXT NOT NULL CHECK (length(trim(description)) > 0),
    eligibility TEXT NOT NULL CHECK (length(trim(eligibility)) > 0),
    benefits TEXT NOT NULL CHECK (length(trim(benefits)) > 0)
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id TEXT PRIMARY KEY NOT NULL,
    user_id TEXT NOT NULL REFERENCES users (user_id),
    application_id TEXT REFERENCES applications (application_id),
    message TEXT NOT NULL CHECK (length(trim(message)) > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1))
);

CREATE INDEX IF NOT EXISTS users_department_idx ON users (department_id);
CREATE INDEX IF NOT EXISTS industries_entrepreneur_idx ON industries (entrepreneur_id);
CREATE INDEX IF NOT EXISTS applications_entrepreneur_idx ON applications (entrepreneur_id, submission_date);
CREATE INDEX IF NOT EXISTS applications_industry_idx ON applications (industry_id, entrepreneur_id);
CREATE INDEX IF NOT EXISTS applications_approval_idx ON applications (approval_id);
CREATE INDEX IF NOT EXISTS applications_officer_idx ON applications (assigned_officer_id, status);
CREATE INDEX IF NOT EXISTS applications_status_idx ON applications (status);
CREATE INDEX IF NOT EXISTS documents_requirement_idx ON documents (required_document_id);
CREATE INDEX IF NOT EXISTS compliance_industry_idx ON compliance (industry_id, due_date);
CREATE INDEX IF NOT EXISTS notifications_user_idx ON notifications (user_id, is_read, created_at);
CREATE INDEX IF NOT EXISTS notifications_application_idx ON notifications (application_id);
