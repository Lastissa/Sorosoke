"""
SHARED INTERNAL HELPERS

No interface lives here. These helpers exist only to avoid repeating code:
client IP lookup, rate limiting, JSON responses, logging and caching.
The design behind rate limiting and caching is written in DOCS/SYSTEM_DESIGN.MD.
"""

# import ipaddress  # only used by the disabled IP diagnostic (mask_ip), kept for when it returns
import logging
import time

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

logger = logging.getLogger(__name__)

# Read once at import. When True, log helpers print to the console instead of the log file.
debug_base = getattr(settings, "DEBUG", False)


def get_client_ip(request) -> str:
    """Return the real client IP address.

    The lookup order matters and each step exists for a reason:

    1. ``CF-Connecting-IP`` -- Cloudflare rewrites this header on every
       request to hold the single real client, so it cannot be faked the
       way an ``X-Forwarded-For`` entry can. This is the value to trust on
       the current setup (Cloudflare in front of Render).
    2. The first entry in ``X-Forwarded-For`` -- the oldest hop, which is
       where the client's own address sits. Used when ``CF-Connecting-IP``
       is missing (a plain load balancer that does not inject it).
    3. ``REMOTE_ADDR`` -- the actual TCP peer; last resort, and the only
       value that exists with no proxy in front at all.
    """
    if request is None:
        return "unknown"

    # Cloudflare header first, because a client cannot fake it.
    cf_connecting = request.META.get("HTTP_CF_CONNECTING_IP")
    if cf_connecting:
        return cf_connecting.strip()

    # Next the oldest proxy hop, which holds the client's own address.
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        first_hop = forwarded_for.split(",")[0].strip()
        if first_hop:
            return first_hop

    # No proxy in front: the direct connection is the client.
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(request, timeout_window=60, max_requests=10, reset_timeout=False, scope=""):
    """Count one request from this client and say whether it must be blocked.

    Returns ``(remaining_time, is_limited)``. ``is_limited`` is True when the
    client already made ``max_requests`` requests inside the window, so with a
    maximum of 4 the 5th request is the first one blocked.

    timeout_window: length of the window in seconds.
    max_requests: how many requests are allowed inside the window.
    reset_timeout: False keeps a fixed window that starts at the first request.
        True restarts the window on every request, so a client that keeps
        hammering stays blocked.
    scope: optional label that gives an endpoint its own counter per IP.
        Without it every caller shares one counter per IP (login attempts
        would eat into password reset ones).
    """
    if request is None:
        return None, False

    # Cache key is the client IP, prefixed with the scope when one is given.
    key = get_client_ip(request)
    if scope:
        key = f"{scope}:{key}"

    # The cache holds the list of request times seen in the current window.
    value = cache.get(key) or []

    # Length before adding this request, so the limit check ignores the current one.
    current_request_length = len(value)

    # Record this request.
    value.append(time.time())

    if reset_timeout:
        # Sliding window: every request pushes the expiry back to a full window.
        cache.set(key, value, timeout=timeout_window)
        remaining_time = timeout_window
    else:
        # Fixed window: the entry expires when the first request is one window old.
        old_time = value[0] if value else time.time()
        time_diff = timeout_window - int(time.time() - old_time)
        cache.set(key, value, timeout=max(time_diff, 1))
        remaining_time = timeout_window - max(int(time.time() - value[0]), 1)

    is_limited = current_request_length >= max_requests
    if is_limited:
        # Only log when a client is actually blocked, so normal traffic stays quiet.
        info_logger(
            msg=(
                f"RATE-LIMITED: ip ({key}) v_len = {current_request_length} "
                f"max_req= {max_requests}, supposed expiry is {remaining_time} sec"
            )
        )
    return remaining_time, is_limited


def _response(dict: dict, status=200, debug=debug_base, log=False, logger=logger, logger_type="info", msg="NOT PASSED") -> JsonResponse:
    """Return a JSON response and optionally write a log line first.

    dict: the data to send back. Required.
    log: nothing is logged unless this is True.
    logger_type: "info", "warning" or "error". Any other value logs nothing.
    """
    # Log first so the line is written even if the caller stops at the response.
    if log:
        if logger_type == "info":
            info_logger(logger=logger, debug=debug, msg=msg)
        elif logger_type == "warning":
            warning_logger(logger=logger, debug=debug, msg=msg)
        elif logger_type == "error":
            error_logger(logger=logger, debug=debug, msg=msg)

    return JsonResponse(dict, status=status)


def info_logger(logger=logger, debug=debug_base, msg="NOT PASSED"):
    """Print the message in debug mode, otherwise write it as an info log."""
    if debug:
        print(msg)
    else:
        return logger.info(msg=msg)


def warning_logger(logger=logger, debug=debug_base, msg="NOT PASSED"):
    """Print the message in debug mode, otherwise write it as a warning log."""
    if debug:
        print(msg)
    else:
        return logger.warning(msg=msg)


def error_logger(logger=logger, debug=debug_base, msg="NOT PASSED"):
    """Print the message in debug mode, otherwise write it as an error log."""
    if debug:
        print(msg)
    else:
        return logger.error(msg=msg)


def set_cache(key, value, timeout=None):
    """Store a value in the cache for ``timeout`` seconds and log it."""
    info_logger(msg=f"CACHE-SET: Set Cache for {key} to a timeout of {timeout}")
    cache.set(key, value, timeout)
    return 0


def get_cache(key):
    """Return the cached value, or False when the key is missing or the value is empty."""
    value = cache.get(key)
    if not value:
        info_logger(msg=f"CACHE-GET: No Cache Was Found With the key ({key})")
        return False
    return value


def cache_or_run(key, fn, timeout=300):
    """Return the cached value, or run ``fn``, cache its result and return that.

    Same as get, then set when the get found nothing. ``fn`` must return
    something other than None, because None is never cached.
    """
    value = get_cache(key)
    if value:
        return value
    value = fn()
    if value is not None:
        set_cache(key, value, timeout)
        info_logger(msg=f"CACHE-SET: {key} set since no key was found in the cache")
    else:
        # A function that returns None is a bug in the caller, so make it loud in the logs.
        msg = f"CRITICAL: Cache got a fn of None, almost raising a good 500 error message. LOOK INTO THIS FN {fn}"
        error_logger(msg=msg)
    return value


def invalidate_cache(key):
    """Delete one cache key, for example after the data behind it changed."""
    response = cache.delete(key)
    if response:
        info_logger(msg=f"CACHE-DELETE: Successfully deleted cache with key ({key})")
    else:
        info_logger(msg=f"CACHE-DELETE: Tried to delete ({key}) but there is no cache with that key")
