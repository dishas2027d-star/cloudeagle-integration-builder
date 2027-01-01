from datetime import timedelta

from cloudeagle_runtime import clock

from history import note
from pages import every_page


def users_and_usage(api, days=30):
    org = api.get("/users/me")["resource"]["current_organization"]
    people = {}
    for seat in every_page(api, "/organization_memberships", organization=org):
        user = seat["user"]
        people[user["uri"]] = {"id": user["uri"], "name": user["name"], "email": user["email"], "role": seat["role"], "usage": 0, "last_used": None}
    now = clock.now()
    meetings = every_page(api, "/scheduled_events", organization=org, status="active", sort="start_time:asc",
                          min_start_time=(now - timedelta(days=days)).isoformat(), max_start_time=now.isoformat())
    for meeting in meetings:
        for host in meeting["event_memberships"]:
            person = people.get(host["user"])
            if person:
                person["usage"] += 1
                person["last_used"] = meeting["start_time"]
    note("Finished", people=len(people))
    return list(people.values())
