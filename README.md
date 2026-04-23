# AutoStream Assistant

> A revenue-aware conversational agent that turns creator curiosity into qualified leads.

Built with **LangGraph** + **RAG** + **FastAPI** + a premium glassmorphism UI.

---

## What it does

AutoStream Assistant is a **sales + support copilot for content creators**. It:

1. **Classifies intent** across 6 classes (greeting, product inquiry, objection, high intent, lead capture, chitchat)
2. **Answers questions** from a local JSON knowledge base using RAG (plans, features, policies, FAQ)
3. **Recommends plans** with a dynamic Basic/Pro Fit Score based on platform, posting frequency, and stated needs
4. **Handles objections** empathetically with KB-backed responses
5. **Captures leads** after collecting name, email, and platform — calling `mock_lead_capture()` exactly once
6. **Remembers context** across 5–6 turns using LangGraph's MemorySaver
7. **Minimalist UI**: Professional "Nordic Dark" theme using SVG icons (no emojis) and a focused layout.
---

### Architecture Explanation (Assignment Requirement)

For the **Social-to-Lead** workflow, I chose **LangGraph** because social media conversations are rarely linear. Standard DAG (Directed Acyclic Graph) pipelines break when a user jumps between different topics like pricing inquiries, objections, and final sign-up. 

LangGraph’s cyclic **StateGraph** architecture allows the agent to transition dynamically between 7 specialized nodes:
- **IntentClassifier**: Routes the conversation based on user goals.
- **Retriever**: Injects pricing/policy context into the state.
- **SlotFiller**: Extracts lead details (name, email, platform) across multiple turns.
- **PlanRecommender**: Recalculates value scores based on user signals.
- **ResponseGenerator**: Consolidates tokens into a context-aware response.

**State Management**: By using LangGraph's `MemorySaver`, the agent maintains a thread-isolated `ConversationState`. This state accumulates user signals (like "YouTube" or "daily posting") across turns, ensuring the agent never asks the same question twice and provides a consultative, personalized experience.

### WhatsApp Deployment (Assignment Requirement)

To deploy the **AutoStream Assistant** on WhatsApp, I would use a **Webhook-based architecture** integrated with the **Meta WhatsApp Business API**:

1. **Incoming Webhook**: Host a FastAPI endpoint that Meta calls via a POST request whenever a user sends a message. The `from` phone number serves as the LangGraph `session_id` to maintain persistent memory.
2. **Logic Processing**: The webhook extracts the text payload, passes it to our `api/chat` endpoint, and receives the agent’s response (structured via LangGraph).
3. **Outbound API**: Use the Meta `messages` endpoint to send the agent's text back to the user using an access token.
4. **Rich Content**: For AutoStream, I would extend the webhook to parse WhatsApp media (images/videos) to allow users to "submit" content for automated editing analysis directly via the chat.

---

## Setup

### 1. Clone and create virtualenv

```bash
cd Infix_Agent
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY
```

### 4. Run the server

```bash
uvicorn api.server:app --reload --port 8000
```

### 5. Open the UI

Navigate to [http://localhost:8000](http://localhost:8000)

---

## Running Tests

```bash
# All offline tests (no API key required)
python -m pytest tests/test_retriever.py tests/test_lead_flow.py -v

# Intent tests (require OPENAI_API_KEY)
python -m pytest tests/test_intent.py -v

# Full suite
python -m pytest tests/ -v
```

---

## Project Structure

```
Infix_Agent/
├── agent/
│   ├── graph.py              # LangGraph StateGraph
│   ├── state.py              # ConversationState TypedDict
│   ├── tools.py              # mock_lead_capture()
│   └── nodes/
│       ├── intent_classifier.py
│       ├── retriever.py
│       ├── slot_filler.py
│       ├── response_generator.py
│       ├── plan_recommender.py
│       ├── lead_validator.py
│       └── tool_node.py
├── knowledge_base/
│   ├── autostream_kb.json    # Plans, features, policies, FAQ
│   └── loader.py             # KB retriever
├── prompts/
│   ├── intent_prompt.txt
│   ├── response_prompt.txt
│   └── slot_prompt.txt
├── api/
│   └── server.py             # FastAPI app
├── ui/
│   ├── index.html            # Glassmorphism chat UI
│   ├── style.css
│   └── app.js
├── tests/
│   ├── test_intent.py
│   ├── test_retriever.py
│   └── test_lead_flow.py
├── demo/
│   └── demo_script.md        # 6-turn demo walkthrough
├── requirements.txt
└── .env.example
```

---

## API

| Endpoint | Method | Description |
|---|---|---|
| `/api/chat` | POST | Send a message, get a response |
| `/api/session/{id}` | GET | Inspect session state |
| `/api/leads` | GET | List captured leads |
| `/` | GET | Serve chat UI |

### Example

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "demo-123", "message": "What are your pricing plans?"}'
```

```json
{
  "session_id": "demo-123",
  "response": "AutoStream has two plans...",
  "intent": "product_inquiry",
  "fit_scores": {"Basic": 50, "Pro": 50},
  "lead_captured": false,
  "slots": {"name": null, "email": null, "platform": null}
}
```

---

## Knowledge Base

The local KB (`knowledge_base/autostream_kb.json`) covers:
- **Plans**: Basic ($29/mo) and Pro ($79/mo) with full feature details
- **Features**: AI captions, 4K export, analytics, templates, multi-platform
- **Policies**: Refunds, cancellations, trial, upgrade/downgrade, support SLAs
- **FAQ**: 10 common creator questions with structured answers

No vector database needed. The retriever uses specific keyword scoring (as requested in the assignment mission) for fast, dependency-light retrieval at this KB scale.

### Mandatory Assignment KB Details:
- **Basic Plan**: $29/mo, 10 videos, 720p resolution.
- **Pro Plan**: $79/mo, Unlimited videos, 4K resolution, AI captions.
- **Policies**: No refunds after 7 days; 24/7 support (Pro only).

---

## Demo Flow

See [`demo/demo_script.md`](demo/demo_script.md) for the exact 6-turn walkthrough used in the evaluation demo.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent Framework | LangGraph 0.2.x |
| LLM | Groq Llama 3.3 |
| RAG | Custom JSON retriever |
| API | FastAPI + uvicorn |
| UI | HTML/CSS/JS (Minimalist "Nordic Dark" mode) |
| Memory | LangGraph MemorySaver (per session_id) |
