# SOROSOKE DATA GUIDE

Read [Agent.md](agent.md) first. Every rule there applies here, including: **never run `makemigrations` or `migrate`**. The agent writes the models. The owner runs the migration commands.

This file defines every database table, the allowed status changes, and the rules that must never break. Do not add tables, fields or statuses that are not listed here. If something seems missing, ask the owner.

---

## 1. GENERAL RULES

* **Custom auth. Do not use Django's built-in `User` model or its built-in sign-in pages.** Build our own `User` model (section 2.0), our own sign-in, sign-up, sign-out and email confirmation views and forms. Never import `django.contrib.auth.models.User` or use `django.contrib.auth.views` so the project can be more modern and satisfy modern need.
* Set `AUTH_USER_MODEL = "accounts.User"` in settings. In every other model, link to the user with `settings.AUTH_USER_MODEL`, never by importing the class directly. In this file, "User" always means this custom model.
* Keep `django.contrib.auth` in `INSTALLED_APPS`. Django's admin and permission system need it to run. We replace the model and the pages, not the app.
* A **citizen** is a `User` with no `AgencyStaff` row. An **agency staff member** is a `User` with exactly one `AgencyStaff` row. The platform administrator is a `User` with `is_superuser = True`.
* Web pages use Django sessions. A later API will use JWT, which does not change these tables.
* Every model has `created_at`. Add `updated_at` only where listed.
* Use `on_delete=PROTECT` for anything that has history (reports, agencies). Never cascade-delete reports.
* Keep field names in plain English, lowercase with underscores.
* Models live in these apps only: `accounts` (staff and claims), `agencies`, `reports`, `notifications`. Do not create other apps.
* Business rules live in one `services.py` per app (for example `reports/services.py`), not inside views or templates.

### 1.1 Commenting rules (mandatory for every model)

Every model must be clearly labelled, and every field must say what it holds.

1. **Label each model.** Directly under `class`, write a docstring in this shape: the model name in capitals on the first line, then one or two plain sentences saying what it stores, who creates it, and who may change it.
2. **Comment every field.** On the line directly above each field, write a comment saying what the field holds and why it exists. If `null`, `blank` or a default has a special meaning, say so in the same comment. Do not just repeat the field name ("the name field holds the name" is useless).
3. **Comment every choice list.** Each status or choice value gets a short comment saying what it means.
4. **Comment constraints and `Meta`.** Any `UniqueConstraint`, index, or ordering gets a comment saying which rule it enforces.
5. **Comment any method** with a one-line docstring saying what it does and when it is called.
6. Plain English, short sentences, no em dashes, no jargon the owner would need to look up.

Example of the required style:

```python
class Agency(models.Model):
    """
    AGENCY
    A government office that receives reports. Created only by the
    administrator, never by public sign-up.
    """

    # Choices for the verification stage of an agency.
    class Status(models.TextChoices):
        # Created by the administrator, nobody has claimed it yet.
        LISTED = "listed", "Listed"
        # Someone claimed it, waiting for the administrator to approve.
        PENDING_CHECK = "pending_check", "Pending check"
        # Approved. Full portal access and the verified badge.
        VERIFIED = "verified", "Verified"
        # Access removed by the administrator.
        SUSPENDED = "suspended", "Suspended"

    # Official name shown to citizens. Must be unique so there are no duplicate agencies.
    name = models.CharField(max_length=200, unique=True)

    # Where claim links and secure case links are sent. Only this address is trusted.
    # Null means not confirmed yet. Nothing is emailed to this agency until it is filled in.
    official_email = models.EmailField(null=True, blank=True)

    # Current verification stage. Starts as Listed.
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LISTED)
```

A model file that does not follow this is not finished.

These rules cover models. All other code (views, services, helpers, settings, templates, CSS and JavaScript) must also be properly commented. See Agent.md.

---

## 2. TABLES

### 2.0 User (app: accounts), custom auth model

Built with `AbstractBaseUser` and `PermissionsMixin`, plus a custom manager. Email is the login name. There is no username field.

| Field | Type | Notes |
|---|---|---|
| email | email, unique | Login name. The manager stores it in lowercase |
| full_name | text | Shown to agencies on a case. Never shown on public pages |
| password | text | Provided by `AbstractBaseUser`. Stored hashed using Django's password hashers |
| email_verified | true or false | Default false. Set to true after the person opens the confirmation link |
| is_active | true or false | Default true. False blocks sign-in |
| is_staff | true or false | Allows entry to Django admin. Only the administrator has it |
| is_superuser | true or false | Provided by `PermissionsMixin`. Marks the platform administrator |
| created_at | date and time | When the account was made |
| last_login | date and time, null | Provided by `AbstractBaseUser` |

Settings for this model: `USERNAME_FIELD = "email"`, `REQUIRED_FIELDS = ["full_name"]`.

**Manager** (`UserManager`): must have `create_user(email, full_name, password)` and `create_superuser(email, full_name, password)`. Both lowercase the email and hash the password with `set_password`. Never save a raw password.

**Our own pages and forms (not Django's built-in ones):**

* Sign up form: email, full name, password, password again. Checks the email is not used.
* Sign in form: email and password. Uses `authenticate` with our model and starts a session. A wrong email or password shows the same message in both cases ("Email or password is not correct") so it does not reveal which one failed.
* Sign out: a POST request that ends the session.
* Email confirmation: a signed link only. Build it with `django.core.signing` (signed, expires in 24 hours). No extra table. Opening it sets `email_verified = True`. There is no OTP code and no code entry screen.
* Page templates and layout follow UI.md section 6.6.

**Admin:** because the model is custom, write a small custom admin class for it (list by email, full name, active, verified). Do not rely on Django's default `UserAdmin`.

### 2.1 State and LocalGovernmentArea (app: agencies)

`State` stores Nigeria's 36 states and the Federal Capital Territory. State records
are created by the location migration. Local Government Areas are maintained in
Django admin; the initial Kwara list is seeded, and additional states' LGAs must be
added from a verified dataset before they can be selected.

| Field | Type | Notes |
|---|---|---|
| State.name | text, unique | Nigerian state or Federal Capital Territory |
| LocalGovernmentArea.name | text | LGA name |
| LocalGovernmentArea.state | foreign key to State | Required; LGA names are unique within a state |

### 2.2 Agency (app: agencies)

| Field | Type | Notes |
|---|---|---|
| name | text, unique | Official name |
| slug | slug, unique | For links |
| official_email | email, null, blank | The only address that receives claim links and secure case links. Null until the owner confirms one. While null, no claim link or secure case link is created or sent for this agency |
| phone | text, blank | Shown as a `tel:` link |
| status | choice | `listed`, `pending_check`, `verified`, `suspended` (default `listed`) |
| areas | many-to-many to LocalGovernmentArea | Optional explicit service-area list |
| supervising_office_name | text, blank | Example: Office of the Commissioner |
| supervising_office_email | email, blank | Where escalations go. If blank, escalations go to the administrator |
| updated_at | date and time | |

Created only by the administrator (Django admin). No public sign-up creates an agency.

### 2.3 AgencyStaff (app: accounts)

| Field | Type | Notes |
|---|---|---|
| user | one-to-one to User | A person belongs to at most one agency |
| agency | foreign key to Agency | |
| role | choice | `head` or `staff` |

**Database rule:** a unique constraint on `agency` where `role = 'head'`. An agency can never have two head accounts. Use `UniqueConstraint(fields=["agency"], condition=Q(role="head"))`.

Only the head may invite staff. Only the administrator may change who the head is.

### 2.4 AgencyClaimRequest (app: accounts)

| Field | Type | Notes |
|---|---|---|
| agency | foreign key to Agency | |
| entered_email | email | What the person typed on the claim page |
| token_hash | text | Hash of the one-time claim link token. Never store the raw token |
| expires_at | date and time | 24 hours after creation |
| used_at | date and time, null | |
| status | choice | `sent`, `awaiting_review`, `approved`, `rejected` |
| reviewed_by | foreign key to User, null | The administrator |
| review_note | text, blank | |

A claim link is sent **only to `Agency.official_email`**, never to `entered_email`. If `entered_email` does not match, show the same neutral message ("If this matches our record, a link was sent") so the page does not reveal which emails are valid.

### 2.5 Category (app: reports)

| Field | Type | Notes |
|---|---|---|
| name | text, unique | Example: Pothole and bad road |
| slug | slug, unique | |
| icon | text | Name of the icon in the sprite |

Starting list: Pothole and bad road, Blocked drainage, Dump site, Street light, Flooding, Other.

### 2.6 CategoryAgencyMapping (app: reports)

This is the **fallback routing table**. It must always work without the AI.

| Field | Type | Notes |
|---|---|---|
| category | foreign key to Category | |
| agency | foreign key to Agency | |
| states | many-to-many to State | Every selected state means coverage across that whole state |
| areas | many-to-many to LocalGovernmentArea | Adds specific LGAs, including LGAs outside selected states |

There is one mapping row per category and agency. Multiple states and LGAs can be
selected on that row; selecting no locations means nationwide coverage. Multiple
agencies may still handle the same category. Lookup priority is LGA, then state,
then nationwide, checking a category and its parent categories.

### 2.7 Report (app: reports)

| Field | Type | Notes |
|---|---|---|
| client_id | UUID, unique | Created on the phone. Sending the same report twice (bad network retry) must never create two rows. Use it with `get_or_create` |
| reporter | foreign key to User | |
| category | foreign key to Category, null | Citizen's choice, may be fixed by triage |
| description | text, blank | Any language |
| landmark | text, blank | "Nearby street or landmark" |
| latitude | decimal, null | |
| longitude | decimal, null | |
| state | foreign key to State, null | Selected state; nullable for historical reports |
| area | foreign key to LocalGovernmentArea, null | |
| agency | foreign key to Agency, null | Set when routed |
| status | choice | See section 3 |
| severity | choice, null | `low`, `medium`, `urgent`, `hazard` |
| merged_into | foreign key to Report (itself), null | Set when this report is a duplicate of another |
| captured_at | date and time | When the citizen made it on their phone (may be earlier than `created_at` if offline) |
| response_due_at | date and time, null | Set when routed |
| reminder_sent_at | date and time, null | |
| escalated_at | date and time, null | |
| closed_at | date and time, null | |
| updated_at | date and time | |

"Reported by N people" is calculated: `1 + number of reports whose merged_into is this report`. Do not store it.

### 2.8 ReportMedia (app: reports)

| Field | Type | Notes |
|---|---|---|
| report | foreign key to Report | |
| image | image file | Already compressed in the browser (about 300 kilobytes) |
| kind | choice | `report` (from citizen) or `evidence` (from agency) or `recheck` (citizen says still not fixed) |
| uploaded_by | foreign key to User, null | Null when uploaded through a secure link |

### 2.9 StatusUpdate (app: reports)

One row for every change. This is the timeline and the audit record.

| Field | Type | Notes |
|---|---|---|
| report | foreign key to Report | |
| status | choice | The new status |
| note | text, blank | |
| actor | foreign key to User, null | Null for system actions and secure link actions |
| via_secure_link | foreign key to SecureCaseLink, null | Set when an agency acted without an account |
| created_at | date and time | |

Status updates are never edited or deleted.

### 2.10 TriageResult (app: reports)

| Field | Type | Notes |
|---|---|---|
| report | one-to-one to Report | |
| category | foreign key to Category, null | |
| severity | choice, null | |
| agency | foreign key to Agency, null | |
| confidence | decimal 0 to 1, null | Null when source is `fallback` |
| summary | text | The formal complaint text sent to the agency, written in English |
| source | choice | `ai` or `fallback` |
| failure_note | text, blank | Why the fallback was used |

Details of how triage runs go in AI_TRIAGE.md, not here.

### 2.11 SecureCaseLink (app: reports)

| Field | Type | Notes |
|---|---|---|
| report | foreign key to Report | The one case this link opens |
| agency | foreign key to Agency | |
| token_hash | text, unique | Hash only. The raw token exists only inside the email |
| expires_at | date and time | 7 days after creation |
| use_count | whole number | Starts at 0 |
| last_used_at | date and time, null | |

A link opens one report only. A link for report A can never read or change report B. An expired link shows the "expired" message from UI.md section 6.11.

### 2.12 Notification (app: notifications)

| Field | Type | Notes |
|---|---|---|
| user | foreign key to User, null | A citizen or a staff member |
| agency | foreign key to Agency, null | For agency-wide alerts |
| report | foreign key to Report | |
| kind | choice | `routed`, `status_changed`, `reminder`, `escalated`, `reopened`, `needs_details` |
| message | text | Plain sentence following the writing rules in UI.md |
| read_at | date and time, null | |

Exactly one of `user` or `agency` must be filled.

### 2.13 ActionLog (app: accounts)

| Field | Type | Notes |
|---|---|---|
| actor | foreign key to User, null | |
| action | text | Short code, for example `agency_approved`, `head_transferred`, `secure_link_used` |
| report | foreign key to Report, null | |
| agency | foreign key to Agency, null | |
| detail | text, blank | |

Written for administrator actions, claim approvals, head changes and every secure link use. Never edited or deleted.

---

## 3. REPORT STATUSES AND ALLOWED CHANGES

Statuses stored on `Report.status`:

| Status | Meaning | Label shown to people |
|---|---|---|
| `received` | Saved on the server, triage not finished | Received |
| `needs_details` | Triage needs more information from the citizen | Received (with a note asking for details) |
| `routed` | Sent to an agency | Sent to agency |
| `accepted` | Agency accepted it | Accepted |
| `in_progress` | Agency is working on it | In progress |
| `resolved` | Agency says it is fixed and uploaded evidence | Fixed (citizen is asked to confirm) |
| `reopened` | Citizen says it is still there | Still there |
| `rejected` | Agency declined it | Not accepted |
| `closed` | Citizen confirmed the fix | Fixed |

"Waiting to send" is not stored in the database. It exists only on the phone before the report reaches the server.

### Allowed changes (anything not listed is refused)

| From | To | Who may do it |
|---|---|---|
| received | routed, needs_details | System (triage) |
| needs_details | received | Citizen (after adding details) |
| routed | accepted, rejected | Agency |
| rejected | routed | System or administrator (reassign to another agency) |
| accepted | in_progress, rejected | Agency |
| in_progress | resolved | Agency (evidence photo required) |
| resolved | closed | Citizen who reported it |
| resolved | reopened | Citizen who reported it |
| reopened | in_progress | Agency |

Put this table in code as one dictionary in `reports/services.py`. One function, `change_status(report, new_status, actor, note, secure_link=None, message="")`, checks the table, writes the `StatusUpdate` row, updates the report, and creates notifications. **No other code may set `Report.status` directly.**

Notification rules for `change_status`:

* It is the **only** code that notifies the citizen about a status change. Other code (for example triage) passes `message` to replace the default sentence. This way the citizen gets one notice per change, not two.
* It also notifies every citizen whose report was merged into this one (see `merged_into` in 2.7), with a notice that points to their own report.
* Agency alerts for a new case are created by the code that routes the report.

**Merged reports:** a report with `merged_into` set keeps its own status (`received`) and is hidden from agency queues and dashboard totals. Its page shows the main report's status and timeline as read-only. Only the citizen who sent the main report may close or reopen it.

---

## 4. RULES THAT MUST NEVER BREAK

1. An agency has at most one head account (database constraint in 2.3).
2. A user belongs to at most one agency.
3. Agencies are created only by the administrator.
4. Claim links and secure case links go only to `Agency.official_email`. If it is null, nothing is sent. The report is still routed, it appears in the administrator's "needs a human" list, and the citizen sees no difference.
5. Raw tokens are never stored. Only hashes. Tokens are long random strings.
6. A secure case link works for one report only and expires after 7 days. Every use writes an `ActionLog` row and raises `use_count`.
7. Only the citizen who reported may close or reopen their report.
8. An agency may act only on reports where `Report.agency` is their agency.
9. Resolving needs at least one `evidence` photo.
10. Sending the same `client_id` twice returns the existing report. It never creates a duplicate.
11. Reports are never deleted. Status updates and action logs are never edited.
12. A citizen may create at most 5 reports per day (setting `REPORTS_PER_DAY_LIMIT`).
13. Reports from an unverified email are not routed until the email is confirmed.
14. The public dashboard and public report pages show no email address, phone number, or full name of any citizen.
15. A suspended agency cannot log in or use secure links. Its open reports go back to `routed` and are flagged for the administrator.

---

## 5. SETTINGS THE CODE READS

Put these in Django settings so they can be changed without editing code:

| Setting | Default | Demo value |
|---|---|---|
| `REPORTS_PER_DAY_LIMIT` | 5 | 5 |
| `DEFAULT_RESPONSE_DEADLINE_HOURS` | 48 | Fixed in `settings.py` for every agency. Used when `DEMO_MODE = False`. There is no per-agency deadline |
| `DEMO_RESPONSE_DEADLINE_MINUTES` | 1 | Used instead of the 48 hours when `DEMO_MODE = True` |
| `DEMO_MODE` | Same as `DEBUG` | On when `DJANGO_DEBUG` is on, off in production |
| `SECURE_LINK_LIFETIME_DAYS` | 7 | 7 |
| `CLAIM_LINK_LIFETIME_HOURS` | 24 | 24 |
| `TRIAGE_CONFIDENCE_THRESHOLD` | 0.70 | 0.70 |
| `DUPLICATE_RADIUS_METRES` | 50 | 50 |

Duplicate check: same category, within `DUPLICATE_RADIUS_METRES`, and the other report is not `closed` or `rejected`. Use a simple distance formula in plain Python. Do not add a geographic database extension.

---

## 6. ADMINISTRATOR (DJANGO ADMIN) REGISTRATION

Register these and nothing else: User (with the custom admin class from section 2.0), Agency, AgencyStaff, AgencyClaimRequest, State, LocalGovernmentArea, Category, CategoryAgencyMapping, Report (read mostly), StatusUpdate (read only), TriageResult (read only), ActionLog (read only).

* Agency list shows name, status, official email. Add admin actions: "Mark as verified", "Suspend".
* Approving a claim in admin creates the head `AgencyStaff` row and sets the agency to `verified`.
* Notification, SecureCaseLink and ReportMedia are not registered.

---

## 7. WHAT IS NOT BUILT

* No separate escalation rules table. Escalation uses the deadline from settings (section 5) and `Agency.supervising_office_email`.
* No OTP codes. Email confirmation uses a signed link only.
* No separate citizen profile table. Add one only if the owner asks.
* No password reset, social login, two-factor sign-in or phone sign-in. Add them only if the owner asks.
* No tags, comments, ratings, votes or follower tables.
* No geographic extension, no search engine, no caching layer.

---

## 8. HOW THE AGENT SHOULD USE THIS FILE

0. **Before writing anything, ask the owner:** "Have any migrations already been run on this project?" Changing `AUTH_USER_MODEL` after migrations exist breaks the database. If migrations were already run with Django's built-in user, stop and tell the owner that the database and migration files must be reset first. Do not reset them yourself.
1. Create the `accounts` app and the custom `User` model and manager first, and set `AUTH_USER_MODEL`, before any other model.
2. Write the remaining models exactly as listed, with the names above, following the commenting rules in section 1.1.
3. Write `change_status` and the allowed-changes dictionary before any view uses statuses.
4. Tell the owner which migration commands to run. Do not run them.
5. After the owner confirms migrations ran, add the admin registrations from section 6.
6. Build the sign up, sign in, sign out and email confirmation pages from section 2.0.
7. Real agency names, supervising offices and demo reports come from SEED.md, not from the agent's imagination.