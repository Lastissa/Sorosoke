# SOROSOKE SYSTEM DESIGN

Read [Agent.md](agent.md) first. Every rule there applies here, including: **never run `makemigrations` or `migrate`**.

This file holds the system design objectives that are not tables or screens. Today that means **rate limiting** and **caching**. Add new sections here when a new objective is agreed with the owner. Do not add objectives that are not written here.

All helpers live in one file: `SERVICE_INTERNAL/abstract.py`. Use them. Do not write a second rate limiter or a second cache wrapper.

---

## 1. RATE LIMITING

### 1.1 Objective

Stop one client from flooding an endpoint. This protects sign-in from password guessing, sign-up and the report form from spam, and the email links from being hammered. It supports the spam rule in README section 11 (fake and spam reports).

This is separate from the business rule `REPORTS_PER_DAY_LIMIT` in DATA.MD. That rule counts reports in the database per citizen per day. Rate limiting counts requests per client address over a short window.

### 1.2 How it works

`is_rate_limited(request, timeout_window=60, max_requests=10, reset_timeout=False, scope="")` returns `(remaining_time, is_limited)`.

* The client is identified by IP address from `get_client_ip(request)`. Lookup order: `CF-Connecting-IP` (Cloudflare, cannot be faked), then the first `X-Forwarded-For` entry, then `REMOTE_ADDR`.
* The cache key is the IP. With `scope` it becomes `scope:IP`, so each endpoint has its own counter. **Always pass a scope.** Without one, every endpoint shares one counter per IP.
* The cache stores the list of request times in the current window.
* `max_requests` is how many requests are allowed. With a maximum of 4, the 5th request is the first one blocked.
* `reset_timeout=False` gives a fixed window that starts at the first request and ends one window later.
* `reset_timeout=True` gives a sliding window. Every request restarts it, so a client that keeps trying stays blocked.
* Blocked requests are logged. Normal requests are not.

### 1.3 Where to use it

| Endpoint | Scope | Suggested limit | Window type |
|---|---|---|---|
| Sign in | `sign_in` | 5 requests per 5 minutes | Sliding |
| Sign up | `sign_up` | 5 requests per hour | Fixed |
| Email confirmation resend | `confirm_resend` | 3 requests per hour | Fixed |
| Send report | `send_report` | 10 requests per hour | Fixed |
| Agency claim request | `claim_request` | 3 requests per hour | Fixed |
| Secure case link open and update | `secure_link` | 30 requests per 10 minutes | Fixed |

The numbers are a starting point. Confirm them with the owner before building each endpoint.

### 1.4 What a blocked request returns

* HTML page or HTMX request: a plain message following the writing rules in UI.md, for example "Too many tries. Wait 4 minutes and try again." Use the `remaining_time` value.
* JSON request: `_response({...}, status=429)`.
* A blocked request never changes data.

### 1.5 Limits of the current design

* The default Django cache is local to one process. With several server processes, each one counts on its own. Before real deployment, set one shared cache (for example Redis) in `CACHES`. Ask the owner first.
* If the whole site sits behind Cloudflare, `CF-Connecting-IP` is the trusted address. If the site is ever served without Cloudflare, a client can fake `X-Forwarded-For`. Review `get_client_ip` then.

---

## 2. CACHING

### 2.1 Objective

Keep pages fast on slow connections and cheap on the database. Cache data that is read on almost every page and changes rarely.

### 2.2 How it works

* `cache_or_run(key, fn, timeout=300)` returns the cached value, or runs `fn`, caches the result and returns it. `fn` must never return `None`.
* `get_cache(key)` and `set_cache(key, value, timeout)` are the plain read and write.
* `invalidate_cache(key)` deletes one key when the data behind it changed.
* An empty value (empty list, 0, empty string) counts as "not cached", so it is looked up again next time.
* Cache only plain data (lists, dictionaries, numbers, text). Never cache a queryset, a model instance or a request.

### 2.3 What is cached today

| Key | Content | Lifetime | Used by |
|---|---|---|---|
| `nav_categories` | Category name, slug and icon | 300 seconds | `SERVICE_INTERNAL/config.py`, available in every template as `nav_categories` |

### 2.4 What may be cached next

* Public dashboard totals and the agency table (short lifetime, about 60 seconds, because the page must stay close to real).
* The list of Local Government Areas (changes almost never).

### 2.5 What must never be cached

* Anything that differs per signed-in person (my reports, alerts, unread counts).
* Case detail and status timeline. A stale status breaks trust.
* Secure link and claim link checks.
* Anything shown to an agency that changes the case.

### 2.6 Rules

* Every cache key is written once, as a named constant next to the code that uses it. No keys typed inline in several places.
* When code changes the data behind a key (for example the administrator edits a category), call `invalidate_cache` for that key. If that is not done yet, the short lifetime is the safety net.
* Cache failures must never break a page. If the data cannot be loaded, show the page with an empty list, as `get_category_choices` does.

---

## 3. LOGGING

`info_logger`, `warning_logger` and `error_logger` print to the console when `DEBUG` is on and write to the log otherwise. Use them for rate limit blocks, cache problems and failed outside calls (for example the AI service). Never log passwords, tokens, raw links or a citizen's name and email.

---

## 4. ADDING A NEW OBJECTIVE

1. Ask the owner.
2. Write it here first: the goal, how it works, where it is used and what it must not do.
3. Put any helper in `SERVICE_INTERNAL/abstract.py` only if two or more places use it (Agent.md abstraction rule).
4. Comment the code properly (Agent.md).
