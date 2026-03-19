import base64
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import markdown as md

from .gmail_reader import get_gmail_service


def send_digest(digest_markdown: str, config: dict) -> None:
    """Send the digest as an HTML email to self via Gmail API."""
    service = get_gmail_service(config)
    send_to = config["gmail"]["send_to"]
    today = date.today().isoformat()
    subject = f"ContentDigest — {today}"

    # Convert markdown to HTML
    html_body = md.markdown(digest_markdown, extensions=["tables", "fenced_code"])
    html_wrapped = (
        f"<html><body style='font-family: -apple-system, Arial, sans-serif; "
        f"max-width: 700px; margin: 0 auto; padding: 20px; "
        f"line-height: 1.6; color: #333;'>"
        f"{html_body}</body></html>"
    )

    # Build MIME message
    msg = MIMEMultipart("alternative")
    msg["To"] = send_to
    msg["From"] = send_to
    msg["Subject"] = subject

    msg.attach(MIMEText(digest_markdown, "plain", "utf-8"))
    msg.attach(MIMEText(html_wrapped, "html", "utf-8"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()

    print(f"Digest email sent to {send_to}.")
