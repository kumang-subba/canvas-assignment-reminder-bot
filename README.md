# Canvas Assignment Reminder Bot

A Robocorp automation project that checks your active courses in Laurea Canvas, finds upcoming unsubmitted assignments due within the configured days, and sends a reminder email using Gmail OAuth.

## Features

- Fetches active courses from Laurea Canvas
- Retrieves course assignments via Canvas API
- Filters only unsubmitted assignments due
- Sends a clean HTML email summary
- Uses Gmail OAuth for secure email sending
- Stores all credentials in Robocorp Vault
- Includes a local-only OAuth setup task for Gmail authorization

## How It Works

### Main task

The main task:

- authenticates with Canvas using a personal access token
- fetches active courses and assignments
- filters upcoming unsubmitted assignments within `DUE_DAYS`
- formats the results into an HTML email
- sends the email using Gmail OAuth


### OAuth setup task

The OAuth setup task is used to authorize Gmail access and store the refreshable OAuth token in Robocorp Vault. [See details](#oauth-setup)

  It must be run **locally only**. 

---

## Requirements

- Robocorp environment 
- Robocorp Vault secret configured with required keys. [See details](#vault-configuration)
- Laurea Canvas access token. [How to get Canvas access token](#create-a-canvas-access-token)
- [Google Cloud Client App setup](#google-cloud-client-app-setup)
- Run OAuth setup. [See details](#oauth-setup)

---

## Setup

### Vault Configuration

The project expects a Robocorp Vault secret name defined by variable `SECRET_NAME` on `tasks.py` and `google_oauth_setup.py`, default name is `canvas_api`

```text
SECRET_NAME = "canvas_api"
```

Required keys:

- `canvas_access_token`
- `google_client_id`
- `google_client_secret`
- `oauth_token`
- `google_response_url`
- `gmail_email`

Example:

```json
{
  "canvas_access_token": "your_canvas_token_here",
  "google_client_id": "your_google_client_id_here",
  "google_client_secret": "your_google_client_secret_here",
  "oauth_token": "",
  "google_response_url": "",
  "gmail_email": "your_email@gmail.com"
}
```

![Vault secret example](./assets/robocorp-vault-secret-example.png)

---

### Create a Canvas Access Token

In Laurea Canvas:

1. Open **Account**
2. Go to **Settings**
3. Create a **New Access Token**
4. Generate the token and Copy the access token
5. Store it in Vault under value of `CANVAS_ACCESS_TOKEN_KEY` (default: `canvas_access_token`)

![Canvas settings](./assets/canvas-token-settings.png)

---


### Google Cloud Client App Setup

In Google Cloud Console:

1. Create or select a project
2. Configure the [**OAuth consent screen**](https://console.cloud.google.com/apis/credentials/consent)
3. Create client
  - Choose `Web application` for Application type
  - Add authorized redirect url: `https://developers.google.com/oauthplayground`
4. Copy the:
   - Client ID
   - Client Secret
5. Store them in Vault under:
   - Client ID in: Value for `GOOGLE_CLIENT_ID_KEY` (default: `google_client_id`)
   - Client Secret in: Value for `GOOGLE_CLIENT_SECRET_KEY` (default: `google_client_secret`)
6. Navigate to **Data Access**
   - Add scope: `https://mail.google.com/`
   - Ensure restricted scopes contains `https://mail.google.com/`


---

### OAuth Setup

Complete [Google Cloud Client App setup](#google-cloud-client-app-setup). Run Task package: `Task: Run OAuth Setup

This task will:

- generate a Google consent URL
- print it in the terminal
- wait for you to complete consent manually in your browser

After Google redirects you:

1. Copy the **full redirect URL**
2. Save it in: Value for `GOOGLE_RESPONSE_URL` (default: `google_response_url`)

---

## Configuration

### Reminder window

The project currently checks assignments due within:

```python
DUE_DAYS = 7
```

### Recipient behavior

By default, the email is sent to your **Canvas primary email**.

You can override it in `tasks.py`:

```python
CUSTOM_RECIPIENT = "your_email@example.com"
```

---

## Notes

- The OAuth setup task must be run locally. It is intentionally blocked in cloud environments.
- `google_response_url` is mainly required during setup, but it is safe to leave it in Vault afterward.
- Due dates are currently shown in **UTC** in the email output.

---

## Known Implementation Notes

Current code works as intended, but there are a few areas worth improving later:

- `get_course_assignments()` uses a broad `except:` block
- `filter_pending_assignments()` may fail if `submission` is `None`
- `send_mail(receipent=...)` contains a spelling typo (`receipent`), though it still works because the call matches the function parameter
- Some HTTP calls do not explicitly use `raise_for_status()`

These are minor and can be cleaned up in a future refactor.

---

## Example Output

The email contains:

- course name (linked to Canvas)
- assignment name (linked directly to the assignment)
- due date in UTC

![Example email output](assets/example-email-output.png)

---

## Security

- Do not store credentials directly in source code
- Keep all tokens and secrets in **Robocorp Vault**

---

## Author

**Kumang Subba**