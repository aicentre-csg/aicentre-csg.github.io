#!/usr/bin/env python3
"""
E-mail the JiscMail list about newly added talks, events, news, grants and papers.

Announces new entries and edits to existing ones (unless an entry has
`send_messages: false`). Triggered by .github/workflows/email-notify.yml on pushes to main that change
_data/*.yml. One e-mail is sent per push, covering everything new in it.

Safety:
  * EMAIL_DRY_RUN defaults to TRUE. Only the exact value "false" sends mail.
  * EMAIL_TEST_TO, if set, replaces the real list address (use it for the
    first live test so nothing reaches subscribers).
  * Re-running a workflow run sends the same e-mail again; avoid re-runs.

Environment (all but SMTP_* optional for a dry run):
  SMTP_HOST, SMTP_PORT (default 587), SMTP_USERNAME, SMTP_PASSWORD
  EMAIL_FROM   sender address; it must be allowed to post to the list
  EMAIL_TO     list address, e.g. AICENTRECSG@JISCMAIL.AC.UK
"""

import html
import os
import re
import smtplib
import ssl
import sys
import textwrap
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from new_entries import find_changes, parse_date  # noqa: E402

SITE_URL = "https://aicentre-csg.github.io"
LIST_ID = "AICENTRECSG"
SUBJECT_PREFIX = "[AI Centre@CSG]"
MAX_TEXT = 600

PAGES = {
    "event": ("events.html", "Events"),
    "talk": ("talks.html", "Talks"),
    "news": ("allnews.html", "News"),
    "grant": ("grants.html", "Grants"),
    "paper": ("publications/", "Publications"),
}
SECTION_TITLES = {
    "event": "New event",
    "talk": "New talk",
    "news": "News",
    "grant": "New grant",
    "paper": "New paper",
}


# ── Formatting helpers ───────────────────────────────────────────────────────

def clean(text):
    """Flatten markdown/HTML snippets from the data files to plain text."""
    text = str(text or "")
    text = re.sub(r"<a\s+[^>]*href=['\"]([^'\"]+)['\"][^>]*>(.*?)</a>", r"\2 (\1)", text, flags=re.S)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = html.unescape(text)
    return " ".join(text.split())


def short(text, limit=MAX_TEXT):
    text = clean(text)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def when_str(value, with_time=True):
    """Human date; keeps the clock time exactly as written in the data."""
    parsed = parse_date(value)
    if not parsed:
        return str(value or "").strip()
    text = f"{parsed.day} {parsed:%B %Y}"
    if with_time and "T" in str(value) and (parsed.hour or parsed.minute):
        text += f", {parsed:%H:%M}"
    return text


def wrap(text, indent="  "):
    return textwrap.fill(text, width=76, initial_indent=indent, subsequent_indent=indent)


def lines_for(kind, e):
    """Return (heading, [detail lines]) for one entry."""
    out = []

    def add(label, value):
        if value:
            out.append(f"  {label}: {clean(value)}")

    if kind == "event":
        add("When", when_str(e.get("date")))
        add("Type", str(e.get("type", "")).capitalize())
        add("Speaker", e.get("speaker"))
        add("Where", e.get("location"))
        add("More", e.get("link"))
        if e.get("description"):
            out.append("")
            out.append(wrap(short(e["description"])))
        return clean(e.get("title")), out

    if kind == "talk":
        speaker = clean(e.get("speaker"))
        if e.get("affiliation"):
            speaker = f"{speaker} ({clean(e['affiliation'])})"
        add("When", when_str(e.get("date")))
        add("Speaker", speaker)
        add("Where", e.get("location"))
        add("Host", e.get("host"))
        add("Slides", e.get("slides_link"))
        add("Video", e.get("video_link"))
        if e.get("abstract"):
            out.append("")
            out.append(wrap(short(e["abstract"])))
        return clean(e.get("title")), out

    if kind == "grant":
        add("Funder", e.get("funder"))
        add("Amount", e.get("amount"))
        add("Principal investigator", e.get("pi"))
        add("Runs", f"{when_str(e.get('start_date'), False)} to {when_str(e.get('end_date'), False)}")
        add("More", e.get("link"))
        if e.get("description"):
            out.append("")
            out.append(wrap(short(e["description"])))
        return clean(e.get("title")), out

    if kind == "paper":
        venue = e.get("book") or e.get("journal") or e.get("conference") or ""
        add("Authors", e.get("authors"))
        add("Published in", venue)
        add("Link", (e.get("link") or {}).get("url"))
        if e.get("description"):
            out.append("")
            out.append(wrap(short(e["description"])))
        return clean(e.get("title")), out

    # news: a single paragraph (bold lead-in first, links kept in brackets)
    return short(e.get("headline"), 800), []


FIELD_LABELS = {"date": "When", "start_date": "Start", "end_date": "End", "link": "Link"}
HIDE_FIELDS = {"description", "abstract", "headline"}
LABELS = {"event": "Event", "talk": "Talk", "news": "News", "grant": "Grant", "paper": "Paper"}


def change_lines(changes):
    out = []
    for field, old, new in changes:
        label = FIELD_LABELS.get(field, field.replace("_", " ").capitalize())
        if field in ("date", "start_date", "end_date"):
            old, new = when_str(old) or "-", when_str(new) or "-"
        elif field in HIDE_FIELDS:
            out.append(f"  {label}: changed")
            continue
        else:
            old, new = clean(old) or "-", clean(new) or "-"
        out.append(f"  {label}: {old}  ->  {new}")
    return out


def subject_for(new, updated):
    items = [(k, e, False) for k, es in new.items() for e in es]
    items += [(k, e, True) for k, es in updated.items() for e, _ in es]
    if len(items) == 1:
        kind, entry, is_upd = items[0]
        title = lines_for(kind, entry)[0]
        prefix = "Updated " if is_upd else ""
        return f"{SUBJECT_PREFIX} {prefix}{LABELS[kind]}: {title}"[:150]
    return f"{SUBJECT_PREFIX} {len(items)} updates"


def body_for(new, updated):
    parts = ["Dear all,", "", "Here is what's new at the AI Centre@CSG.", ""]
    for kind in ("event", "talk", "news", "grant", "paper"):
        for entry in new.get(kind, []):
            heading, details = lines_for(kind, entry)
            parts.append(f"{SECTION_TITLES[kind]}: {heading}" if kind != "news" else heading)
            parts.extend(details)
            parts.append("")
    for kind in ("event", "talk", "news", "grant", "paper"):
        for entry, changes in updated.get(kind, []):
            heading, details = lines_for(kind, entry)
            parts.append(f"UPDATED {LABELS[kind].lower()}: {heading}")
            parts.append("Changes:")
            parts.extend(change_lines(changes))
            parts.append("Details now:")
            parts.extend(details)
            parts.append("")
    kinds = set(new) | set(updated)
    pages = [f"  {label}: {SITE_URL}/{page}" for kind, (page, label) in PAGES.items() if kind in kinds]
    parts.append("More on our website:")
    parts.extend(pages or [f"  {SITE_URL}"])
    parts.extend([
        "",
        "--",
        "AI Research Centre, City St George's, University of London",
        f"You receive this as a subscriber of {LIST_ID}@JISCMAIL.AC.UK. To change how you "
        "receive mail (for example a digest) or to unsubscribe, visit",
        f"https://www.jiscmail.ac.uk/cgi-bin/wa-jisc.exe?SUBED1={LIST_ID}",
    ])
    return "\n".join(parts) + "\n"


# ── Sending ──────────────────────────────────────────────────────────────────

def send(subject, body):
    dry_run = os.environ.get("EMAIL_DRY_RUN", "true").strip().lower() != "false"
    sender = os.environ.get("EMAIL_FROM", "").strip()
    recipient = (os.environ.get("EMAIL_TEST_TO", "").strip()
                 or os.environ.get("EMAIL_TO", "").strip())

    print(f"EMAIL_DRY_RUN={dry_run}  from={sender or '(unset)'}  to={recipient or '(unset)'}")
    if dry_run:
        print(f"--- DRY RUN: not sending ---\nSubject: {subject}\n\n{body}")
        return

    host = os.environ.get("SMTP_HOST", "").strip()
    username = os.environ.get("SMTP_USERNAME", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "")
    port = int(os.environ.get("SMTP_PORT", "587") or "587")
    if not (host and username and password and sender and recipient):
        sys.exit("Live sending needs SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, "
                 "EMAIL_FROM and EMAIL_TO (or EMAIL_TEST_TO). Nothing sent.")

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=False)
    msg["Message-ID"] = make_msgid(domain=sender.split("@")[-1])
    msg.set_content(body)

    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=60) as smtp:
            smtp.login(username, password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=60) as smtp:
            smtp.starttls(context=context)
            smtp.login(username, password)
            smtp.send_message(msg)
    print(f"Sent: {subject}")


def main():
    new, updated = find_changes()
    if not new and not updated:
        print("Nothing new or updated to announce - no e-mail sent.")
        return
    send(subject_for(new, updated), body_for(new, updated))


if __name__ == "__main__":
    main()
