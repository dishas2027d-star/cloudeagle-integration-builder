from cloudeagle_runtime import Dropped, clock, http

from auth import sign_in
from history import note


class GaveUp(Exception):
    pass


def get_with_care(url, headers, params):
    renewed = False
    for attempt in range(6):
        try:
            reply = http.get(url, headers=headers, params=params)
        except Dropped:
            note("The connection dropped. Trying again.")
            clock.sleep(2 ** attempt)
            continue
        if reply.status == 401 and not renewed:
            note("The login expired. Signing in again.")
            headers, renewed = sign_in(again=True), True
            continue
        if reply.status == 429:
            wait = int(reply.headers.get("X-RateLimit-Reset", 60))
            note("Calendly asked us to slow down.", seconds=wait)
            clock.sleep(wait)
            continue
        if reply.status >= 500:
            note("Calendly is busy. Trying again.", status=reply.status)
            clock.sleep(2 ** attempt)
            continue
        if reply.status != 200:
            raise GaveUp(f"Calendly answered {reply.status}")
        return reply, headers
    raise GaveUp("Tried 6 times")
