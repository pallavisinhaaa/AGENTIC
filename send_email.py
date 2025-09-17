from __future__ import print_function
import os.path
import base64
import pendulum
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Scopes for Gmail + Calendar
SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/calendar.events"
]

TZ = "Asia/Kolkata"  # Change if needed


def authenticate_google():
    """Authenticate with Google and return Gmail + Calendar service clients."""
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    gmail = build("gmail", "v1", credentials=creds)
    cal = build("calendar", "v3", credentials=creds)
    return gmail, cal


def create_message(sender, to, subject, message_text):
    """Create a Gmail API message from raw MIME text."""
    message = MIMEText(message_text)
    message["to"] = to
    message["from"] = sender
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    return {"raw": raw}


def send_message(service, message, user_id="me"):
    """Send an email message using Gmail API."""
    sent = service.users().messages().send(userId=user_id, body=message).execute()
    print(f"📧 Email sent. Gmail Message Id: {sent['id']}")
    return sent


def create_busy_event(cal_service, calendar_id, summary, start_date, end_date, description=None):
    start_str = start_date.strftime("%Y-%m-%d")
    # Google Calendar end date is exclusive, so +1 day
    end_str = (end_date + pendulum.duration(days=1)).strftime("%Y-%m-%d")

    event = {
        "summary": f"OOO: {summary}",
        "description": description or "Out of office - leave request",
        "start": {"date": start_str, "timeZone": TZ},
        "end": {"date": end_str, "timeZone": TZ},
        "transparency": "opaque",   # marks busy
    }

    created = cal_service.events().insert(
        calendarId=calendar_id,
        body=event,
        sendUpdates="none"
    ).execute()

    print(f"📅 Calendar blocked from {start_str} to {end_str}")
    return created