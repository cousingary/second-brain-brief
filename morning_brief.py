#!/usr/bin/env python3
"""
second-brain-brief — Daily Intelligence Brief
Queries your personal second brain and emails a synthesized morning briefing.

Usage:
  python3 morning_brief.py              # generate and send
  python3 morning_brief.py --print      # print to terminal only
  python3 morning_brief.py --days 14    # extend lookback period

Cron example (09:31 daily):
  31 9 * * * cd ~/second-brain && venv/bin/python3 morning_brief.py >> ~/logs/morning_brief.log 2>&1
"""

import os
import sys
import argparse
from datetime import datetime

# ---------------------------------------------------------------------------
# Environment — load .env if present, then read all credentials from env vars
# ---------------------------------------------------------------------------

env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    for line in open(env_path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

SUPABASE_URL         = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
OPENAI_API_KEY       = os.environ.get("OPENAI_API_KEY", "")
GEMINI_API_KEY       = os.environ.get("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY    = os.environ.get("ANTHROPIC_API_KEY", "")
GMAIL_USER           = os.environ.get("GMAIL_USER", "")
GMAIL_APP_PASSWORD   = os.environ.get("GMAIL_APP_PASSWORD", "")
BRIEF_TO             = os.environ.get("BRIEF_TO", "")
BRIEF_FROM           = os.environ.get("BRIEF_FROM", GMAIL_USER)
RESEND_API_KEY       = os.environ.get("RESEND_API_KEY", "")

# ---------------------------------------------------------------------------
# from your second brain's memory_engine import supabase, get_decisions, etc.
# ---------------------------------------------------------------------------

# Full implementation: see the second-brain repo or adapt from your own stack.
# Below is the structure — fill in the query and generation logic to match
# your Supabase schema and preferred LLM routing.

DEFAULT_LOOKBACK_DAYS = 7

BRIEF_SECTIONS = [
    "recent_memories",
    "open_decisions",
    "silent_projects",
    "contradictions",
    "synthesis_notes",
]


def get_supabase():
    from supabase import create_client
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)


def query_recent_memories(sb, days: int) -> list[dict]:
    """Pull recent memories from the last N days."""
    from datetime import timedelta, timezone
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    result = (
        sb.table("memories")
        .select("content, project, memory_type, source, created_at, importance")
        .gte("created_at", cutoff)
        .order("created_at", desc=True)
        .limit(60)
        .execute()
    )
    return result.data or []


def query_open_decisions(sb) -> list[dict]:
    """Pull unresolved decisions."""
    try:
        result = (
            sb.table("decisions")
            .select("decision, project, status, context, decided_at")
            .in_("status", ["open", "pending", "revisit"])
            .order("decided_at", desc=True)
            .limit(20)
            .execute()
        )
        return result.data or []
    except Exception:
        return []


def query_contradictions(sb, days: int) -> list[dict]:
    """Pull flagged contradictions or conflicts."""
    try:
        from datetime import timedelta, timezone
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days * 2)).isoformat()
        result = (
            sb.table("memories")
            .select("content, project, created_at")
            .eq("memory_type", "contradiction")
            .gte("created_at", cutoff)
            .limit(10)
            .execute()
        )
        return result.data or []
    except Exception:
        return []


def query_synthesis_notes(sb, days: int) -> list[dict]:
    """Pull recent synthesis/permanent notes."""
    try:
        from datetime import timedelta, timezone
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        result = (
            sb.table("memories")
            .select("content, project, created_at")
            .in_("memory_type", ["synthesis", "permanent_note"])
            .gte("created_at", cutoff)
            .order("created_at", desc=True)
            .limit(15)
            .execute()
        )
        return result.data or []
    except Exception:
        return []


def detect_silent_projects(memories: list[dict], decisions: list[dict]) -> list[str]:
    """Find projects with open decisions but no recent memory activity."""
    from collections import Counter
    active_projects = Counter(m.get("project", "") for m in memories)
    decision_projects = set(d.get("project", "") for d in decisions)
    silent = [p for p in decision_projects if p and active_projects.get(p, 0) == 0]
    return silent


def build_brief_prompt(memories, decisions, contradictions, syntheses, silent_projects, days: int) -> str:
    today = datetime.now().strftime("%A, %B %d, %Y")

    mem_text = "\n".join(
        f"[{m.get('project','?')} | {m.get('memory_type','?')}] {(m.get('content',''))[:200]}"
        for m in memories[:40]
    ) or "No recent memories."

    dec_text = "\n".join(
        f"[{d.get('project','?')} | {d.get('status','?')}] {(d.get('decision',''))[:200]}"
        for d in decisions[:15]
    ) or "No open decisions."

    con_text = "\n".join(
        f"[{c.get('project','?')}] {(c.get('content',''))[:200]}"
        for c in contradictions[:8]
    ) or "No contradictions flagged."

    syn_text = "\n".join(
        f"[{s.get('project','?')}] {(s.get('content',''))[:200]}"
        for s in syntheses[:10]
    ) or "No synthesis notes."

    silent_text = ", ".join(silent_projects) if silent_projects else "None"

    return f"""You are generating a morning intelligence brief for {today}.

This brief draws entirely from the person's second brain — their own captured thoughts, decisions, and observations over the last {days} days.

=== RECENT MEMORIES ({days} days) ===
{mem_text}

=== OPEN DECISIONS ===
{dec_text}

=== CONTRADICTIONS / CONFLICTS ===
{con_text}

=== SYNTHESIS NOTES ===
{syn_text}

=== SILENT PROJECTS (open decisions, no recent activity) ===
{silent_text}

---

Write a morning intelligence brief in these sections:

**What's Active**
The 2-3 things this brain has been most focused on lately. Not a list — a paragraph that names the real center of gravity.

**Decisions Needing Attention**
Which open decisions are aging out? Which need a nudge? Flag any that appear stalled.

**The Contradiction Worth Resolving**
If there's a conflict between two positions or beliefs in the data, name it explicitly. What needs to be reconciled?

**The Signal to Carry Today**
One insight from the recent material that should actively influence how this day is spent or approached.

**What's Going Quiet**
Projects or threads that have open loops but no recent signal. Worth a check-in?

---

Keep it under 600 words. Specific and diagnostic — not encouraging. This is a system monitoring itself.
"""


def generate_brief_gemini(prompt: str) -> str:
    key = GEMINI_API_KEY or os.environ.get("GOOGLE_API_KEY", "")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.7, max_output_tokens=4096),
    )
    return response.text


def generate_brief_anthropic(prompt: str) -> str:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    import anthropic
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def generate_brief(prompt: str) -> str:
    """LLM fallback chain: Gemini Flash → Anthropic Haiku."""
    try:
        return generate_brief_gemini(prompt)
    except Exception as e:
        print(f"  Gemini failed: {e} — falling back to Anthropic")
        return generate_brief_anthropic(prompt)


def send_via_gmail(subject: str, body_html: str, body_text: str):
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    if not GMAIL_USER or not GMAIL_APP_PASSWORD or not BRIEF_TO:
        print("  Email: missing GMAIL_USER, GMAIL_APP_PASSWORD, or BRIEF_TO — skipping.")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = BRIEF_FROM or GMAIL_USER
    msg["To"]      = BRIEF_TO
    msg.attach(MIMEText(body_text, "plain"))
    msg.attach(MIMEText(body_html, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, BRIEF_TO, msg.as_string())
    print(f"  Email sent to {BRIEF_TO}")


def send_via_resend(subject: str, body_html: str):
    import urllib.request
    import json as _json

    if not RESEND_API_KEY or not BRIEF_TO:
        raise RuntimeError("RESEND_API_KEY or BRIEF_TO not set")

    payload = _json.dumps({
        "from": BRIEF_FROM or "brief@yourdomain.com",
        "to": [BRIEF_TO],
        "subject": subject,
        "html": body_html,
    }).encode()

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Content-Type": "application/json",
        },
    )
    urllib.request.urlopen(req, timeout=15)
    print(f"  Email sent via Resend to {BRIEF_TO}")


def deliver_brief(subject: str, brief: str):
    """Try Resend first, fall back to Gmail SMTP."""
    body_html = f"<html><body><div style='font-family:monospace;white-space:pre-wrap;max-width:700px'>{brief.replace('<','&lt;').replace('>','&gt;')}</div></body></html>"
    body_text = brief

    if RESEND_API_KEY:
        try:
            send_via_resend(subject, body_html)
            return
        except Exception as e:
            print(f"  Resend failed: {e} — falling back to Gmail")

    send_via_gmail(subject, body_html, body_text)


def main(days: int = DEFAULT_LOOKBACK_DAYS, print_only: bool = False):
    today_str = datetime.now().strftime("%Y-%m-%d")
    subject   = f"Second Brain Brief — {today_str}"

    print(f"[{today_str}] Generating brief (lookback: {days} days)...")

    sb = get_supabase()

    print("  Querying brain...")
    memories      = query_recent_memories(sb, days)
    decisions     = query_open_decisions(sb)
    contradictions = query_contradictions(sb, days)
    syntheses     = query_synthesis_notes(sb, days)
    silent        = detect_silent_projects(memories, decisions)

    print(f"  memories={len(memories)}, decisions={len(decisions)}, contradictions={len(contradictions)}, silent={len(silent)}")

    prompt = build_brief_prompt(memories, decisions, contradictions, syntheses, silent, days)

    print("  Generating with Gemini Flash...")
    brief = generate_brief(prompt)

    if print_only:
        print("\n" + "=" * 60)
        print(brief)
        print("=" * 60)
        return

    print("  Delivering...")
    deliver_brief(subject, brief)
    print("  Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Second Brain Morning Brief")
    parser.add_argument("--print", dest="print_only", action="store_true", help="Print to terminal instead of sending email")
    parser.add_argument("--days",  type=int, default=DEFAULT_LOOKBACK_DAYS, help="Lookback period in days (default: 7)")
    args = parser.parse_args()
    main(days=args.days, print_only=args.print_only)
