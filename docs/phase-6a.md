# IndustryEase Phase 6A

The existing Flask pages still use their original frontend data. Phase 6A adds a shared SQLite schema, a reconciled demo seed, and Flask commands to run them. The SRS and UML files were unavailable in the checkout and at the inspected remote branch tips. The relationship design follows the class and relationship summary supplied in the Phase 6A brief.

## Local setup

With the project's Python environment activated and Flask installed, run:

```sh
python -m flask --app app init-db
python -m flask --app app seed-db
python -m flask --app app run
```

The default database is `instance/industryease.db`. Tests can override `app.config["DATABASE"]` with another path. Starting Flask and loading any of the four pages leaves the database alone. Run `init-db` to create missing tables and indexes. It is safe to repeat against this schema and is not a migration or reset command.

When demo accounts are missing, `seed-db` prompts twice for a local-only password of at least 12 characters. The password is not echoed and is hashed independently for each new account with Werkzeug. Choose a password you do not use elsewhere. No login is available in this phase. An explicit seed run fills missing demo IDs and preserves existing rows, including edited values and hashes. Reserve the seeded IDs for their intended demo records. A conflicting unique key or invalid relationship aborts the seed transaction. No generated database, upload, or local configuration belongs in Git.

Run the temporary-database tests with `python -B -m unittest discover -s tests -v`.

## Database and frontend mapping

| Table | Primary key and foreign keys | Current frontend fields and behavior | Demo rows |
| --- | --- | --- | ---: |
| `departments` | `department_id` | Admin department ID, name and description. Department names are unique without regard to case. | 3 |
| `users` | `user_id`; `department_id` → departments | Admin name, email, role, account status and officer department. Users share a table across roles. Phone and designation are nullable. Password hashes are only for future authentication. | 7 |
| `industries` | `industry_id`; `entrepreneur_id` → users | Admin `ownerId` and Officer industry details. Member 1's `industryName`, `industryType`, `industryLocation` and `registrationNumber` map to `industry_name`, `industry_type`, `location` and `registration_number`. | 4 |
| `approvals` | `approval_id`; `department_id` → departments | Admin category `id`, `name`, `description` and `departmentId`. Resolve the form's `approvalType` to this ID and check its `department` selection against the category's department. | 3 |
| `approval_required_documents` | `required_document_id`; `approval_id` → approvals | Splits the Admin document lists and Officer checklist into one record per required type. | 6 |
| `applications` | `application_id`; `entrepreneur_id` and nullable `assigned_officer_id` → users; `approval_id` → approvals; `(industry_id, entrepreneur_id)` → industries | Maps `entrepreneurId`, `industryId`, `categoryId`, `officerId`, `submitted`, `status`, `remarks` and `decided`. Derive department from the category. Adds `project_description` for `projectDescription` and `declaration_accepted` for the form's required declaration checkbox. | 10 |
| `documents` | `document_id`; `application_id` → applications; nullable `required_document_id` → approval checklist | Member 1's `documents` file input and Officer name, type, and verification metadata. The schema adds nullable `document_type` to retain the Officer examples. A null `file_path` indicates metadata without a file. | 6 |
| `compliance` | `compliance_id`; `industry_id` → industries | Admin industry ID, requirement, due date and description. | 3 |
| `government_schemes` | `scheme_id` | Admin scheme name, description, eligibility and benefits. No enrollment or payment model. | 2 |
| `notifications` | `notification_id`; `user_id` → users; nullable `application_id` → applications | Existing navigation is a placeholder. There is no notification history to import. | 0 |

SQLite enforces foreign keys on each Flask connection. It rejects duplicate email addresses without regard to ASCII case, invalid enum values, invalid submission and due dates, and application owners who do not own the selected industry. Application history has no cascading deletions. The seed also calls `validate_relationships()` before commit to reject non-entrepreneur industry owners, officers assigned outside their approval department, and documents tied to a checklist for another category. Future write services must call equivalent checks in the same transaction, including when editing linked users, categories, or requirements. Raw SQL with foreign keys enabled still does not enforce those three cross-table business rules on its own.

| Frontend label | Database value |
| --- | --- |
| Pending; Officer card “Pending Review” | `pending` |
| Under Review | `under_review` |
| Approved | `approved` |
| Rejected | `rejected` |
| Additional Info Required | `additional_info_required` |
| Not Verified / Verified / Invalid | `not_verified` / `verified` / `invalid` |
| Entrepreneur / Department Officer / Administrator | `entrepreneur` / `department_officer` / `administrator` |
| Active / Inactive | `active` / `inactive` |

Member 1's draft is the `industryEaseDraft` browser key and stores form text, no file contents or declaration. It represents an unsubmitted form, so there is no `draft` application status. The form uses browser-required fields, an accepted-file picker for PDF, DOC and DOCX, and a simulated submit. The declaration has an ID but no form field name yet. Member 1's “Pending Actions” card is a UI metric, not a separate status. New submissions should enter `pending`, then `under_review`, and may become `approved`, `rejected`, or `additional_info_required`. Valid entrepreneur resubmission will return the last state to `under_review`. Approvals and rejections are final. The database checks allowed values; future write services must enforce transitions, remarks, ownership, and checklist completion against the latest persisted state.

## Demo reconciliation and assumptions

- The shared seed includes `APP101`–`APP107` once each. Officer-only `APP106` and `APP107` are now part of that database set. Priya Nair (`USR005`, `DEP001`) retains the four Officer assignments. Arjun Patel (`USR006`) is assigned `APP102` as the known officer for `DEP002`. `APP103` and `APP105` remain unassigned because the samples have no officer for `DEP003`.
- Member 1's `APP001`–`APP003` have different IDs from the later samples. Their dates, categories, and statuses were preserved as separate records even where a date and category match a later record. The original dashboard has one unnamed entrepreneur and no industry or officer IDs for those rows. The seed links them to Ananya Rao's BluePeak Textiles as a single fictional owner and leaves their assignments unknown. The hardcoded dashboard totals are not extra seed records.
- The three seeded departments and three approval categories come from the linked Admin records. The form's additional department and category choices are display options without a reviewed mapping. In particular, “Municipal Department” is not assumed to be “Urban Development Department.” Resolve the options against approved reference data during Phase 6E.
- The Factory License checklist remains Registration certificate and Site layout. Six PDF metadata rows reproduce the Officer examples for `APP101`, `APP106`, and `APP107`. Existing simulated verification labels were retained. All file paths are null. Real decisions must validate actual uploaded files and must not treat seed metadata as file evidence.
- Unknown registration numbers, locations and types, declaration acceptance, project descriptions, and historical decision dates remain null. The only dated seed decision is the existing `APP107` approval. The database stores ISO dates and the UI can keep displaying “DD Mon YYYY.”
- From the shared seed, Admin queries return 7 users, 3 departments, 10 applications and 3 pending. Priya's queries return 4 assigned, 1 pending, 1 under review, 2 processed and 0 awaiting information. The existing pages still display their own independent prototype counts.

## Integration sequence

| Phase | Replace or connect | Key behavior to verify |
| --- | --- | --- |
| 6B — Authentication | Add login and logout to the existing Flask app. Derive identity and role from `users` and the session, with route and API permission checks. | Verify hashes, reject inactive accounts, enforce role and ownership on the server, and protect state-changing requests. Keep configuration secrets outside Git. |
| 6C — Administrator | Replace the in-memory `data` reads and `saveRecord`/`removeScheme` writes in `admin_dashboard.js`. Feed `refreshTables` and `renderDashboard` from shared results and preserve read-only monitoring. | Reject duplicate and inconsistent changes, preserve the current Administrator safeguards, and update related display names and statistics from SQLite. |
| 6D — Department Officer | Replace the local assignment query and `recordTransition`, `changeVerification`, and `saveReviewRemarks` in `officer_dashboard.js`. Refresh `refreshApplicationViews` after the server commits changes. | Scope reads and writes to the assigned officer and department. Recheck current state and required documents before decisions so stale or repeated requests cannot alter final records. |
| 6E — Entrepreneur | Connect `applicationForm` and the file-list handler in `application.js` to a submission endpoint. Resolve selections to IDs and connect the dashboard to owner-scoped application data. | Validate the declaration, required fields, file type and size on the server. Store files privately, use safe generated filenames, and authorize any file retrieval. Keep browser drafts local unless a server draft workflow is specified. |
| 6F — Notifications and synchronization | Record notifications with application updates and replace the notification placeholders with server-backed reads. Add resubmission and verify all roles against the same data. | Exercise submission, assignment, request, resubmission and final decision end to end. Notify the intended user only and keep review history consistent. |
