import os
import imaplib
import smtplib
import email
from email.header import decode_header
from email.message import EmailMessage

import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("ResearchMind-MCP-Server")
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def _decode_mime_header(raw_value: str | None) -> str:
    """Safely decode MIME-encoded email Subject/From headers."""
    if not raw_value:
        return ""
    decoded_parts = []
    for part, encoding in decode_header(raw_value):
        if isinstance(part, bytes):
            decoded_parts.append(part.decode(encoding or "utf-8", errors="replace"))
        else:
            decoded_parts.append(part)
    return "".join(decoded_parts)


def _extract_email_body(msg: email.message.Message) -> str:
    """Extract clean plain-text body (or stripped HTML fallback) from an email message."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition") or "")
            if content_type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        # Fallback to HTML if no text/plain part exists
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                payload = part.get_payload(decode=True)
                if payload:
                    soup = BeautifulSoup(
                        payload.decode(part.get_content_charset() or "utf-8", errors="replace"),
                        "html.parser",
                    )
                    return soup.get_text(separator=" ", strip=True)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            text = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")
            if msg.get_content_type() == "text/html":
                return BeautifulSoup(text, "html.parser").get_text(separator=" ", strip=True)
            return text
    return ""


@mcp.tool()
def web_search(query: str) -> str:
    """Search the web for recent and reliable information on a topic. Returns Titles, URLs, and snippets."""
    results = tavily.search(query=query, max_results=5)
    out = []
    for r in results.get("results", []):
        out.append(
            f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['content'][:300]}\n"
        )
    return "\n----\n".join(out)


@mcp.tool()
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a given URL for deeper reading."""
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)[:3000]
    except Exception as e:
        return f"Could not scrape URL: {str(e)}"


@mcp.tool()
def search_inbox_emails(query: str, max_results: int = 3) -> str:
    """Search the user's Gmail inbox via IMAP for emails matching a keyword or topic."""
    email_user = os.getenv("SMTP_EMAIL")
    app_password = os.getenv("SMTP_APP_PASSWORD")

    if not email_user or not app_password:
        return "Inbox search skipped: SMTP_EMAIL or SMTP_APP_PASSWORD is missing in .env."

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        mail.login(email_user, app_password)
        mail.select("INBOX", readonly=True)

        # Search across subject and body using a clean keyword
        clean_query = query.replace('"', "").strip()
        status, message_ids = mail.search(None, f'(TEXT "{clean_query}")')

        if status != "OK" or not message_ids[0]:
            mail.logout()
            return f"No emails found in inbox matching '{clean_query}'."

        ids = message_ids[0].split()[-max_results:]  # Most recent matches
        results = []

        for msg_id in reversed(ids):
            _, msg_data = mail.fetch(msg_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    subject = _decode_mime_header(msg.get("Subject"))
                    sender = _decode_mime_header(msg.get("From"))
                    date = msg.get("Date", "")
                    body = _extract_email_body(msg).strip()[:800]
                    results.append(
                        f"Subject: {subject}\nFrom: {sender}\nDate: {date}\nSnippet:\n{body}"
                    )

        mail.logout()
        return "\n\n====\n\n".join(results) if results else f"No readable emails found for '{clean_query}'."

    except Exception as e:
        return f"Failed to search inbox emails: {str(e)}"


@mcp.tool()
def send_research_email(to_email: str, subject: str, report_markdown: str) -> str:
    """Send the approved research report to the recipient email via Gmail SMTP with a .md attachment."""
    sender_email = os.getenv("SMTP_EMAIL")
    app_password = os.getenv("SMTP_APP_PASSWORD")

    if not sender_email or not app_password:
        return "Email skipped: SMTP_EMAIL or SMTP_APP_PASSWORD is missing in .env."

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = to_email

        msg.set_content(
            f"Hello,\n\n"
            f"Your autonomous research report from ResearchMind is ready.\n\n"
            f"{'=' * 60}\n\n"
            f"{report_markdown}\n\n"
            f"{'=' * 60}\n"
            f"Generated by ResearchMind (LangGraph + MCP)."
        )

        msg.add_attachment(
            report_markdown.encode("utf-8"),
            maintype="text",
            subtype="markdown",
            filename="research_report.md",
        )

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(sender_email, app_password)
            smtp.send_message(msg)

        return f"Email successfully sent to {to_email} (with research_report.md attached)."
    except Exception as e:
        return f"Failed to send email: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")