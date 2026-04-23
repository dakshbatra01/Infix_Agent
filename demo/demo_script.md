# Demo Script — AutoStream Assistant (2–3 min)

A step-by-step walkthrough of the 6-turn conversation flow that demonstrates every evaluated capability.

---

## Setup

```bash
cd Infix_Agent
source venv/bin/activate          # or: conda activate autostream
uvicorn api.server:app --reload --port 8000
# open http://localhost:8000
```

---

## Turn 1 — Product Inquiry → RAG Answer

**User types:**
> "Hi, tell me about AutoStream's pricing plans"

**What happens internally:**
- Intent: `product_inquiry`
- Retriever pulls both plan summaries from KB
- Response Generator produces consultative answer
- Plan Recommender runs (no signals yet → 50/50)

**Expected response:**
> "Hey! AutoStream has two plans designed for different creator journeys:
> - **Basic ($29/mo)**: 10 videos/month, 720p, email support — great for testing workflows.
> - **Pro ($79/mo)**: Unlimited videos, 4K, AI captions, 24/7 live chat — built for creators who post regularly.
> How often do you post content?"

**What to show:** Fit score widget appears at 50/50. Response uses creator-friendly language.

---

## Turn 2 — Signal Collection → Smart Fit Score

**User types:**
> "I post daily on YouTube, mainly long-form content"

**What happens internally:**
- Intent: `product_inquiry` (informational)
- Signal extractor captures: `platform=YouTube`, `posting_frequency=daily`
- Plan Recommender re-runs → Pro score jumps (~85–90%)

**Expected response:**
> "With daily uploads on YouTube, Pro is almost certainly the better fit. Here's why it matters for you: unlimited videos means no monthly cap cutting you off, 4K export keeps your quality competitive, and the AI captions can save you 1–2 hours per video at your volume. Basic would limit you to 10 exports/month. Anything specific you'd like to compare?"

**What to show:** Pro fit bar animates to ~88%, Basic to ~35%.

---

## Turn 3 — Objection Handling → Empathetic RAG Response

**User types:**
> "Why is Pro so expensive compared to Basic?"

**What happens internally:**
- Intent: `objection`
- Retriever fetches pricing + value features context
- Response Generator uses empathetic + value-reframe pattern

**Expected response:**
> "Totally fair question! Here's the value lens: at $79/month with unlimited videos, Pro works out to less than $2.63 per video if you post daily. Basic at $29 with a 10-video cap is actually more expensive per video at your volume. Add AI captions (30+ languages) and 4K export — those alone would cost $50–$100/month from standalone tools. Is the ROI clearer now, or would you like to compare specific features?"

**What to show:** Objection handled factually + empathetically. No pushiness.

---

## Turn 4 — High Intent Detection → Lead Flow Begins

**User types:**
> "Okay, I want to try Pro for my YouTube channel"

**What happens internally:**
- Intent: `high_intent`
- `plan_interest=Pro`, `lead_platform=YouTube` extracted by slot filler
- Response Generator acknowledges intent + asks for name (first missing slot)

**Expected response:**
> "That's a great choice for your YouTube volume! I'd love to get you registered for Pro — it only takes a moment. To start, what's your name?"

**What to show:** Intent badge updates to "high intent". No lead captured yet.

---

## Turn 5 — Slot Collection (Name + Email)

**User types:**
> "I'm Alex, alex.creator@gmail.com"

**What happens internally:**
- Intent: `lead_capture`
- Slot Filler extracts: `lead_name=Alex`, `lead_email=alex.creator@gmail.com`
- Still missing: `lead_platform` (will ask)

**Expected response:**
> "Got it, Alex! Last thing — which platform are you primarily creating for? (YouTube, Instagram, TikTok, etc.)"

**What to show:** Two slots collected, one remaining. Natural single-question pattern.

---

## Turn 6 — Final Slot + Lead Captured (Check)

**User types:**
> "YouTube"

**What happens internally:**
- Intent: `lead_capture`
- Slot Filler: `lead_platform=YouTube`
- All 3 slots present → LeadValidator → **ToolNode fires** → `mock_lead_capture("Alex", "alex.creator@gmail.com", "YouTube")`
- `lead_captured = True` (guard set)
- Server console prints the captured lead JSON

**Expected response:**
> "You're all set, Alex! I've registered your interest in AutoStream Pro. We'll send a confirmation and your free trial access to **alex.creator@gmail.com** shortly. In the meantime, you can explore AutoStream at autostream.io. Is there anything else I can help you with?"

**What to show:**
- Server console output: `(Target) LEAD CAPTURED { name: Alex, email: alex.creator@gmail.com, platform: YouTube }`
- Success banner in the UI
- `GET /api/leads` returns the captured lead

---

## Bonus — Check Session State

```bash
curl http://localhost:8000/api/leads
```

```json
{
  "leads": [
    {
      "name": "Alex",
      "email": "alex.creator@gmail.com",
      "platform": "YouTube",
      "captured_at": "2026-04-22T...",
      "status": "qualified",
      "source": "AutoStream Assistant"
    }
  ],
  "count": 1
}
```

---

## Key Evaluation Points to Call Out

| Criterion | Demonstrated |
|---|---|
| Intent classification (6 classes) | Turns 1–6 |
| RAG from local KB | Turns 1, 2, 3 |
| Consultative plan recommendation | Turns 2, 3 |
| Objection handling | Turn 3 |
| High-intent detection | Turn 4 |
| Slot filling (one at a time) | Turns 4, 5, 6 |
| `mock_lead_capture()` tool call | Turn 6 |
| Memory across 6 turns | Platform remembered from Turn 2 through Turn 6 |
| Plan Fit Score widget | Turns 1–4 |
| Lead captured only once (guard flag) | Turn 6 + verified via `/api/leads` |
