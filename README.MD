# SOROSOKE

<p style="color:#abdfef; font-weight:bold;background-color:#111111;padding:20px;text-align:center;">"Citizens should NOT have to guess who to tell, as SOROSOKE makes sure someone answers."</p>

*Sorosoke* is Yoruba for "speak up."

---



## 1. THE PROBLEM

Kwara State residents see potholes, blocked drainage, illegal dump sites and similar problems every day. They try to tell the right government agency, but:

* They often do not know which office to tell.
* They never know whether anyone acted.
* Agencies cannot respond quickly because citizen complaints are scattered, duplicated, and badly managed.

**SOROSOKE** is a platform that lets a citizen report a problem in under a minute, uses an AI agent to route it to the correct agency, and tracks it publicly until it is fixed and verified.

<span style="color:#aaffaa;background-color:black;">Citizens can write a report even while offline (for example on a road with bad mobile network). The report is stored on the phone and sent automatically once the internet returns.</span>

![bad road image](https://cdn.guardian.ng/wp-content/uploads/2023/05/Abuja-roads.jpg)

## 2. CORE FEATURES

* Citizen Reporting
* Intelligent Routing (AI agent)
* Agency Portal and Case Management
* Complaint Tracking
* Public Accountability Dashboard
* Offline Compatibility

![SOROSOKE platform](https://res.cloudinary.com/brop3jeq/image/upload/v1797554982/abureport/archive/tmbebdfkrr5plfkuvdd7.jpg)

---

## 3. OVERALL FLOW

```mermaid
flowchart TD
    A([Citizen Identifies a Community Problem])
    B[Citizen Submits a Report on SOROSOKE]
    C[Report Captured and Recorded]
    D[System Validates Report]
    E{Is the Report Valid?}
    F[Request Additional Information]
    G[Identify the Appropriate Government Agency]
    H[Forward Report to the Agency]
    I[Agency Receives and Reviews Report]
    J{Does the Agency Accept the Report?}
    K[Reassign or Escalate Report]
    L[Agency Takes Action on the Problem]
    M[Agency Updates Report Status]
    N[Citizen Receives Progress Notification via email or in-app]
    O{Has the Problem Been Resolved?}
    P[Agency Provides Resolution Evidence]
    Q[Citizen Verifies the Resolution]
    R{Is the Problem Actually Resolved?}
    S[Citizen Reports That the Issue Persists]
    T[Report Reopened for Further Action]
    U([Report Successfully Closed])

    A --> B --> C --> D --> E
    E -- No --> F --> B
    E -- Yes --> G --> H --> I --> J
    J -- No --> K --> G
    J -- Yes --> L --> M --> N --> O
    O -- No --> L
    O -- Yes --> P --> Q --> R
    R -- No --> S --> T --> L
    R -- Yes --> U
```

---

## 4. AI TRIAGE AGENT

When a report arrives, an AI agent reads it and decides what happens next.

**What the agent does:**

1. **Reads** the description and the photo (to tell a pothole from a flooded drain).
2. **Classifies** the category and the severity (low, medium, urgent, hazard).
3. **Picks the agency** from the agency registry using category and Local Government Area (LGA).
4. **Checks for duplicates** by looking for similar reports nearby and merging them into one case with a "reported by N people" count.
5. **Drafts a formal complaint** with summary, location, photo and severity.
6. **Delivers** it to the agency (portal alert plus email) and tells the citizen it was routed.
7. **Watches the clock:** if the agency does not respond in time(dealine to respond and aknowledge should be 48 hrs), it sends a reminder, then escalates to the supervising office.

**Safety rules for the agent:**

* **Confidence check:** if the agent is less than about 70 percent sure of the category or agency, it asks the citizen a clarifying question or sends the report to a human moderator. It never guesses.
* **Fallback routing:** a simple table (category to agency) must always work if the AI call fails or credits run out. The demo must never break because of the AI.
* **Language:** the agent should accept reports written in English, Yoruba, Pidgin or Hausa, and produce an English summary for the agency.

```mermaid
flowchart TD
    A([Report Received]) --> B[AI Agent Reads Text and Photo]
    B --> C[Classify Category and Severity]
    C --> D{Confidence High Enough?}
    D -- No --> E[Ask Citizen for Details or Send to Moderator]
    E --> B
    D -- Yes --> F[Check for Duplicate Reports Nearby]
    F --> G{Duplicate Found?}
    G -- Yes --> H[Merge Into Existing Case and Increase Report Count]
    G -- No --> I[Match Agency by Category and Local Government Area]
    H --> N
    I --> J[Draft Formal Complaint Summary]
    J --> K{Agency Has Claimed Account?}
    K -- Yes --> L[Push to Agency Portal Queue and Realtime Alert]
    K -- No --> M[Email Agency With Secure One-Case Link]
    L --> N[Notify Citizen: Report Routed]
    M --> N
    N --> O{Agency Responds Before Response Deadline?}
    O -- No --> P[Send Reminder, then Escalate to Higher Office]
    P --> O
    O -- Yes --> Q[Agency Accepts, Acts, Updates Status]
    Q --> R[Agency Uploads Resolution Evidence]
    R --> S[Citizen Verifies Fix]
    S --> T{Actually Fixed?}
    T -- No --> U[Reopen Case]
    U --> Q
    T -- Yes --> V([Case Closed and Published to Public Dashboard])
```

---

## 5. AGENCY ONBOARDING AND VERIFICATION

**Golden rule:** agencies are never self-created. The platform administrator(superuser only) creates every agency record from a verified list. This one rule stops fake agencies and duplicate accounts together.

### 5.1 How it works

1. **Agency registry first.** Before anyone logs in, the administrator creates each agency (Ministry of Works, Ministry of Environment, the waste management board, and so on) with the official name, official email address, phone number and the areas it covers. Information comes from official Kwara State sources or a phone call. For the hackathon, pre-load 5 to 6 agencies.
2. **Agencies claim, they do not sign up.** The agency clicks "Claim this agency." A one-time claim link is sent **only to the official email in the registry**. A scammer cannot receive it because they do not control that inbox.
3. **Manual check.** The administrator confirms by phone call or an uploaded official letter, then marks the agency **Verified**.
4. **One account per agency, enforced by the database.** Each agency has exactly one **head account**. A second head account for the same agency must be refused by the database. The head account can invite **staff members** under the same agency. Only the administrator can transfer the head role.
5. **Trust shown on screen.** Citizens see a "Verified Agency" badge on updates from verified accounts, and an "Updated via email link" label for the others.

### 5.2 Agency status levels

| Status | Meaning |
|---|---|
| Listed | Created by administrator, not yet claimed |
| Pending Check | Claimed, waiting for administrator approval |
| Verified | Full portal access, verified badge shown to citizens |
| Suspended | Access removed by administrator |

### 5.3 Email fallback with a secure one-case link (for agencies not yet onboarded)

This lets SOROSOKE start working before any government partnership exists.

1. A report is routed to an agency that has not claimed its account.
2. SOROSOKE emails the formal complaint to the agency's registry email address.
3. The email contains a link that opens **that one case only**. The link is unique, cannot be guessed, and expires after a set time.
4. The agency clicks it and can accept the case, update progress, or upload proof of the fix. No password is needed.
5. Every action is recorded with the time and the link used.
6. The email also says "Claim your agency account to see all your cases," which moves them toward full onboarding.

It is safe because the link only goes to the email address the administrator verified.

```mermaid
flowchart TD
    A([Administrator Creates Agency Record From Verified List]) --> B[Status: Listed]
    B --> C[Report Routed to This Agency]
    C --> D{Agency Has Claimed Account?}
    D -- Yes --> E[Send to Agency Portal Queue and Realtime Alert]
    D -- No --> F[Email Complaint With One-Case Secure Link to Official Registry Email]
    F --> G[Agency Opens Link, Accepts or Updates Case or Uploads Proof]
    G --> H[Action Recorded With Time and Link Used]
    H --> I[Email Invites Agency to Claim Full Account]
    I --> J[Agency Clicks Claim and Receives One-Time Claim Link at Registry Email]
    J --> K[Agency Submits Official Letter or Administrator Calls to Confirm]
    K --> L{Administrator Approves?}
    L -- No --> M[Status: Rejected or More Proof Requested]
    L -- Yes --> N[Status: Verified, Head Account Created]
    N --> O[Head Account Invites Staff Members]
    O --> E
```

### 5.4 Response deadline

A **response deadline** is the maximum time an agency has to react to a report (for example: acknowledge within 48 hours, resolve urgent hazards within 7 days).

* Acknowledge within a set time (**for the hackathon demo, set this to 1 minute**).
* Send a reminder at the halfway point.
* Escalate to the supervising office when the deadline is missed.

---

## 6. AGENCY PORTAL (MVP)

| Page | Purpose |
|---|---|
| Agency Login | Staff authentication, one agency per account |
| Case Queue | Incoming reports sorted by severity and age |
| Case Detail | Photo, map location, AI summary, history, report count |
| Update Status | Accept, In Progress, Resolved (with photo evidence), Reject and reassign |
| Notifications | Realtime alerts via Django Channels, plus email copy |
| Agency Scorecard | Response time, resolution rate, open cases |

## 7. NOTIFICATION CHANNELS

* **Citizen:** in-app and email on every status change.
* **Agency:** portal alert and email (secure one-case link for agencies that have not claimed an account).
* **Escalation:** reminder at the halfway point of the response deadline, escalation to the supervising office when it is missed.

---

## 8. TECHNOLOGY AND MVP SCOPE (priority to least)

<span style="color:#ff0;font-weight:bolder;background-color:black;">1. WEBSITE FIRST</span>
Django monolith + Alpine.js + HTMX + HTML + CSS + Django Channels, plus other needed tools for state, logic and responsiveness.

* Ajax requests
* Interactive single-page feel

While building the web pages, **leave space for an API layer** so a mobile app and other interfaces can be wrapped around it later.

<span style="color:#ff0;font-weight:bolder;background-color:black;">2. REST API</span>
Django REST Framework + JWT, with proper documentation, so other apps and interfaces can connect.

* Stateless authentication

<span style="color:#ff0;font-weight:bolder;background-color:black;">3. MOBILE APP</span>
For an even more seamless experience for citizens.

**Offline rule (web and mobile):** everything is stored on the device while offline. Data is only sent and updated once internet is back.

### 8.1 Hackathon cut (what to build first)

**Must build (the demo path):**

* Citizen report form (title, category, description, photo, location)
* AI triage: category, severity, agency, formal summary
* Fallback routing table (works without AI)
* Agency portal: case queue, case detail, status updates
* Realtime alert to the agency (Django Channels)
* Citizen tracking page with status timeline
* Email notification on status change
* Public dashboard of reports and resolution statistics

**Nice if time allows:**

* Duplicate merging with "reported by N people"
* Response deadline timer and escalation (demo with a 1-minute deadline)
* Secure one-case email link
* Agency claim and verification flow
* Offline report queue (service worker plus on-device storage)

**Skip and show as "what's next":**

* REST API with JWT, mobile app, reassign flow, WhatsApp or SMS reporting

---

## 9. DATA MODELS

* **Users:** User (citizen), AgencyHeadAccount (unique per agency), AgencyStaff
* **Agencies:** Agency (with status), Category, CategoryAgencyMapping (with Local Government Area), EscalationRule
* **Reports:** Report, ReportMedia, StatusUpdate, TriageResult (category, severity, confidence, ai_summary)
* **Delivery and trust:** SecureCaseLink (token, expiry, case, used_at), AgencyClaimRequest, Notification, ActionLog

---

## 10. USER INTERFACE PLAN

| S/N | PAGE NAME | PURPOSE |
|---|---|---|
| 1 | Landing Page | Detailed overview of what SOROSOKE is, with as much a "made for Nigeria" vibe as possible |
| 2 | Report Form | Fast problem submission with photo, location and offline support |
| 3 | Citizen Tracking | Status timeline of the citizen's reports |
| 4 | Agency Portal | Case queue, case detail, status update, scorecard |
| 5 | Secure Case Page | One-case page opened from an agency email link |
| 6 | Public Dashboard | Public reports, resolution statistics, agency performance |
| 7 | Administrator Panel | Create agencies, approve claims, suspend accounts |

---

## 11. RISKS AND OTHER AREAS TO HANDLE

**Important for the hackathon:**

1. **Fake and spam reports.** Limit reports per person per day and require email confirmation or a phone number.
2. **Privacy.** Photos can show faces, car number plates and homes. Add a notice and consider blurring faces. Mention the Nigeria Data Protection Act (2023) in the pitch.
3. **AI cost and failure.** Credits can run out or a call can fail. The fallback routing table must always work.
4. **Language.** Allow reports in Yoruba, Pidgin and Hausa, with AI translation.
5. **Demo data.** Seed realistic reports, agencies and photos from Ilorin so nothing looks empty.

**Good to mention as "what's next":**

6. **Political sensitivity.** Position the public scorecard as a partnership tool that helps agencies show their good work, not as a shaming tool.
7. **Reporting without data.** WhatsApp or SMS reporting for people with basic phones.
8. **Slow connections.** Compress photos before upload and record location while offline.
9. **Audit trail.** A permanent record of who changed what and when.
10. **Sustainability.** Who pays long term: government subscription, donor funding, or partnerships.
11. **Measuring success.** Average days to resolution and percentage of cases closed.

---

## 12. PITCH PLAN (3 to 5 minutes)

Slides are optional; confirm with the organizers. The live demo is the main event. Keep a backup deck of 5 to 6 slides.

1. **Problem (30 seconds):** a story, not a statistic. "There is a pothole on my road in Ilorin. I don't know which office to tell, and I never know if anyone acted."
2. **Who suffers:** citizens (no clarity, no feedback) and agencies (messy, unmanaged complaints).
3. **Solution (30 seconds):** "SOROSOKE lets Kwara residents report a problem in under a minute, routes it automatically to the right agency, and tracks it until it is fixed, even offline."
4. **Live demo (1.5 to 2 minutes):** two browser windows side by side. Citizen submits a pothole photo on the left. The agency dashboard lights up on the right with the AI-written summary. The agency marks it "In Progress" and the citizen's screen updates. Optionally show the secure email link and the public dashboard.
5. **Why it is different:** AI routing, agency verification, offline-first, public accountability.
6. **Impact and next steps:** faster response, transparency, mobile app and API, partnership with Kwara State agencies.
7. **Close:** "Citizens should not have to guess who to tell. SOROSOKE makes sure someone answers."

**Likely judging criteria:** problem clarity, working product, innovation, real-world impact, feasibility, presentation.

---

## 13. BUILD ORDER FOR THE AI AGENT

Give these to the agent one stage at a time. Run the app after every stage.

1. Project setup and models (users, agencies, categories, reports, status updates)
2. Citizen report submission flow
3. Fallback routing table (category and Local Government Area to agency)
4. AI triage (category, severity, agency, formal summary) with the confidence check
5. Agency portal: queue, case detail, status updates
6. Realtime agency alerts (Django Channels) and email notifications
7. Citizen tracking page with status timeline
8. Public dashboard
9. Seed data (agencies, reports, photos)
10. Stretch: duplicate merging, response deadline timer, secure one-case link, agency claim flow, offline queue
11. Final 60 to 90 minutes: freeze features, fix bugs, rehearse the demo

**Working rules for the agent:**

* Build the web monolith first, structured so an API can be added later.
* Make small changes, keep the app runnable at all times.
* Never let the AI step be the only path; the fallback routing must work.
* Agencies are only created by the administrator; enforce one head account per agency at database level.

---

# AGENT.MD INSTRUCTIONS

Access this file in [Agent.md](agent.md)