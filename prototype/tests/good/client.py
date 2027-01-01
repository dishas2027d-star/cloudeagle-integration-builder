from auth import sign_in
from errors import get_with_care

BASE = "https://api.calendly.com"


class Client:
    def __init__(self):
        self.headers = sign_in()

    def get(self, path, **params):
        reply, self.headers = get_with_care(BASE + path, self.headers, params)
        return reply.json()
