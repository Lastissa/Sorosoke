# SOROSOKE SEED GUIDE

Read [Agent.md](agent.md) and [DATA.md](DATA.md) first. Every rule there applies here, including: **never run `makemigrations` or `migrate`**, and ask before assuming.

This file holds the starting data the app needs: the Local Government Areas, the categories, the agency registry, the routing table and the demo reports. Real facts here come from sources. If a fact is not sourced, it is marked **UNVERIFIED** or left out. **Never invent an agency, a person or a contact detail.**

Research was done in December 2026. Vanguard, Punch, Guardian, The Nation and Channels could not be read by the research tool, and `kwarastate.gov.ng` did not load. Most sources are Premium Times. Honorable Updates was not checked. The owner should re-check names against official sources before the public demo.

---

## 1. HOW SEED DATA IS LOADED

* One management command, `python manage.py seed_data`, in the `agencies` app. It creates every record in this file with `get_or_create`, so running it twice never makes duplicates.
* A second command, `python manage.py seed_demo`, creates the demo reports in section 7. It only runs when `DEMO_MODE` is true.
* The agent writes the commands. **The owner runs them**, after the migrations have been run.
* Each command lists what it created and what it skipped.

---

## 2. STATES AND LOCAL GOVERNMENT AREAS

Source: Wikipedia, Kwara State (https://en.wikipedia.org/wiki/Kwara_State). Premium Times also counts 16 local government chairpersons. **VERIFIED for the count, reference source for the names.**

The location migration creates Nigeria's 36 states and the Federal Capital Territory,
and assigns the existing LGA records to Kwara. It seeds the 16 Kwara LGAs below.
Other states are available for reporting, but their LGAs must be imported from a
verified nationwide dataset or entered through Django admin before users can select
them. Do not treat the current Kwara-only LGA seed as a complete national dataset.

Asa, Baruten, Edu, Ekiti, Ifelodun, Ilorin East, Ilorin South, Ilorin West, Irepodun, Isin, Kaiama, Moro, Offa, Oke Ero, Oyun, Patigi.

---

## 3. CATEGORIES

Names and slugs follow DATA.md section 2.5.

The report-category migration creates these baseline rows idempotently. Additional
categories and edits remain administrator-managed.

| Name | Slug | Icon |
|---|---|---|
| Pothole and bad road | pothole-and-bad-road | road |
| Blocked drainage | blocked-drainage | droplet |
| Dump site | dump-site | trash |
| Street light | street-light | lightbulb |
| Flooding | flooding | waves |
| Other | other | grid |

---

## 4. AGENCY REGISTRY

Only agencies backed by a source are seeded. All start with `status = "listed"`.

| Name | Slug | "Handles" text for triage | Source | Status |
|---|---|---|---|---|
| Kwara State Ministry of Works | kwara-ministry-of-works | State roads, potholes and bridges on state roads. | Premium Times names the Commissioner for Works and reports 84 state road projects in six months (Oct 2025): https://www.premiumtimesng.com/news/more-news/831344-kwara-govt-says-it-delivered-84-road-projects-in-six-months.html | VERIFIED for roads |
| Kwara State Ministry of Environment | kwara-ministry-of-environment | Illegal dumping, refuse and dump sites, erosion and flood control works. | Premium Times, 2020 erosion and drainage project in Ilorin East: https://www.premiumtimesng.com/news/headlines/418645-sarakis-constituency-projects-flood-ravages-kwara-communities-despite-millions-spent-for-erosion-control.html . Court cases on illegal dumping (2024 to 2026) were seen as headlines only | VERIFIED for dumping and drainage works. Exact current name UNVERIFIED (may be "Ministry of Environment and Forestry") |
| Federal Ministry of Works and FERMA | federal-roads | Federal highways and major routes between towns. | Premium Times, federal projects in Kwara: https://www.premiumtimesng.com/news/more-news/828651-kwara-governor-abdulrazaq-flags-off-15km-ojoku-ilemona-road-as-fg-approves-oko-olowo-flyover.html . FERMA: https://ferma.gov.ng/ | VERIFIED that the agencies exist. No Kwara office found |
| Kwara Local Government Councils | kwara-local-governments | Township and inter-community roads and solar street lights. | Premium Times, LG chairmen on solar lights and roads: https://www.premiumtimesng.com/news/more-news/823630-lg-autonomy-yielding-dividends-of-democracy-in-kwara-local-government-chairmen.html | VERIFIED for roads and solar lights. Not sourced for drains |

Each agency also needs these fields (DATA.md section 2.2):

* `official_email`: **not found for any agency, so seed it as null.** The owner adds each one later in the Django admin, from an official source or a confirmed phone call. Never guess an address, because claim links and secure case links go only here and a wrong address would send case details to the wrong person. While it is null, no email is sent to that agency.
* `phone`: leave blank unless the owner supplies it.
* `supervising_office_name` and `supervising_office_email`: leave blank unless the owner supplies them. Blank means escalations go to the administrator.
* `areas`: empty (covers the whole state).

**Left out on purpose** (nothing sourced):

* A state street light agency, a Ministry of Energy, a Kwara urban development body and a Ministry of Water Resources.
* A flooding agency beyond the Ministry of Environment.

The "handles" text is not a database field. It lives in the `AGENCY_HANDLES` dictionary in `reports/triage.py` (see AI_TRIAGE.md section 3).

---

## 5. FALLBACK ROUTING TABLE (`CategoryAgencyMapping`)

| Category | Agency | States | LGAs |
|---|---|---|---|
| Pothole and bad road | Kwara State Ministry of Works | Kwara | all |
| Dump site | Kwara State Ministry of Environment | Kwara | all |
| Blocked drainage | Kwara State Ministry of Environment | Kwara. **Owner to confirm** | all |
| Street light | no row | no agency is sourced yet | no agency is sourced yet |
| Flooding | no row | no agency is sourced yet | no agency is sourced yet |
| Other | no row | needs a human | needs a human |

A report with no row stays `received`, is flagged for the administrator, and does not break anything (AI_TRIAGE.md section 7).

The Federal Ministry of Works and FERMA, and the Local Government Councils, have no row. Triage can pick them only through the AI suggestion or an administrator reassigning the case.

---

## 6. QUESTIONS THE AGENT MUST ASK THE OWNER BEFORE SEEDING

1. (Answered) Official emails are left null for now and added later in the admin.
2. Should "Blocked drainage" go to the Ministry of Environment or the Ministry of Works?
3. Local Government Councils are 16 separate bodies. Should they be one agency record (one email) or 16 records, one per area?
4. How should triage recognise the federal roads agency? DATA.md has no field for it. A fixed slug (`federal-roads`) in code is the simplest answer. Is that acceptable?
5. Should the agent re-check the names against the official Kwara State site and Vanguard or Honorable Updates once the owner can open them?

---

## 7. DEMO REPORTS

Demo reports make the dashboard look real. They are **not** real cases. They are used only when `DEMO_MODE` is true, and the public dashboard shows a "Demo data" banner (UI.md section 6.5).

* Use the three real photos in `img/sample_images/`: the pothole, the waste site and the street light photo.
* Use real Kwara place names from UI.md section 6.1 as landmarks (Taiwo Road in Ilorin, Offa, Omu-Aran, Lafiagi, Jebba).
* Create a demo citizen account and demo agency staff accounts. Their emails end in `@example.com` so no real address ever receives mail.
* Cover every status once (received to closed), so each timeline can be shown.
* Latitude and longitude are not invented here. The owner supplies a point for each demo report, or the demo reports are created without coordinates.
* Never show a demo report on the landing page "Recent fixed problems" list.
