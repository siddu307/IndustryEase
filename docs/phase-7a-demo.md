# IndustryEase Phase 7A demonstration and viva guide

## Demonstration accounts

| Name | Role | Email | Department |
| --- | --- | --- | --- |
| Ananya Rao | Entrepreneur | `ananya.rao@example.com` | Not applicable |
| Priya Nair | Department Officer | `priya.nair@example.com` | Department of Industries |
| Neha Iyer | Administrator | `neha.iyer@example.com` | Not applicable |

Use the password chosen when the account was seeded. The starter database on this checkout already contains these accounts. To set up another database, choose a new local password at the hidden prompt. Existing accounts and passwords are preserved.

To run a separate demo on port 5003, use an unused demo path and the interpreter from the project's virtual environment. The PowerShell example below uses the existing MSYS environment. Replace the interpreter path with `.\.venv\Scripts\python.exe` for a native Windows environment.

```powershell
$portalPython = ".\venv\bin\python.exe"
$env:INDUSTRYEASE_DATABASE = "instance/phase7-demo/industryease.db"
$env:INDUSTRYEASE_UPLOAD_DIR = "instance/phase7-demo/uploads"
$env:INDUSTRYEASE_SECRET_KEY = & $portalPython -c "import secrets; print(secrets.token_hex(32))"
& $portalPython -m flask --app app init-db
& $portalPython -m flask --app app seed-db
& $portalPython -m flask --app app run --port 5003
```

Open [the demo login](http://127.0.0.1:5003/login). Shut down this demo process and close its PowerShell window when finished so the database and upload overrides do not carry over to other runs. The commands neither reset the main database nor overwrite existing demo records.

## Five-to-seven-minute presentation

| Time | What to show |
| --- | --- |
| 0:00–0:45 | Explain the three roles. Sign in as Ananya and open her industries and current application statuses. |
| 0:45–1:45 | Open **Apply for Approval** for a complete industry profile. Choose **Factory License**, upload the synthetic registration and site layout images, accept the declaration, and submit. Point out Pending and the recorded department and officer. |
| 1:45–3:15 | Sign in as Priya. Open the same application, start review, download both attachments, mark them Verified, save a short remark, and confirm approval. |
| 3:15–4:15 | Sign back in as Ananya and show Approved, the officer remarks, the latest notification, and mark-as-read. |
| 4:15–5:30 | Sign in as Neha. Find the same application in **Applications** and show that monitoring is read-only. Show a compliance or scheme change in the Entrepreneur view after refresh. |
| 5:30–6:30 | Use a prepared application awaiting additional information. Show the request, the resubmission form, and how replacing a document keeps the application ID and resets verification for that document. |

Prepare the walkthrough in a separate database and use only synthetic files. The local report assets include three visibly labelled examples in `report_assets/phase7/sample_documents/`: registration, site layout, and a revised site layout. To reproduce the report dataset, seed a fresh demo database, create a complete fictional industry profile, and submit separate Factory License applications. Leave one Pending, start review on one, approve one after verifying its real synthetic attachments, reject one with remarks, and request a corrected layout on one. For a resubmission example, submit the revised layout on another requested application. Approval of historical metadata-only records is blocked. To repeat a run, create a fresh isolated database path or submit a fresh application each time.

## Viva reference

| Topic | Explanation |
| --- | --- |
| Architecture | One Flask application renders Jinja pages and serves JSON routes. HTML supplies the page structure, CSS shares the IndustryEase styling, and vanilla JavaScript updates forms and tables. |
| SQLite | SQLite stores shared records and enables foreign keys. Related writes, including decisions and their notifications, are committed together. Local database initialization adds missing structures while preserving records. |
| Authentication | Werkzeug verifies password hashes at login. Flask stores the authenticated user ID in a signed session cookie. In-app writes require a CSRF token. |
| Authorization | Flask reloads the active account and checks roles on requests. Entrepreneurs are limited to their own records. Officers are limited to applications assigned to them in their department. Administrators manage reference data and monitor applications. |
| Relationships | Users have a role and officers belong to departments. Industries belong to entrepreneurs. Applications link an entrepreneur, their industry, an approval category, and optionally an officer. Categories carry required-document checklists. Documents belong to applications, compliance belongs to industries, and notifications belong to their recipient. |
| State lifecycle | Pending moves to Under Review. An officer can then approve, reject, or request more information. Valid resubmission moves the existing application back to Under Review. Approved and Rejected are final. |
| Assignment | The first active officer ordered by user ID in the responsible department is assigned automatically. An Administrator can assign or reassign a pending case to an eligible officer. If no officer is eligible, the submitted application stays unassigned. |
| Uploaded files | The server checks file size, extension, and content markers, saves the file under a generated private name, and stores its reference in SQLite. Downloads require application access. Approval requires valid stored files for every checklist item and verified statuses. |
| Shared dashboard updates | The three roles read from the same database after a refresh or a successful save. No live push or external messaging is used. |
| Notifications | Submission, assignment, decisions, and resubmission create in-app notices. Only the recipient can read or mark their notices. |

The system is an academic prototype. Uploads are not malware-scanned. The SRS and UML diagrams were unavailable in the checkout, so formal consistency verification with those documents could not be completed. The Phase 6A mapping documents the relationship assumptions from the project brief.
