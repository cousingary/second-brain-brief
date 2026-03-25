# second-brain-brief

**Every morning at 9:31am, your second brain sends you a briefing. It knows what you've been thinking about, what decisions are stale, what contradictions have emerged. It speaks first.**

---

You built a second brain to capture everything. Notes, decisions, insights, signals. Thousands of entries. And then — like every other system — you stopped checking it.

`second-brain-brief` fixes that. It's not a notification. It's not a reminder. It's a brief: a synthesized, diagnostic read of your own thinking, generated fresh each morning from your actual captured data and delivered before you've opened anything else.

It doesn't tell you what to do. It tells you what's *happening* — in your projects, in your thinking, in the gaps between what you intended and what you actually engaged with. It's the difference between having a second brain and *using* one.

---

## What the Brief Contains

Each morning's email includes:

- **What's Active** — the real center of gravity in your recent thinking, not a list
- **Decisions Needing Attention** — open decisions that are aging out or stalled
- **The Contradiction Worth Resolving** — where two positions in your notes conflict
- **The Signal to Carry Today** — one insight from recent data that should influence the day
- **What's Going Quiet** — projects with open loops but no recent signal

---

## Architecture

```
[Supabase Second Brain]
      |
      | memories, decisions, synthesis notes
      v
[1] BRAIN QUERY     — recent memories, open decisions, contradictions, synthesis notes
      v
[2] SILENCE SCAN    — detect projects with open decisions but no recent activity
      v
[3] BRIEF GENERATION — Gemini Flash synthesizes everything into a diagnostic brief
      |                 (falls back to Anthropic Haiku if Gemini fails)
      v
[4] EMAIL DELIVERY  — Resend API (primary) → Gmail SMTP (fallback)
```

---

## Prerequisites

- A **Supabase second brain** with a `memories` table and optionally a `decisions` table
- **Gemini API key** (Flash model — primary LLM)
- **Anthropic API key** (Haiku fallback — optional but recommended)
- A Gmail account with App Password enabled, or a Resend API key
- Python 3.11+

---

## Installation

```bash
git clone https://github.com/cousingary/second-brain-brief
cd second-brain-brief
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your credentials
```

---

## Running

```bash
# Generate and send the brief
python3 morning_brief.py

# Print to terminal without sending email
python3 morning_brief.py --print

# Extend the lookback window
python3 morning_brief.py --days 14
```

---

## Scheduling

Add to cron for daily delivery:

```cron
31 9 * * * cd ~/second-brain && venv/bin/python3 morning_brief.py >> ~/logs/morning_brief.log 2>&1
```

9:31am — early enough to set the tone, late enough to let the night's ingestion complete.

---

## The LLM Fallback Chain

Brief generation routes through a cost-conscious fallback chain:

1. **Gemini Flash** — fast, cheap, primary. Handles synthesis well.
2. **Anthropic Haiku** — fallback if Gemini fails. Still inexpensive.

The brief is short (under 600 words). The cost per run is negligible. The value-per-dollar is absurd.

---

## The Schema

The script expects:

- `memories` table: `content`, `project`, `memory_type`, `source`, `created_at`, `importance`
- `decisions` table (optional): `decision`, `project`, `status`, `context`, `decided_at`

Memory types recognized: `synthesis`, `permanent_note`, `contradiction`, `goal`. Everything else is treated as a standard memory.

---

## What It Means

Most second brain systems fail in the same way: they're write-only. You put things in, and they disappear. The capture ritual feels productive. The retrieval never happens.

This script inverts the relationship. Your brain reaches out to you. Every morning, before you open email or Slack or a feed, it surfaces what matters — not what's newest, but what needs attention. What's stalled. What contradicts. What you said you cared about and haven't touched.

That's the difference between a knowledge base and a thinking partner.

---

*Part of a personal second brain system. Built for people who capture more than they review.*
