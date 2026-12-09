# IndustryEase project handover

## 1. Project overview

IndustryEase is an Industrial Approval and Compliance Management System for a four-member Object-Oriented Modelling mini project based on Smart India Hackathon Problem Statement 26130. It gives industry owners one place to submit and track approvals, see compliance requirements, and find support schemes. Department Officers review assigned applications. Administrators manage the data that the other two roles use.

The application uses Python, Flask, SQLite, Jinja, HTML, CSS, and vanilla JavaScript. The integrated workflows are ready for a local academic demonstration. The repository is [siddu307/IndustryEase](https://github.com/siddu307/IndustryEase). Development is on `member2-dashboards`; GitHub's default branch at handover is `master`.

## 2. Member 2 contribution

Member 1 built the original Entrepreneur Dashboard and application form. Member 2 preserved that layout and connected those pages to the shared backend, replacing static and simulated behavior with persistent records and working navigation. Member 2 built the Administrator and Officer dashboards, the SQLite foundation and seed data, sign-in and role protection, and the application review, upload, resubmission, and notification workflows. The work also included isolated regression tests, browser QA, and demonstration preparation.

## 3. Development environment setup

Use Python 3.12 or later. Python 3.12.7 and the Flask version pinned in [requirements.txt](../requirements.txt) were verified. From PowerShell, after the development branch is available on GitHub:

```powershell
git clone https://github.com/siddu307/IndustryEase.git
Set-Location IndustryEase
git switch --track origin/member2-dashboards
python -m venv .venv
```

Activate the environment if PowerShell permits it. A native Windows environment uses `.\.venv\Scripts\Activate.ps1`. An MSYS environment may instead provide `.\.venv\bin\Activate.ps1`. If activation is unavailable or blocked, use the interpreter directly as shown below. An existing environment named `venv` can be reused by substituting its directory name.

```powershell
$portalPython = if (Test-Path .\.venv\Scripts\python.exe) {
    ".\.venv\Scripts\python.exe"
} elseif (Test-Path .\.venv\bin\python.exe) {
    ".\.venv\bin\python.exe"
} else {
    throw "Create the project virtual environment first."
}
& $portalPython -m pip install -r requirements.txt
$env:INDUSTRYEASE_SECRET_KEY = & $portalPython -c "import secrets; print(secrets.token_hex(32))"
& $portalPython -m flask --app app init-db
& $portalPython -m flask --app app seed-db
& $portalPython -m flask --app app run
```

Open [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login). Keep the same randomly generated secret in the local environment across restarts if you need sessions to remain valid. With no configured value, the application generates a fresh secret per process. Keep the secret out of Git. To run the test suite in a separate terminal, select the same interpreter and run:

```powershell
& $portalPython -B -m unittest discover -s tests -v
```

`init-db` creates missing structures and applies the supported additive migration. It can be run against a fresh checkout or a Phase 6A database. A teammate does not need anyone else's SQLite file. The seed command is separate and can be skipped when you want an empty database.

## 4. Demonstration accounts

| Name | Role | Email | Department |
| --- | --- | --- | --- |
| Ananya Rao | Entrepreneur | `ananya.rao@example.com` | — |
| Priya Nair | Department Officer | `priya.nair@example.com` | Department of Industries |
| Neha Iyer | Administrator | `neha.iyer@example.com` | — |

When seed accounts are missing, `seed-db` asks for a local-only password of 12 to 128 characters at a hidden prompt. New demo accounts use the chosen password. Existing account records and passwords are preserved. Sign in with the password chosen when the relevant account was created.

## 5. Project directory and maintenance map

```text
IndustryEase/
  app.py
  auth.py
  admin_api.py
  officer_api.py
  entrepreneur.py
  notifications.py
  portal_data.py
  private_files.py
  database.py
  schema.sql
  seed.py
  requirements.txt
  .gitignore
  README.md
  templates/
    dashboard.html, application.html
    admin_dashboard.html, officer_dashboard.html
    login.html, register.html, error.html, notifications.html
    _auth.html, _application_fields.html, _entrepreneur_nav.html
    _entrepreneur_views.html, _session_links.html, _session_meta.html
  static/
    css/   dashboard.css, application.css, admin_dashboard.css,
           officer_dashboard.css, auth.css
    js/    dashboard.js, application.js, admin_dashboard.js,
           officer_dashboard.js, owner_navigation.js, auth.js, portal.js
  tests/
    test_database.py
    test_portal.py
  docs/
    HANDOVER.md
    phase-6a.md
    phase-7a-demo.md
  instance/       [generated locally and ignored]
  report_assets/  [local report assets and ignored]
```

| When changing | Start here |
| --- | --- |
| Application configuration or top-level pages | [app.py](../app.py) builds the Flask app, registers blueprints, configures sessions and errors, and renders the role dashboards. |
| SQLite schema or setup | [schema.sql](../schema.sql) defines tables and indexes. [database.py](../database.py) opens a Flask-context connection, enables foreign keys, closes connections at teardown, and handles initialization and additive migration. [seed.py](../seed.py) loads fictional records in a transaction. |
| Sign-in, signup, sessions, or authorization | [auth.py](../auth.py), the authentication templates, and [auth.js](../static/js/auth.js). |
| Entrepreneur features | [entrepreneur.py](../entrepreneur.py), `templates/dashboard.html`, `templates/application.html`, their partials, and the corresponding scripts. |
| Administration | [admin_api.py](../admin_api.py), [admin_dashboard.html](../templates/admin_dashboard.html), and [admin_dashboard.js](../static/js/admin_dashboard.js). |
| Officer review | [officer_api.py](../officer_api.py), [officer_dashboard.html](../templates/officer_dashboard.html), and [officer_dashboard.js](../static/js/officer_dashboard.js). |
| Shared request validation, queries, and writes | [portal_data.py](../portal_data.py) contains scoped application queries, status labels, transaction and validation helpers, and notification inserts. [portal.js](../static/js/portal.js) sends same-site JSON or multipart requests with CSRF when needed. |
| Uploads and downloads | [private_files.py](../private_files.py) validates and writes files in private storage. The download endpoint is in [entrepreneur.py](../entrepreneur.py). |
| Notifications | [notifications.py](../notifications.py), [notifications.html](../templates/notifications.html), and the shared session links. |
| Visual design and regression coverage | `static/css/` holds the styles by screen. `tests/test_database.py` and `tests/test_portal.py` use isolated databases and upload folders. `requirements.txt` pins Flask. |

## 6. System architecture

```text
Browser
  Jinja-rendered HTML + shared CSS + vanilla JavaScript
  | page loads, form requests, and JSON or multipart requests
  v
Flask app and route modules
  Session + role + ownership/assignment checks + CSRF on writes
  | transactions and scoped queries         | validated file reads/writes
  v                                         v
Shared SQLite database                 Private instance uploads
  records, status, and references       file contents
```

One Flask application serves all three roles. Jinja renders pages and JavaScript requests updates from the backend. A role sees committed changes after another fetch or page refresh. There is no WebSocket synchronization.

## 7. Database structure

| Table | Primary key and foreign keys | Purpose and important fields |
| --- | --- | --- |
| `departments` | PK `department_id` | Department name and description. Names are case-insensitively unique. |
| `users` | PK `user_id`; optional FK `department_id` to `departments` | Name, unique case-insensitive email, password hash, optional phone and designation, role, and account status. Officers require a department; other roles do not have one. |
| `industries` | PK `industry_id`; FK `entrepreneur_id` to `users` | An owner's industry name, type, location, and registration number. The industry and owner pair is unique for the application ownership relationship. |
| `approvals` | PK `approval_id`; FK `department_id` to `departments` | Approval category name and description. Names are unique within a department. |
| `approval_required_documents` | PK `required_document_id`; FK `approval_id` to `approvals` | Named checklist items per approval category. |
| `applications` | PK `application_id`; FKs `entrepreneur_id` and optional `assigned_officer_id` to `users`, `approval_id` to `approvals`, and the `(industry_id, entrepreneur_id)` pair to `industries` | Submission and decision dates, status, project description, declaration, officer remarks, and resubmission note. |
| `application_drafts` | PK/FK `entrepreneur_id` to `users` | One private draft per owner. The JSON payload contains selected industry, category, and project description. |
| `documents` | PK `document_id`; FK `application_id` to `applications`; optional FK `required_document_id` to `approval_required_documents` | Display filename, type, optional private file reference, and verification status. At most one attached document record exists per application and checklist item. |
| `compliance` | PK `compliance_id`; FK `industry_id` to `industries` | Industry compliance requirement, due date, and description. |
| `government_schemes` | PK `scheme_id` | Unique scheme name, description, eligibility, and benefits. |
| `notifications` | PK `notification_id`; FK `user_id` to `users`; optional FK `application_id` to `applications` | Message, creation timestamp, and read flag for the intended recipient. |

The default database is `instance/industryease.db`; `INDUSTRYEASE_DATABASE` overrides it. SQLite files and sidecars are local and ignored because they contain account and application data. The additive migration in `init-db` creates the drafts table and adds `applications.resubmission_note` if it is missing. Initialization and seeding are explicit operations and do not run on Flask startup. Seeding inserts missing demo records without replacing existing ones. See the [database foundation notes](phase-6a.md) for field mapping and sample-data reconciliation.

## 8. Authentication and role-based access

Users share `/login`. Public registration at `/register` creates Entrepreneur accounts. Werkzeug verifies password hashes, then Flask clears any previous login state and stores the current user ID in a signed session cookie. The app checks that the account is still active and reads its current role on subsequent requests. Sign-in redirects an Entrepreneur to `/`, an Administrator to `/admin`, and a Department Officer to `/officer`.

Cookies are HttpOnly and SameSite=Lax. Local development uses HTTP; the secure-cookie option is available for HTTPS. State-changing requests require a session CSRF token. Forms include `_csrf` and the shared API helper uses `X-CSRF-Token`. Logout is a CSRF-protected POST that clears the session.

Authorization is enforced on the server. Entrepreneurs access their records, drafts, and documents. Officers access applications assigned to them in their department. Administrators edit authorized reference data, monitor applications, and assign pending cases without making decisions. An inactive account loses protected access on its next request.

## 9. Entrepreneur dashboard

The overview shows the owner's recent applications and status counts. **My Industry** creates or edits industry profiles. **Apply for Approval** uses those profiles and the checklist of the chosen category. Draft saving persists the selected fields privately and excludes files and the declaration; submission clears the draft. **My Applications** supports search and status filtering and shows decisions, remarks, and documents. A request for additional information adds a resubmission form to that application. **Compliance**, **Government Schemes**, and **Notifications** read shared records.

The dashboard and its detail sections use Jinja. The form and industry editor send requests to the Entrepreneur routes via the shared JavaScript API helper.

## 10. Administrator dashboard

The overview shows users, departments, applications, pending applications, and recent activity. Administrators can edit user records and activate or deactivate accounts. They can create or edit departments, approval categories, checklists, and compliance requirements, and add, edit, or remove schemes. Relationship checks prevent changes that would invalidate ownership or existing assignments. Once an application uses a category, its department and checklist remain locked.

**Applications** supports monitoring and pending assignment or reassignment to an active officer in the responsible department. The Administrator can view document metadata and remarks. Decision actions belong to the assigned Officer.

## 11. Department Officer dashboard

The overview shows assigned, pending, under-review, processed, and awaiting-information counts. The officer can open their assigned applications, start a pending review, download actual attachments, update verification, and save remarks. The review dialog supports approval, rejection, and additional-information requests. Approved and rejected records are read-only in **Processed Applications**. The server limits access to the officer on the assignment and checks the department against the application category.

## 12. Application lifecycle

```text
Private draft (optional)
    |
    v submit
Pending
    |
    v assigned officer starts review
Under Review ------ approve ------> Approved (final)
    |   |
    |   +---------- reject -------> Rejected (final)
    |
    +-------- request information --> Additional Info Required
                                      |
                                      +-- owner resubmits --> Under Review
```

| Display label | Stored status |
| --- | --- |
| Pending | `pending` |
| Under Review | `under_review` |
| Approved | `approved` |
| Rejected | `rejected` |
| Additional Info Required | `additional_info_required` |

A draft is a separate record and never enters the review queue. On submission, the backend picks the first active officer in the category's department ordered by user ID. Without an eligible officer the application remains pending and unassigned. An Administrator can assign it once an eligible officer exists. Draft and submission checks protect ownership; the submission token prevents the same submitted form from creating duplicate records.

Approval requires a valid stored file and Verified status for every checklist item. Rejection and additional-information requests require remarks. An owner resubmits corrections on the same application ID, providing replacements for missing or invalid required files. Replaced documents return to Not Verified; unchanged documents keep their verification. Approved and rejected cases cannot transition again.

## 13. Document upload and storage

PDF, PNG, JPG, and JPEG are supported. The default maximum is 4 MiB per file and 20 MiB per request. The environment variables `INDUSTRYEASE_MAX_DOCUMENT_BYTES` and `INDUSTRYEASE_MAX_CONTENT_LENGTH` can override those limits. Server validation checks the extension, file content markers, required checklist slots, file sizes, and the authenticated application scope. A sanitized display name is stored separately from the random stored filename.

The default storage directory is `instance/uploads/`. The server creates it when saving the first valid upload. `INDUSTRYEASE_UPLOAD_DIR` can override it, but storage must be outside public static files. The owner or assigned Officer may download through the authenticated route; Administrative viewing uses metadata. Documents are delivered as attachments. Verification values are Not Verified (`not_verified`), Verified (`verified`), and Invalid (`invalid`).

Supporting files may contain private information, so uploads are ignored by Git. Use synthetic sample files clearly labeled for demonstration. Seed metadata does not substitute for actual uploaded evidence. File-type validation is implemented; malware scanning is not.

## 14. Notification system

Submission adds an in-app notice for the Entrepreneur and a notice for the Officer if assigned. Administrator assignment or reassignment notifies the new officer and the owner. Approval, rejection, and additional-information requests notify the Entrepreneur. Resubmission notifies the assigned officer. Notices are written with the application changes in the same transaction.

The sidebar shows the recipient's unread count. The inbox shows persisted notices and supports marking them read. Recipients see updates after the next fetch or refresh. There are no email or SMS notifications.

## 15. Routes and APIs

All protected page routes require a valid session. API data is JSON unless specified otherwise. Mutating routes require CSRF in addition to the indicated role.

| Authentication and shared pages | Method | Access | Request or response |
| --- | --- | --- | --- |
| `/login` | GET, POST | Public | HTML form. POST accepts email, password, and CSRF; valid credentials redirect by role. |
| `/register` | GET, POST | Public | HTML form with name, email, phone, password, confirmation, and CSRF. Creates an Entrepreneur only. |
| `/logout` | POST | Signed-in user | Clears the session and redirects to login. |
| `/static/<path:filename>` | GET | Public | Public source CSS and JavaScript. Private uploads are outside this directory. |

| Entrepreneur | Method | Access and behavior |
| --- | --- | --- |
| `/` | GET | Entrepreneur. Overview or selected view through `view`; application tracking supports `q`, `status`, and `application`. |
| `/application` | GET | Entrepreneur. Submission page or owner's correction form with `resubmit=<application_id>`. |
| `/api/entrepreneur/industries` | GET, POST | Entrepreneur. Lists owned industries or creates a profile from `name`, `type`, `location`, and `registration`. |
| `/api/entrepreneur/industries/<industry_id>` | PATCH | Entrepreneur. Updates an owned industry with the same fields. |
| `/api/entrepreneur/draft` | GET, PUT | Entrepreneur. Reads or saves `industryId`, `approvalId`, and `projectDescription` for the signed-in owner. |
| `/api/entrepreneur/applications` | POST | Entrepreneur. Multipart form includes industry and approval IDs, description, declaration, submission token, and required `document_<requirement_id>` file fields. JSON reports the application ID and redirect URL. |
| `/api/entrepreneur/applications/<application_id>/resubmit` | POST | Entrepreneur. Owner only. Multipart `responseNote` and required replacements; JSON reports the original ID and redirect. |
| `/documents/<document_id>` | GET | Owner or assigned Department Officer from the responsible department. Returns an actual uploaded attachment. |

| Administrator | Method | Request or response |
| --- | --- | --- |
| `/admin` | GET | Administrator dashboard HTML. |
| `/api/admin/data` | GET | Dashboard statistics, row collections, and application metadata. Excludes password hashes and private file paths. |
| `/api/admin/records/<kind>` | POST | Creates a department, category, compliance requirement, or scheme. JSON fields depend on `kind`. Category checklists use a `documents` string with separate items. |
| `/api/admin/records/<kind>/<record_id>` | PATCH, DELETE | Updates an eligible record. `users` supports profile changes and the account `status` toggle. DELETE is limited to schemes. |
| `/api/admin/applications/<application_id>/assignment` | PATCH | Accepts `officerId` for an eligible pending assignment. |

| Department Officer | Method | Request or response |
| --- | --- | --- |
| `/officer` | GET | Officer dashboard HTML. |
| `/api/officer/data` | GET | Assigned application collection and scoped related department, category, industry, and owner details. |
| `/api/officer/applications/<application_id>` | GET | Returns the scoped application. |
| `/api/officer/applications/<application_id>/documents/<document_id>` | PATCH | Accepts the `verification` state and returns the updated application. |
| `/api/officer/applications/<application_id>/remarks` | PATCH | Accepts `remarks` up to 1,000 characters and returns the updated application. |
| `/api/officer/applications/<application_id>/transition` | POST | Accepts the stored `status` code and optional or required `remarks` depending on the transition. Returns the updated application. |

| Notifications | Method | Access and behavior |
| --- | --- | --- |
| `/notifications` | GET | Signed-in user. HTML inbox scoped to that user. |
| `/api/notifications` | GET | Signed-in user. JSON notices and unread count. |
| `/notifications/<notification_id>/read` | POST | Intended recipient only. Marks read and redirects to the inbox. |
| `/api/notifications/<notification_id>/read` | POST | Intended recipient only. Marks read and returns JSON. |

## 16. Testing and QA

| Verification | Evidence |
| --- | --- |
| Phase 8 automated tests | **19 passed, 0 failed, 0 skipped** using the documented unittest command. Dependency consistency also passed. Tests cover schema and migration, seed behavior, authentication, CSRF, role and ownership restrictions, assignment, transitions, uploads, notifications, and end-to-end API workflows. |
| Phase 8 startup and role smoke check | A fresh isolated SQLite database was initialized and seeded. Seed repeat and reinitialization preserved records. The Flask CLI started, the login and registration pages responded, and all three role dashboards and their matching form or data routes loaded after login. |
| Phase 7A browser QA | Chrome exercised submission, approval, rejection, information requests, resubmission, Administrator changes, notification reading, and shared updates. The six main pages were checked at 1440, 1024, 768, 390, and 320 pixels. Tables and dialogs were checked for overflow. |
| Phase 7A persistence | A separate Flask restart preserved decisions, correction notes, authorized files, read notices, and administrative edits. Static routes did not serve private files. |
| Phase 8 scope | The full responsive browser run was not repeated. Local academic report assets are outside the repository. |

## 17. End-to-end demonstration

1. Sign in as **Ananya Rao**. Add an industry in **My Industry**, or complete the missing fields on an existing sample profile.
2. Open **Apply for Approval**, choose **Factory License**, and attach labeled synthetic files for the registration certificate and site layout. Enter the project description, accept the declaration, and submit. Note the application ID and Pending status.
3. Sign out, sign in as **Priya Nair**, open **Assigned Applications**, and choose the same application. Select **Start Review**.
4. Download the attachments, verify the checklist, mark both documents **Verified**, save remarks, and confirm **Approve Application**.
5. Sign back in as Ananya and open **My Applications** and **Notifications**. Show the approved status, decision date, remarks, and notification.
6. Sign in as **Neha Iyer**, find the same record in **Applications**, and show the matching decision and review metadata without editing it.

For a rejection demonstration, use a separate application and enter the reason before confirming rejection. For an information request, use another case. Request a corrected site layout as Priya, then sign in as Ananya and submit the revised file. Open the same application as Priya, show that it is Under Review and the replacement starts Not Verified, and then complete the review. See the [timed viva and demonstration guide](phase-7a-demo.md).

## 18. Troubleshooting

| Symptom | What to check |
| --- | --- |
| `No module named flask` | Run `& $portalPython -m flask --version`. Use the interpreter from the virtual environment and install with `& $portalPython -m pip install -r requirements.txt`. MSYS commonly uses `bin/python.exe` instead of `Scripts/python.exe`. |
| PowerShell blocks activation | Use the virtual environment's interpreter path directly. Activation is optional. |
| Missing database or tables | Check `INDUSTRYEASE_DATABASE` for an unintended override, then run `init-db` with the correct interpreter. It also creates the local instance directory when needed. |
| Demo accounts are missing | Use `seed-db` after `init-db`. The seed prompt is required only for missing demo accounts. |
| Sign-in fails | Confirm the email, the password originally chosen for the account, and that the account is active. Running the seed again does not change an existing password. |
| Sessions expire after restarting | Keep the same local `INDUSTRYEASE_SECRET_KEY`, or sign in again when using the per-process fallback. If secure cookies are enabled, use HTTPS; plain local HTTP needs that setting disabled. |
| Port 5000 is already in use | Stop your previous development server or run with `--port 5001` and open that port in the browser. |
| Uploads cannot be saved or found | Check the configured directory is writable and outside public static files. Its creation is automatic on upload. Verify the file limits and remember that metadata-only demo records have no downloadable file. |
| A legacy database needs migration | Back up your local database before structural changes. Run `init-db` for the supported additive migration. If it fails, inspect the error and database path instead of deleting or resetting the database. |
| An officer cannot see an application | Check its assigned user, approval category department, and the officer's active status. An Administrator can assign an eligible pending case. |
| CSS or JavaScript fails to load | Open the page through Flask, not as a local HTML file. Check the server URL and confirm the tracked `static/` assets exist on the expected branch. Reload if the browser is using old assets. |

## 19. GitHub integration

Clone and select the branch using section 3. If you already have a clone, first inspect your local status and fetch:

```powershell
git status --short --branch
git fetch origin
git branch -avv
git log --oneline --left-right origin/master...origin/member2-dashboards
git diff --stat origin/master...origin/member2-dashboards
git diff origin/master...origin/member2-dashboards
```

Run the app and tests locally before combining changes. Keep your work on your own feature branch and review both sides before resolving conflicts. If there is overlapping work, agree on ownership of each change with the other member, resolve deliberately on an integration branch, and rerun the relevant tests. Avoid overwriting another branch or replacing history. The project owner will open the pull request manually. The development branch should be reviewed and integrated by the team before changing `master`.

## 20. Known limitations and remaining work

- IndustryEase is a local academic prototype and has not been deployed to production.
- Notifications are in-app only. Uploads are validated but are not malware-scanned. Files replaced during resubmission do not have a full version history.
- The SRS and UML diagrams were not available in the checkout, so formal comparison against them remains unverified.
- The manual pull request, teammate review and integration, and academic report formatting and screenshot insertion remain separate. The 23 screenshots, index, and synthetic samples in the local `report_assets/phase7/` directory are intentionally excluded from the repository.

## 21. Handover checklist

- [ ] Clone IndustryEase and select `member2-dashboards`.
- [ ] Create or select a virtual environment, install the dependencies, and configure a local secret.
- [ ] Run `init-db` and seed the demo accounts in the intended local database.
- [ ] Start Flask and sign in as all three roles.
- [ ] Run one synthetic application through submission, document verification, and approval.
- [ ] Confirm the Entrepreneur, Officer, and Administrator see the expected records.
- [ ] Run the complete automated test suite.
- [ ] Read this handover, the [README](../README.md), and the [viva guide](phase-7a-demo.md).
- [ ] Compare changes with the default branch and coordinate team integration.
