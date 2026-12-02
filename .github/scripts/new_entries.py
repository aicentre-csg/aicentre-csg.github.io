#!/usr/bin/env python3
"""
Shared detection of newly added entries in the _data/*.yml files.

Used by the social media poster and by the e-mail notifier so both announce
exactly the same things.

An entry counts as NEW only if its identifying text (title, or headline for
news) is absent from the same file at the commit BEFORE the push. So editing,
re-ordering or re-formatting an existing entry never re-announces it, and a
push that contains several commits is compared as a whole.

An existing entry whose other fields changed (e.g. a talk rescheduled) is
reported as UPDATED by find_changes(). Any entry can opt out of e-mail with
`send_messages: false` (default true); social posts only ever use new entries.

Entries are then filtered so that old material is never announced as news:
  * events and talks dated in the past
  * grants that are not active
  * publications older than MAX_PAPER_AGE_DAYS
  * a file that gains more than MAX_ITEMS_PER_FILE entries at once (treated
    as a bulk import and skipped, with a warning in the log)

Environment:
  BEFORE_SHA   commit before the push (github.event.before). If missing or not
               usable, falls back to HEAD~1 for single-commit pushes.
  AFTER_SHA    commit after the push (default HEAD).
"""

import datetime
import os
import subprocess

import yaml
from dateutil import parser as dateparser

MAX_ITEMS_PER_FILE = int(os.environ.get("MAX_ITEMS_PER_FILE", "10"))
MAX_PAPER_AGE_DAYS = 365
ZERO_SHA = "0" * 40

# kind -> (file name, field that identifies an entry)
SOURCES = {
    "event": ("events.yml", "title"),
    "talk": ("talks.yml", "title"),
    "news": ("news.yml", "headline"),
    "grant": ("grants.yml", "title"),
    "paper": ("publist.yml", "title"),
}


def _git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def _resolve(ref):
    result = _git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return result.stdout.strip() if result.returncode == 0 else None


def baseline_sha():
    """Commit to compare against, or None if no safe baseline exists."""
    before = os.environ.get("BEFORE_SHA", "").strip()
    if before and before != ZERO_SHA and _resolve(before):
        return before
    return _resolve("HEAD~1")


def _key(value):
    return " ".join(str(value or "").split())


def _load_at(ref, path):
    """Parse a YAML file as it was at `ref` ([] if absent or unreadable)."""
    result = _git("show", f"{ref}:{path}")
    if result.returncode != 0:
        return []
    try:
        return yaml.safe_load(result.stdout) or []
    except yaml.YAMLError:
        return []


def _load_now(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or []


def parse_date(value):
    """Best-effort date parse. Returns a naive datetime or None."""
    if not value:
        return None
    try:
        parsed = dateparser.parse(str(value), default=datetime.datetime(2000, 1, 1))
    except (ValueError, OverflowError):
        return None
    return parsed.replace(tzinfo=None)


def _worth_announcing(kind, entry, today):
    if kind in ("event", "talk"):
        when = parse_date(entry.get("date"))
        # Unknown date: do not announce; past: not news.
        return bool(when) and when.date() >= today
    if kind == "grant":
        if str(entry.get("status", "")).lower() == "active":
            return True
        end = parse_date(entry.get("end_date"))
        return bool(end) and end.date() >= today
    if kind == "paper":
        when = parse_date(entry.get("date"))
        if not when:
            return True
        return (today - when.date()).days <= MAX_PAPER_AGE_DAYS
    return True  # news


NOTIFY_FIELD = "send_messages"


def wants_email(entry):
    """Entries are e-mailed unless they say `send_messages: false`."""
    value = entry.get(NOTIFY_FIELD, True)
    return str(value).strip().lower() not in ("false", "no", "0", "off")


def _comparable(entry):
    return {k: _key(v) for k, v in entry.items() if k != NOTIFY_FIELD}


def find_changes(data_dir="_data", today=None):
    """
    Return (new, updated):
      new:     {kind: [entry, ...]}            entries whose key is new
      updated: {kind: [(entry, changes), ...]} entries whose key existed but
               whose content changed; changes is [(field, old, new), ...]
    Both are filtered for announcement-worthiness; kinds with nothing are omitted.
    """
    today = today or datetime.date.today()
    base = baseline_sha()
    if not base:
        print("No usable baseline commit; announcing nothing.")
        return {}, {}
    after = os.environ.get("AFTER_SHA", "").strip() or "HEAD"
    print(f"Comparing {base[:8]} -> {after[:8]}")

    new, updated = {}, {}
    for kind, (filename, key_field) in SOURCES.items():
        path = f"{data_dir}/{filename}"
        old = {}
        for e in _load_at(base, path):
            if isinstance(e, dict) and _key(e.get(key_field)):
                old.setdefault(_key(e.get(key_field)), e)
        current = _load_now(path) if after == "HEAD" else _load_at(after, path)
        added, changed, seen = [], [], set()
        for entry in current:
            if not isinstance(entry, dict):
                continue
            key = _key(entry.get(key_field))
            if not key or key in seen:
                continue
            seen.add(key)
            if key not in old:
                added.append(entry)
                continue
            a, b = _comparable(old[key]), _comparable(entry)
            diffs = [(f, a.get(f, ""), b.get(f, "")) for f in dict.fromkeys([*a, *b]) if a.get(f) != b.get(f)]
            if diffs:
                changed.append((entry, diffs))

        if len(added) + len(changed) > MAX_ITEMS_PER_FILE:
            print(f"[{filename}] {len(added)} new + {len(changed)} changed entries at once (more "
                  f"than {MAX_ITEMS_PER_FILE}); treated as a bulk edit, not announced.")
            continue

        keep_new = [e for e in added if wants_email(e) and _worth_announcing(kind, e, today)]
        keep_upd = [(e, d) for e, d in changed if wants_email(e) and _worth_announcing(kind, e, today)]
        if added or changed:
            print(f"[{filename}] {len(added)} new, {len(changed)} changed; "
                  f"announcing {len(keep_new)} new and {len(keep_upd)} updated.")
        if keep_new:
            new[kind] = keep_new
        if keep_upd:
            updated[kind] = keep_upd
    return new, updated


def find_new_entries(data_dir="_data", today=None):
    """New, announcement-worthy entries only (used by the social poster)."""
    return find_changes(data_dir, today)[0]


if __name__ == "__main__":
    for kind, entries in find_new_entries().items():
        for entry in entries:
            print(f"{kind}: {_key(entry.get(SOURCES[kind][1]))}")
