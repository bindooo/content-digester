import base64
import os
from datetime import datetime, timedelta

import html2text
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly",
          "https://www.googleapis.com/auth/gmail.send"]

_service_cache = None
_creds_cache = None


def _get_credentials(config: dict) -> Credentials:
    global _creds_cache
    if _creds_cache and _creds_cache.valid:
        return _creds_cache

    creds = None
    token_file = config["gmail"]["token_file"]
    credentials_file = config["gmail"]["credentials_file"]

    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_file):
                raise FileNotFoundError(
                    f"Gmail credentials file not found: {credentials_file}\n"
                    "Download it from Google Cloud Console (OAuth2 Desktop client)."
                )
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(token_file, "w") as token:
            token.write(creds.to_json())

    _creds_cache = creds
    return creds


def _get_service(config: dict):
    global _service_cache
    if _service_cache:
        return _service_cache

    creds = _get_credentials(config)
    _service_cache = build("gmail", "v1", credentials=creds)
    return _service_cache


def get_gmail_service(config: dict):
    """Public accessor for gmail service, used by gmail_sender."""
    return _get_service(config)


def _extract_body(payload: dict) -> str:
    """Extract plain text body from Gmail message payload."""
    h2t = html2text.HTML2Text()
    h2t.ignore_links = False
    h2t.ignore_images = True
    h2t.body_width = 0

    # Simple single-part message
    if payload.get("body", {}).get("data"):
        data = payload["body"]["data"]
        text = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        if payload.get("mimeType") == "text/html":
            return h2t.handle(text)
        return text

    # Multipart message — look for text/plain first, then text/html
    parts = payload.get("parts", [])
    plain_text = None
    html_text = None

    for part in parts:
        mime = part.get("mimeType", "")
        if mime == "text/plain" and part.get("body", {}).get("data"):
            data = part["body"]["data"]
            plain_text = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        elif mime == "text/html" and part.get("body", {}).get("data"):
            data = part["body"]["data"]
            raw_html = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
            html_text = h2t.handle(raw_html)
        elif mime.startswith("multipart/"):
            # Recurse into nested multipart
            nested = _extract_body(part)
            if nested:
                if plain_text is None:
                    plain_text = nested

    return plain_text or html_text or ""


def _get_header(headers: list, name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def fetch_newsletters(config: dict) -> list[dict]:
    """Fetch newsletters from Gmail with the configured label, from the last 24 hours."""
    service = _get_service(config)
    label_name = config["gmail"]["label"]

    # Get label ID
    labels_result = service.users().labels().list(userId="me").execute()
    label_id = None
    for label in labels_result.get("labels", []):
        if label["name"] == label_name:
            label_id = label["id"]
            break

    if not label_id:
        print(f"Gmail label '{label_name}' not found. No newsletters to fetch.")
        return []

    # Query for messages from the last 24 hours with this label
    yesterday = datetime.now() - timedelta(hours=24)
    query = f"after:{int(yesterday.timestamp())}"

    messages = []
    page_token = None

    while True:
        result = service.users().messages().list(
            userId="me",
            labelIds=[label_id],
            q=query,
            pageToken=page_token,
            maxResults=50,
        ).execute()

        messages.extend(result.get("messages", []))
        page_token = result.get("nextPageToken")
        if not page_token:
            break

    items = []
    for msg_meta in messages:
        msg = service.users().messages().get(
            userId="me", id=msg_meta["id"], format="full"
        ).execute()

        headers = msg.get("payload", {}).get("headers", [])
        subject = _get_header(headers, "Subject") or "(no subject)"
        sender = _get_header(headers, "From") or "(unknown sender)"
        date_str = _get_header(headers, "Date") or ""

        body = _extract_body(msg.get("payload", {}))

        items.append({
            "source": "newsletter",
            "title": subject,
            "author": sender,
            "date": date_str,
            "body": body,
            "message_id": msg_meta["id"],
        })

    print(f"Fetched {len(items)} newsletter(s) from Gmail label '{label_name}'.")
    return items
