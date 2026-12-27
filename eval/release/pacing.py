"""Pacing for the single sequential final Gemini baseline, never the interactive app."""
from email.utils import parsedate_to_datetime
import time
from urllib.error import HTTPError

MIN_INTERVAL = 5.0
BACKOFF = (10, 20, 40)
MAX_WAIT = 120


def retry_after(headers):
    """Accept either HTTP delay seconds or an absolute HTTP date."""
    value = (headers.get('Retry-After') or '').strip() if headers else ''
    if value.isascii() and value.isdecimal():
        return int(value) if len(value) < 10 else MAX_WAIT + 1
    try:
        when = parsedate_to_datetime(value)
        return max(0, when.timestamp() - time.time()) if when.tzinfo else 0
    except (TypeError, ValueError, OverflowError, OSError):
        return 0


def paced_sender(send, expires_at, record):
    # One shared monotonic deadline spans posts and attempts. Wall time is used
    # only for the authorization window and absolute provider timestamps.
    next_start = 0.0

    def request(prompt):
        nonlocal next_start
        for attempt in range(len(BACKOFF) + 1):
            while True:
                delay = max(0, next_start - time.monotonic())
                if time.time() + delay >= expires_at:
                    raise PermissionError('Insufficient approval time for next request')
                if not delay:
                    break
                time.sleep(delay)
            next_start = time.monotonic() + MIN_INTERVAL
            try:
                return send(prompt)
            except HTTPError as exc:
                # A timeout or other ambiguous error might already have produced
                # a billable answer. Only an explicit rejection permits a resend.
                exc.close()
                if exc.code != 429 or attempt == len(BACKOFF):
                    raise
                wait = max(BACKOFF[attempt], retry_after(exc.headers))
                if wait > MAX_WAIT or time.time() + wait >= expires_at:
                    raise
                next_start = max(next_start, time.monotonic() + wait)
                record('rate_limit', dict(http_status=429, retry=attempt+1,
                                          wait_seconds=wait, time=time.time()))
    return request
