from cloudeagle_runtime import vault


def sign_in(again=False):
    token = vault.renew("calendly") if again else vault.borrow("calendly")
    return {"Authorization": "Bearer " + token}
