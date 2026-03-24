from robocorp.tasks import task
from RPA.HTTP import HTTP
from datetime import datetime, timedelta, timezone
from robocorp import vault
from RPA.Email.ImapSmtp import ImapSmtp
import json
import time
import sys

DUE_DAYS = 7
BASE_URL = "https://canvas.laurea.fi"
BASE_API_URL = f"{BASE_URL}/api/v1"
SECRET_NAME = "canvas_api"
CANVAS_ACCESS_TOKEN_KEY = "canvas_access_token"
GOOGLE_CLIENT_ID_KEY = "google_client_id"
GOOGLE_CLIENT_SECRET_KEY = "google_client_secret"
GOOGLE_OAUTH_TOKEN_KEY = "oauth_token"
CUSTOM_RECIPIENT=None

@task
def generate_upcoming_assignments_and_email():
    canvas_access_token = get_secret(CANVAS_ACCESS_TOKEN_KEY)
    http = create_http_session(canvas_access_token)
    courses = get_active_courses(http)
    for course in courses:
        assignments = get_course_assignments(http, course.get("id"))
        pending = filter_pending_assignments(assignments, DUE_DAYS)
        course["assignments"] = pending
    formatted_assignments = format_assignments(courses)
    formatted_body = format_email(formatted_assignments)
    recipient_email = get_recipient_email(http)
    send_mail(receipent=recipient_email, body=formatted_body)

def to_json(dict):
    return json.dumps(dict)

def from_json(str):
    return json.loads(str)

def format_email(formatted_assignments):
    now = datetime.now(timezone.utc)
    week_number = now.isocalendar().week
    if not formatted_assignments:
        return f"""
        <h2>📚 Upcoming Assignments - Week {week_number}</h2>
        <p>No upcoming assignments in the next {DUE_DAYS} days 🎉</p>
        """
    rows = ""
    for item in formatted_assignments:
        due = item["due_at"]
        due_str = datetime.fromisoformat(due.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
        rows += f"""
        <tr>
            <td><a href="{item['course_url']}">{item['course_name']}</a></td>
            <td><a href="{item['assignment_url']}">{item['assignment_name']}</a></td>
            <td>{due_str}</td>
        </tr>
        """
    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif;">
        <h2>📚 Upcoming Assignments - Week {week_number}</h2>
        <p>Here are your pending assignments for the next {DUE_DAYS} days:</p>
        <table border="1" cellpadding="8" cellspacing="0" style="border-collapse: collapse;">
            <thead style="background-color: #f2f2f2;">
                <tr>
                    <th>Course</th>
                    <th>Assignment</th>
                    <th>Due Date (UTC)</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br>
        <p style="color: gray; font-size: 12px;">
            Generated automatically by Canvas Assignment Bot 🤖
        </p>
    </body>
    </html>
    """
    return html   

def send_mail(receipent, body):
    secret = vault.get_secret(SECRET_NAME)
    email = ImapSmtp(
        smtp_server="smtp.gmail.com",
        smtp_port=587
    )
    username = secret["gmail_email"]
    token = from_json(secret[GOOGLE_OAUTH_TOKEN_KEY])
    token = email.refresh_oauth_token(client_id=secret[GOOGLE_CLIENT_ID_KEY], client_secret=secret[GOOGLE_CLIENT_SECRET_KEY], token=token)
    secret[GOOGLE_OAUTH_TOKEN_KEY] = to_json(token)
    vault.set_secret(secret=secret)
    password = email.generate_oauth_string(username, token["access_token"])
    email.authorize(account=username, is_oauth=True, password=password)
    now = datetime.now(timezone.utc)
    week_number = now.isocalendar().week
    subject = f"🤖 - Upcoming Assignments for week {week_number}"
    email.send_message(
        sender=username,
        recipients=[receipent],
        subject=subject,
        body=body,
        html=True
    )

def get_secret(key):
    try:
        secret = vault.get_secret(SECRET_NAME)
        if not secret:
            raise ValueError(f"Secret '{SECRET_NAME}' not found or is empty.")
        return secret[key]
    except KeyError:
        raise KeyError(f"Key '{key}' not found in secret '{SECRET_NAME}'.")


def create_http_session(access_token):
    try:
        http = HTTP()
        http.create_session(
            alias="canvas",
            url=f"{BASE_API_URL}/",
            headers={"Authorization": f"Bearer {access_token}"},
            verify=True
        )
        return http
    except Exception as e:
        raise RuntimeError(f"HTTP session creation failed: {e}")

def get_recipient_email(http: HTTP):
    if CUSTOM_RECIPIENT != None:
        return CUSTOM_RECIPIENT
    res = http.get_on_session(
        alias="canvas",
        url="users/self/profile",
    )
    return res.json()["primary_email"]

def get_active_courses(http: HTTP):
    res = http.get_on_session(
        alias="canvas",
        url="courses",
        params={"enrollment_state": "active"}
    )
    return res.json()

def get_course_assignments(http: HTTP, course_id: int):
    try:
        res = http.get_on_session(
            alias="canvas",
            url=f"courses/{course_id}/assignments",
            params={"include[]": "submission"}
        )
        return res.json()
    except:
        return []

def filter_pending_assignments(assignments, days):
    result = []
    now = datetime.now(timezone.utc)
    end_date = now + timedelta(days=days)
    for a in assignments:
        due_at = a.get("due_at")
        submission = a.get("submission")
        workflow_state = submission.get("workflow_state") 
        if due_at and workflow_state == "unsubmitted":
            due_dt = datetime.fromisoformat(due_at.replace("Z", "+00:00"))
            if now <= due_dt <= end_date:
                result.append(a)
    return result

def format_assignments(courses_data):
    formatted = []
    for course in courses_data:
        course_id = course.get("id")
        course_name = course.get("name")
        course_url = f"{BASE_URL}/courses/{course_id}"
        for assignment in course.get("assignments", []):
            assignment_name = assignment.get("name")
            assignment_id = assignment.get("id")
            assignment_url = f"{BASE_URL}/courses/{course_id}/assignments/{assignment_id}"
            due_at = assignment.get("due_at")
            formatted.append({
                "course_name": course_name,
                "course_url": course_url,
                "assignment_name": assignment_name,
                "assignment_url": assignment_url,
                "due_at": due_at
            })
    return formatted
