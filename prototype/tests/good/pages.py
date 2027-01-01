from history import note


def every_page(api, path, **params):
    params["count"] = 100
    page = 0
    while True:
        body = api.get(path, **params)
        page += 1
        note(f"Read page {page} of {path}", rows=len(body["collection"]))
        yield from body["collection"]
        token = body["pagination"].get("next_page_token")
        if not token:
            return
        params["page_token"] = token
