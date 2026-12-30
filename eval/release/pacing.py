"""Pacing for the single sequential final Gemini baseline, never the interactive app."""
from email.utils import parsedate_to_datetime
import time
from urllib.error import HTTPError, URLError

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


def paced_sender(send, expires_at, record, *, v2=False):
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
            except (TimeoutError, URLError) as exc:
                # Legacy receipts cover explicit rejection only. A timeout on
                # the new transport may already have consumed billable tokens.
                code = getattr(exc, 'code', None)
                if isinstance(exc, HTTPError):
                    exc.close()
                timeout = isinstance(exc,TimeoutError) or isinstance(getattr(exc,'reason',None),TimeoutError)
                if attempt == len(BACKOFF) or not (code == 429 or
                        (v2 and (code == 503 or timeout))):
                    raise
                wait = max(BACKOFF[attempt], retry_after(getattr(exc,'headers',None)))
                if wait > MAX_WAIT or time.time() + wait >= expires_at:
                    raise
                next_start = max(next_start, time.monotonic() + wait)
                record('rate_limit' if code == 429 else 'transport_retry',
                       dict(http_status=code, uncertain_usage=code is None, retry=attempt+1,
                                          wait_seconds=wait, time=time.time()))
    return request
