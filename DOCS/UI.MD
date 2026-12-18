# SOROSOKE UI GUIDE

Read [Agent.md](agent.md) first. Every rule in Agent.md applies here. If this file and Agent.md ever disagree, Agent.md wins.

This file controls how the web interface looks, behaves and how far it is allowed to grow. Do not add anything that is not written here. If something is missing, ask me before building it and if you have suggestion, ask and make sure i give permissionbefore going ahead to implement.

---

## 1. SCOPE LOCK

### 1.1 Pages that may be built

| No | Page | Who uses it |
|---|---|---|
| 1 | Landing page | Everyone |
| 2 | Report a problem | Citizen |
| 3 | My reports (list) | Citizen |
| 4 | Report detail with status timeline | Citizen, public |
| 5 | Public dashboard | Everyone |
| 6 | Sign in and sign up | Citizen, agency staff |
| 7 | Agency case queue | Agency staff |
| 8 | Agency case detail and status update | Agency staff |
| 9 | Agency alerts | Agency staff |
| 10 | Agency scorecard | Agency staff |
| 11 | Secure one-case page (opened from an email link, no password) | Agency not yet onboarded |
| 12 | Agency claim page | Agency not yet onboarded |

The administrator uses the built-in Django admin. Change its title to SOROSOKE and nothing else. Do not build a custom administrator interface.

### 1.2 Things that are out of scope

Do not build any of these, even as a small extra:

* Dark mode, theme switcher, or colour settings
* Interface language switcher (the interface is in English; citizens may still type their report in any language)
* Comments, likes, shares, followers, badges, points or leaderboards
* Chat or messaging between citizen and agency
* Push notifications
* Embedded map tiles or map libraries (use a text address plus an "Open in Maps" link)
* Chart libraries (use plain numbers and simple CSS bars)
* Carousels, sliders, tabs inside tabs, mega menus
* Onboarding tours, welcome popups, cookie banners with animation
* Animated counters, typing effects, parallax, cursor effects

### 1.3 Questions the agent must ask the owner before building

Ask these in one message at the start. Do not guess the answers.

1. Does a citizen need an account to report, or can they report with only an email address? ANS = <span style="color:yellow">YES, A SIMPLE EMAIL AND PASSWORD (EMAIL NEEDS ONE TIME VERIFICATION USING A SIGNED LINK SENT TO THE EMAIL. NO OTP CODE) </span>

2. Plain CSS written by hand, or is a CSS framework allowed? = <span style="color:yellow">CSS FRAMEWOTK IS ALLOWED + WRITTEN BY HAND WHERE APPLICABLE</span>
3. Are there real photos of Kwara roads and drainage that can be used on the landing page? If not, the landing page uses no photo. = <span style="color:yellow">YES THERE ARE, CEHCK THE img/sample_images/</span>
4. Is the colour palette in section 3 approved, or is there a brand colour already chosen? = <span style="color:yellow">APPORVED</span>
5. Is the font in section 3 approved? = APPROVED
6. On wide screens (laptop), should the citizen app stay as a centred narrow column, or open up to a wider layout? = <span style="color:yellow">KEEP IT AS A CENTERED NARROW COLUMN </span>

---

## 2. DESIGN DIRECTION

* Friendly, calm and clear. A person standing on a bad road, in sunlight, on a cheap phone, must be able to use it with one hand.
* Warm and local, not corporate and not startup-generic. It should look like it belongs in Kwara.
* Square and sturdy shapes. Strong text contrast. Few colours.
* One main action on every screen.
* Every screen must work on a slow connection and with no connection.

---

## 3. DESIGN TOKENS

Define these once in `static/css/tokens.css` as CSS variables. Never type a raw colour, size or radius anywhere else.

### 3.1 Colour

| Variable | Value | Use |
|---|---|---|
| `--ink` | `#1B2A22` | Main text |
| `--ink-soft` | `#4A5A51` | Secondary text |
| `--paper` | `#FAF7F0` | Page background (warm off-white) |
| `--surface` | `#FFFFFF` | Cards, sheets, inputs |
| `--line` | `#DDD7C8` | Borders and dividers |
| `--green` | `#0B6B3A` | Primary actions, links, resolved |
| `--green-tint` | `#E6F2EA` | Green label background |
| `--amber-text` | `#8A5200` | In progress text |
| `--amber-tint` | `#FFF1D6` | In progress background |
| `--red` | `#B3261E` | Errors, rejected, reopened |
| `--red-tint` | `#FBE4E1` | Error background |
| `--blue` | `#2F5D7C` | Received and routed text |
| `--blue-tint` | `#E3EEF5` | Received and routed background |

Rules:

* No purple. No gradients anywhere.
* Green is for the main action and for "resolved". Do not use it for decoration.
* Never use colour alone to show status. Every status also has a text label and an icon.
* Body text on any background must pass a contrast ratio of 4.5 to 1.

### 3.2 Type

* One font family for the whole product: **Figtree**, self-hosted as a variable font in woff2 format, Latin subset only, preloaded. Fallback stack: `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`.
* Base size 16 pixels. Never smaller on any input (smaller sizes make phones zoom into the page).
* Scale: 14 (small notes only), 16 (body), 18 (lead text), 22 (section title), 28 (page title), 36 (landing hero, wide screens only).
* Line height 1.5 for body, 1.2 for titles.
* Left aligned. No centred paragraphs. No all-capital paragraphs.

### 3.3 Space and shape

* Spacing steps: 4, 8, 12, 16, 24, 32, 48. Use nothing else.
* Radius: `--radius: 4px` for buttons, inputs and cards. Nothing above 6px. No fully rounded buttons. No circles except the account avatar.
* Borders over shadows. Cards are white with a 1px `--line` border. Allow at most one soft shadow, only on the bottom sheet.
* Page side padding: 16px on phones, 24px from 768px up.

### 3.4 Starter variables

```css
:root {
  --ink: #1B2A22;
  --ink-soft: #4A5A51;
  --paper: #FAF7F0;
  --surface: #FFFFFF;
  --line: #DDD7C8;
  --green: #0B6B3A;
  --green-tint: #E6F2EA;
  --amber-text: #8A5200;
  --amber-tint: #FFF1D6;
  --red: #B3261E;
  --red-tint: #FBE4E1;
  --blue: #2F5D7C;
  --blue-tint: #E3EEF5;
  --radius: 4px;
  --tap: 48px;
  --nav-height: 64px;
  --font: "Figtree", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
}
```

---

## 4. SHAPES AND COMPONENTS

Only these components may exist. Build each one once in `static/css/components.css` and reuse it.

### 4.1 Button

* Rectangle with `--radius`. Minimum height 48px, minimum width 48px.
* Three kinds: **primary** (green fill, white text), **secondary** (white fill, green text, 1px green border), **danger** (red text, 1px red border, used for reject and cancel only).
* On phones, buttons in forms are full width.
* One primary button per screen.
* Pressed state: darker fill for 150 milliseconds. No hover lift, no glow, no shine.
* Labels are verbs: "Report a problem", "Send report", "Accept case". Never "Submit" or "Click here".

### 4.2 Status label (parallelogram)

Labels use a slanted shape, not a rounded one.

```css
.label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 16px;
  font-size: 14px;
  font-weight: 600;
  clip-path: polygon(8px 0, 100% 0, calc(100% - 8px) 100%, 0 100%);
}
```

Always include an icon and a text word inside it.

### 4.3 Card

White, 1px border, `--radius`, 16px padding. Tapping the whole card opens the item. No nested cards.

### 4.4 Form field

Label above the field, always visible (no placeholder-only labels). Field height 48px minimum. Error text sits directly under the field in red with an icon. Use the correct input type: `email`, `tel`, `file` with `accept="image/*"` and `capture="environment"` for the camera.

### 4.5 Bottom sheet

Used for confirmations and small choices. Rises from the bottom, covers at most 70 percent of the screen height, has a visible Close button and closes when the dimmed area is tapped. No full-screen popups, ever.

### 4.6 Banner

A single line strip under the top bar. Used for offline status and for the "one-case link" notice. Maximum one banner visible at a time.

### 4.7 Timeline

A vertical list. Each entry has: status label, who made the update, time, optional note, optional photo. The agency name shows "Verified Agency" or "Updated via email link".

### 4.8 Empty state

A short plain sentence and one button. No illustration. Example: "You have not reported anything yet." with the button "Report a problem".

### 4.9 Skeleton

A grey block with the same height as the content it stands in for. Used while a list loads. No shimmer animation.

---

## 5. APP SHELL AND NAVIGATION

The web interface must feel like a phone app.

### 5.1 Layout

```
+----------------------------------+
| Top bar: SOROSOKE     [account]  |
| (banner when offline)            |
+----------------------------------+
|                                  |
|  Page content (scrolls)          |
|                                  |
+----------------------------------+
| (sticky action bar, forms only)  |
+----------------------------------+
| Bottom navigation (4 items)      |
+----------------------------------+
```

* **Top bar:** text wordmark "SOROSOKE" on the left (no logo graphic), account icon on the right, a back arrow on inner pages. Height 56px.
* **Bottom navigation:** fixed, 64px high plus the phone's bottom safe area. Four items, each with an icon above a text label. The active item is green with a 3px green line on top. Each item is at least 48px wide and fills the full height as its tap area.
* **Sticky action bar:** on form pages, the primary button sits in a bar fixed just above the bottom navigation, so the thumb reaches it without scrolling.
* When the keyboard opens, hide the bottom navigation so it does not cover the field being typed in.
* Content gets bottom padding equal to the bottom navigation height so nothing hides behind it.

### 5.2 Citizen navigation

| Item | Goes to | Icon |
|---|---|---|
| Home | Landing page (when signed in, shows recent activity) | home |
| Report | Report a problem | plus-square |
| My reports | My reports list | list |
| Public | Public dashboard | bar-chart |

The Report item is the same size as the others but has a green filled icon block so it stands out.

### 5.3 Agency navigation

| Item | Goes to | Icon |
|---|---|---|
| Cases | Case queue | inbox |
| Alerts | Alerts list, with a number badge for unread | bell |
| Scorecard | Agency scorecard | bar-chart |
| Account | Staff and account details | user |

### 5.4 Wider screens

* **Landing page and public dashboard:** use the full width with a maximum content width of 960px, centred. The bottom navigation turns into a normal top navigation row from 768px up.
* **Citizen pages:** content stays in a single centred column, maximum 560px wide, on a `--paper` background. The bottom navigation stays at the bottom, inside the column width, so the experience matches a phone.
* **Agency portal:** from 768px up, the bottom navigation moves to a left side rail, and the case queue shows the list on the left and the case detail on the right.
* Never show a horizontal scroll bar at any width. Tables become stacked cards on phones.

---

## 6. PAGE SPECIFICATIONS

For every page: it must have a loading state, an empty state, an error state and an offline state where relevant.

### 6.1 Landing page

Purpose: say what SOROSOKE does in plain words, then get the person to report.

Content, in this order:

1. **Hero.** Headline states the real job: "Report a bad road, blocked drain or dump site. We send it to the right office and keep checking until it is fixed." Two buttons: "Report a problem" (primary) and "See reported problems" (secondary). No eyebrow text above the headline.
2. **How it works.** Three numbered steps: Report it with a photo. We send it to the right agency. You follow it until it is fixed.
3. **What you can report.** The categories as a simple grid of cards with an icon and a name: Pothole and bad road, Blocked drainage, Dump site, Street light, Flooding, Other.
4. **Works with poor network.** One short paragraph and one small icon: write your report offline, and it sends when the network returns.
5. **Recent fixed problems.** Show the latest resolved cases from the real database. If there are none, hide the whole section. Never fill it with made-up cases.
6. **For agencies.** One short block with a button "Claim your agency page".
7. **Footer.** Contact email, a link to the public dashboard, and a link to the agency claim page. No social media icons unless real accounts exist.

"Made for Nigeria" feel, kept light:

* A thin three-band stripe (green, white, green) as the top edge of the footer, nothing more.
* One low-contrast geometric pattern, inspired by traditional textile patterns, drawn as a small inline SVG, used behind the hero only. It must stay under 2 kilobytes.
* Real Kwara place names in examples and placeholders (Ilorin, Offa, Omu-Aran, Lafiagi, Jebba, Taiwo Road).
* A single line explaining that "Sorosoke" is Yoruba for "speak up".
* Do not use the national flag as decoration, a map outline, or a stock photo of Lagos.

### 6.2 Report a problem

Purpose: let a person report in under one minute, with one hand, possibly offline.

Single screen, in this order:

1. **Photo.** Large button "Take or choose a photo". Shows a preview after choosing. Compress the image in the browser to about 300 kilobytes before saving or sending.
2. **Location.** Button "Use my location". Fills in coordinates automatically and shows a text field "Nearby street or landmark" that the person may edit. Coordinates must be captured even with no network.
3. **What is the problem.** A select with the category list, default "Not sure". The AI agent fixes the category after submission if needed.
4. **Details (optional).** A text area, any language, with the note "You can write in English, Yoruba, Pidgin or Hausa."
5. **Contact.** Email address. Prefilled when signed in.
6. **Send report.** Primary button in the sticky action bar.

After sending: a confirmation screen with the report number, a plain sentence about what happens next, and buttons "View this report" and "Report another".

If offline: the button still works. It saves the report on the phone and shows "Saved on this phone. It will send when the network returns."

### 6.3 My reports

A list of the person's reports, newest first. Each card shows: first photo thumbnail (fixed square size), category, nearby landmark, status label, and time. Reports waiting to send show the "Waiting to send" label. Filter with one select: All, Open, Fixed.

### 6.4 Report detail

Top: photo, category, landmark, "Open in Maps" link, status label, "Reported by N people" when merged.
Then: the timeline.
Bottom area, only when the agency has marked it resolved: two buttons, "Yes, it is fixed" (primary) and "No, it is still there" (secondary). The second one opens a bottom sheet asking for an optional photo and note.

### 6.5 Public dashboard

Real numbers only, read from the database:

* Total reports, open, resolved
* Average days to resolve (hidden until at least one report is resolved)
* Table of agencies: open cases, resolved cases, average days to first response
* Filters: category and Local Government Area, as two selects
* Latest reports list, same card as section 4.3

Simple horizontal bars made with CSS widths are allowed. If the database has no reports, show the empty state, not zeros dressed up as a chart.

During demos with seeded data, show a small banner "Demo data" at the top of this page.

### 6.6 Sign in and sign up

One page, two simple forms, email and password. A visible "Show password" toggle. No social login. No marketing text beside the form.

### 6.7 Agency case queue

A list sorted by severity then age. Each row: severity label, category, nearby landmark, "Reported by N people", age ("3 hours ago"), status label. A new case arriving in real time refreshes the list and adds a number to the Alerts item. Do not show a popup.

### 6.8 Agency case detail

Photo, map link, AI summary (labelled "Summary written by SOROSOKE"), full timeline, and the update area: a select for status (Accept, In progress, Resolved, Reject), a note field, a photo field (required when choosing Resolved), and a primary button "Save update". Reject opens a bottom sheet asking for a reason.

### 6.9 Agency alerts

A plain list of events: new case, reminder, escalation, citizen says still not fixed. Tapping one opens the case. Unread items have a green left border.

### 6.10 Agency scorecard

Three numbers at the top: open cases, resolved cases, average response time. Below, a short table of the last 30 days. Real data only.

### 6.11 Secure one-case page

No bottom navigation. A single banner at the top: "You opened this case from an email link. Claim your agency page to see all cases." Below: the case detail and the update area from 6.8. At the bottom, a secondary button "Claim your agency page". If the link is expired or already used, show a plain message and a button to request a new link.

### 6.12 Agency claim page

A short form: agency name (select from the registry), official email (must match the registry), and a note. After sending: "We sent a claim link to the official email of this agency." Do not reveal the full email address on screen. Show it partly hidden (for example `w***@kwarastate.gov.ng`).

---

## 7. STATUS LABELS

| Status | Text on label | Colours | Icon |
|---|---|---|---|
| Waiting to send | Waiting to send | grey text on `--line` | clock |
| Received | Received | `--blue` on `--blue-tint` | check |
| Routed | Sent to agency | `--blue` on `--blue-tint` | send |
| Accepted | Accepted | `--blue` on `--blue-tint` | check-circle |
| In progress | In progress | `--amber-text` on `--amber-tint` | wrench |
| Resolved | Fixed | `--green` on `--green-tint` | check-circle |
| Reopened | Still there | `--red` on `--red-tint` | rotate |
| Rejected | Not accepted | `--red` on `--red-tint` | x-circle |

Severity labels (agency side only): Low, Medium, Urgent, Hazard. Hazard uses red, Urgent uses amber, the rest use grey.

---

## 8. OFFLINE BEHAVIOUR IN THE INTERFACE

* A banner appears when the network drops: "You are offline. Reports are saved on this phone and will send when the network returns." It disappears on its own when the network returns.
* Pages already visited and the report form must still open offline (service worker caches the page shell, the stylesheet, the font and the icon file).
* Saved reports show in My reports with the "Waiting to send" label and a count in the top bar.
* When sending: label changes to "Sending". When done: it becomes "Received". When it fails: show "Could not send" with a button "Try again". Never delete a saved report without a successful send.
* Do not show an error screen because the network is missing. Offline is a normal state.

---

## 9. LOADING AND SLOW CONNECTION

* Page weight budget: each page under 200 kilobytes before photos. Total script under 60 kilobytes beyond HTMX and Alpine.
* One font file, preloaded, with a matching fallback so text does not jump when the font arrives.
* Every image has width and height (or a fixed aspect ratio) so nothing jumps while loading. Use `loading="lazy"` for images below the first screen. Use WebP where possible.
* Lists load with skeleton blocks of the final height.
* Show a thin progress line under the top bar during HTMX requests. Disable the pressed button and show "Sending..." text so the person does not tap twice.
* No external scripts, no tracking scripts, no social embeds, no web fonts from third parties.
* Icons come from one inline SVG sprite file, cached by the service worker.

---

## 10. MOBILE CHECKLIST (applies to every page)

* No horizontal scrolling at any width from 320px up.
* Tap targets at least 48 by 48 pixels with 8px between them.
* Text wraps. Long words and email addresses use `overflow-wrap: anywhere`.
* Forms ask only for what is needed. One column. Correct keyboard for each field.
* Primary buttons sit in the thumb zone (bottom half of the screen).
* Phone numbers are `tel:` links. Email addresses are `mailto:` links. Addresses open in Maps.
* No popup covers the entire screen. Use the bottom sheet from section 4.5.
* No layout jump during loading.
* Works in portrait and landscape. In landscape on a phone, the bottom navigation shrinks to 48px high.
* Safe areas respected: use `env(safe-area-inset-bottom)` for the bottom navigation and action bar.
* Text zoom up to 200 percent does not break any screen.

---

## 11. MOTION

Allowed:

* Colour change on press, 150 milliseconds
* Bottom sheet slide, 200 milliseconds
* Thin progress line during requests

Not allowed: scroll-triggered reveals, hover lift or float, cursor effects, parallax, animated counters, shimmer, bouncing, confetti.

Respect `prefers-reduced-motion` by turning every motion off.

---

## 12. WRITING RULES FOR ALL INTERFACE TEXT

Follow the humanizer skill saved at `.agents/skills/humanizer/SKILL.md` (see Agent.md).

* Short sentences. Plain words. British spelling.
* Say what happened and what to do next.
* No exclamation marks. No em dashes. No emoji.
* No unnecessary praise ("Great job!") and no over-explaining simple things.
* Never use these words: seamless, empower, leverage, unlock, elevate, streamline, cutting-edge, robust, ecosystem, journey, transform, revolutionise, "welcome to".
* No invented testimonials, numbers, partner logos, awards or "trusted by" lines.
* Use "agency" for government offices. Use "report" for what a citizen sends. Use "case" only on the agency side.

Examples:

| Instead of | Write |
|---|---|
| Oops! Something went wrong. | We could not send your report. Check your network and tap Try again. |
| Submit | Send report |
| Empower citizens to be heard | Tell the right office about the problem on your road. |
| Your voice matters! | (leave it out) |

---

## 13. ICONS AND IMAGES

* Icons: one inline SVG sprite file, line style, 24px grid, 1.75 stroke, taken from the Lucide set (open licence). Only add icons that a page in this file uses. No emoji as icons.
* Photos: only real photos that I provides or that have a clear licence. Look for local sources following the order in Agent.md, and ask ME before using any photo. Never hotlink another site's image. Never use AI-generated pictures. If there is no real photo, the page uses type and the pattern from section 6.1 only.
* Citizen report photos are shown at a fixed aspect ratio of 4 to 3, cropped, with the full photo available when tapped.

---

## 14. FRONTEND STRUCTURE

```
templates/
  base.html              shell: top bar, banner slot, content block, bottom navigation
  partials/              one small file per repeated piece (report_card.html, status_label.html, timeline.html ...)
  citizen/  agency/  public/  secure/
static/
  css/ tokens.css  base.css  components.css  pages.css
  js/  app.js  offline.js  (only what is needed)
  icons.svg
  fonts/ figtree-latin.woff2
```

Rules:

* **Django templates do the work.** Use template inheritance, `include` for partials, and the built-in tags and filters (`escapejs`, `linebreaks`, `timesince`, `truncatechars`, `date`, `pluralize`) before writing any JavaScript.
* **HTMX** handles anything that talks to the server: lists, filters, status updates, form posts, real-time list refresh. Server responses are partial templates.
* **Alpine.js** is only for small local state: opening a bottom sheet, previewing a photo, the offline banner. Keep each component to a few lines.
* Plain CSS +  framework is alllowed . Class names describe the thing (`report-card`, `label--resolved`), not the look.
* Leave room for the later API: views return data through small helper functions, so a serializer can reuse them. Do not build the API now.
* Abstraction only when two or more pages use the same piece (Agent.md rule).
* Never run `makemigrations`, `migrate` or any git command that changes history (Agent.md rule).

---

## 15. ACCESSIBILITY MINIMUM

* Every interactive element reachable and usable by keyboard, with a visible focus outline (2px green, 2px offset).
* Every icon that carries meaning has a text label next to it or an `aria-label`.
* Every image has `alt` text describing the problem shown. Decorative pattern images have empty `alt`.
* Form errors are announced with `role="alert"`.
* One `h1` per page, headings in order.
* Page language is set to `en`.

---

## 16. DONE MEANS

A page is finished only when all of these are true:

1. It matches its specification in section 6 and adds nothing else.
2. It uses only the tokens and components in sections 3 and 4.
3. It has loading, empty, error and offline states.
4. It was checked at 320, 360, 390, 412, 768, 1024 and 1280 pixels wide, in portrait and landscape.
5. It has no horizontal scroll, no layout jump, and no tap target under 48 pixels.
6. It stays under the page weight budget in section 9.
7. The text follows section 12, with no banned words, no em dashes, and no emoji.
8. The agent listed any questions it had, and the owner answered them.

---

## 17. UI BUILD ORDER

1. Questions from section 1.3, answered by the owner
2. `tokens.css`, `base.css`, font, icon sprite
3. `base.html` shell with top bar, banner slot and bottom navigation (citizen version)
4. Components from section 4, shown on one internal test page (removed before delivery)
5. Report a problem (6.2), including the offline save
6. Report detail with timeline (6.4) and My reports (6.3)
7. Agency shell, case queue, case detail, alerts (6.7 to 6.9)
8. Secure one-case page (6.11)
9. Public dashboard (6.5)
10. Landing page (6.1)
11. Sign in, sign up, claim page, scorecard (6.6, 6.12, 6.10)
12. Full check against section 16

Stop after each step and let the owner look before starting the next.