from robocorp.tasks import task
from robocorp import vault
from RPA.Email.ImapSmtp import ImapSmtp
import json
import time
import sys
import os

SECRET_NAME = "canvas_api"
GOOGLE_CLIENT_ID_KEY = "google_client_id"
GOOGLE_CLIENT_SECRET_KEY = "google_client_secret"
GOOGLE_OAUTH_TOKEN_KEY = "oauth_token"
GOOGLE_RESPONSE_URL = "google_response_url"

@task
def google_oauth_setup():
    if os.getenv("RC_RUN_ENVIRONMENT") == "cloud":
        raise RuntimeError("Run this task locally only for OAuth setup")
    secret = vault.get_secret(SECRET_NAME)
    email = ImapSmtp(
        smtp_server="smtp.gmail.com",
        smtp_port=587
    )
    auth_url = email.generate_oauth_url(client_id=secret[GOOGLE_CLIENT_ID_KEY])
    print(f"Go to the follwing url, complete consent and store the url into Secret: {SECRET_NAME} Key: {GOOGLE_RESPONSE_URL}")
    print(auth_url)
    sys.stdout.flush()
    time.sleep(60)
    secret = vault.get_secret(SECRET_NAME)
    response_url = secret[GOOGLE_RESPONSE_URL]
    token = email.get_oauth_token(client_secret=secret[GOOGLE_CLIENT_SECRET_KEY], response_url=response_url)
    secret[GOOGLE_OAUTH_TOKEN_KEY] = to_json(token)
    vault.set_secret(secret=secret)

def to_json(dict):
    return json.dumps(dict)
