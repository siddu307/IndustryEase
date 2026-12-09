# IndustryEase

IndustryEase is a Flask and SQLite portal for industrial approval and compliance workflows. Entrepreneurs register industries, apply for approvals, and track decisions. Department Officers review their assigned applications. Administrators maintain reference data and monitor applications. The project uses Jinja, HTML, CSS, and vanilla JavaScript.

## Local setup

Use Python 3.12 or later. In PowerShell on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:INDUSTRYEASE_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
python -m flask --app app init-db
python -m flask --app app seed-db
python -m flask --app app run
```

If PowerShell reports `No module named flask` while using an existing MSYS virtual environment, run the commands with that environment's interpreter directly:

```powershell
.\venv\bin\python.exe -m flask --app app init-db
.\venv\bin\python.exe -m flask --app app seed-db
.\venv\bin\python.exe -m flask --app app run
```

On macOS or Linux, activate with `source .venv/bin/activate` and set a local secret with `export INDUSTRYEASE_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"`. An existing MSYS Python environment may use `venv/bin` instead of `Scripts`. Reuse an existing environment if it already has Flask installed.

`init-db` also upgrades a Phase 6A database in place. It adds a per-account draft table and a nullable resubmission note while preserving the existing records. Run it before using the integrated application. The separate, optional `seed-db` command prompts for a local-only password of 12 to 128 characters when demo accounts are absent. Existing users, passwords, and other rows are preserved. Flask does not reset or seed the database on startup.

The default database is `instance/industryease.db` and private files go to `instance/uploads/`. Set `INDUSTRYEASE_DATABASE` or `INDUSTRYEASE_UPLOAD_DIR` to use a different location. Both defaults are ignored by Git. Keep any custom upload directory outside Flask's public static directory. The session secret is read from the environment and falls back to a random key per process for a single local server. Keep it stable across restarts if you want existing sessions to remain valid. Debug mode is off by default. For HTTPS, set `INDUSTRYEASE_SESSION_COOKIE_SECURE=true`. Local HTTP uses HttpOnly and SameSite=Lax cookies and a CSRF token for writes. Do not share the demo password or secret in Git.

## Sign in and demonstrate a review

Open [the login page](http://127.0.0.1:5000/login). Use the password you chose at seeding for any of the following fictional accounts:

| Role | Email | Home |
| --- | --- | --- |
| Entrepreneur | `ananya.rao@example.com` | `/` |
| Department Officer | `priya.nair@example.com` | `/officer` |
| Administrator | `neha.iyer@example.com` | `/admin` |

1. Sign in as Ananya. In **My Industry**, add an industry or complete BluePeak Textiles' missing registration number.
2. Open **Apply for Approval**, select the industry and **Factory License**, and attach a harmless PDF, PNG, or JPEG for each checklist item. Accept the declaration and submit. The application begins in Pending.
3. Sign in as Priya, open the record from **Assigned Applications**, and choose **Start Review**. Download and inspect both attachments, mark them Verified, and optionally save remarks. Confirm approval.
4. Sign in as Ananya to see the Approved status and notification. Sign in as Neha and open **Applications** to monitor the same record. For a resubmission example, use a separate application and choose **Request Additional Information** with remarks before returning to the entrepreneur's tracking page.
5. Reopen or reload dashboards after switching roles to see current shared records. Notifications are in-app and listed in each sidebar.

New submissions are assigned to the first active Department Officer in the category's department when ordered by user ID. If the department has no eligible officer, the application stays pending and unassigned. The Administrator can assign or reassign pending applications to active officers from the responsible department. A category's department and checklist stay locked while applications reference it.

## Routes and storage

- `/login`, `/register`, and POST `/logout` handle sessions. Public registration is Entrepreneur-only. Administrator and Officer accounts can be initialized through the demo seed or managed by an authorized administrator.
- `/` and `/application` serve the Entrepreneur dashboard and submission or resubmission form. Current forms store one server-side draft per entrepreneur. Drafts never create application rows and never contain uploads or credentials. The integrated form does not read the older shared browser draft key.
- `/admin` and `/officer` serve the role dashboards. Related requests use `/api/admin/`, `/api/officer/`, and `/api/entrepreneur/`. Roles, account status, owner IDs, assignments, and decision state are checked on the server.
- `/documents/<document_id>` sends the owner's or assigned officer's file as an attachment. Administrators see metadata. File validation checks extensions and content markers. The default limits are 4 MB per file and 20 MB per request. Configure them with `INDUSTRYEASE_MAX_DOCUMENT_BYTES` and `INDUSTRYEASE_MAX_CONTENT_LENGTH`. On resubmission, replacements reset verification and the response note and prior officer remarks remain available on the original application ID.
- `/notifications` and `/api/notifications` return only the signed-in recipient's notices. The same database transactions write notices and the corresponding assignment, submission, or review change.

Sample documents show simulated metadata and cannot satisfy approval. Use actual uploaded files for the review demonstration. Approvals and rejections are final. Synchronization happens when data is fetched again, such as after a save or page reload. There is no email, SMS, automatic content inspection, or full history of replaced file versions. Basic file-type checks are not malware scanning. Use this as a local academic prototype.

## Verification

```sh
python -B -m unittest discover -s tests -v
```

The test suite uses isolated databases and upload folders. See [the Phase 6A notes](docs/phase-6a.md) for the original field mapping and seed reconciliation.


See the [Phase 7A demonstration and viva guide](docs/phase-7a-demo.md) for the timed walkthrough and isolated demo setup.
