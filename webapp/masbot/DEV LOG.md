---
## 🧾 Developer Notes — Masbot Design Decision

**Date**: 2025-06-22  
**Project**: CCCUP Chat Assistant (Masbot)  
**Author**: komatsuben  
---

### 🧠 Problem

We aim to support 5,000 users, each sending ~100 messages/day through Masbot. When estimating the cost of using Groq's `llama-4-scout-17b-16e-instruct` model, it totals approximately:

> **$1,125/month**  
> → This is far beyond our acceptable budget.

---

### 🎯 Design Goal

Deliver responsive and helpful replies for user questions via Masbot, **while minimizing API token usage and cost**.

---

### ✅ Decision Summary

We will **simplify** Masbot’s backend by:

1. **Using Groq exclusively** for all responses — no separate FAQ rule matcher.
2. **Limiting Groq’s output length** using prompt constraints to conserve tokens.
3. **Tracking 6-turn message history** in session to provide limited context without bloating prompt size.
4. **Avoiding chat log persistence** — chat history is stored only in session JSON, keeping the system stateless and light.

---

### ⚙️ Architecture

**Backend Logic:**

- `service.py`: Contains the full logic for interacting with Groq API and applying response-length limits.
- `routes/masbot.py`: All `/api/chat` requests are routed here and processed directly through Groq.

**Frontend (ask.js):**

- Submits user messages via `fetch('/api/chat')`
- Displays loading state and shows response from Groq (now always dynamic)

---

### 🛡️ Cost Control Strategy

- **One path only**: No FAQ system — avoids dual logic and complexity.
- **Prompt limiting**: Only recent 6 messages per session included in context.
- **Output limiting**: Restrict token length on Groq completions to minimize cost.
- Future: consider rate limiting by session/IP if abuse detected.

---

### 📌 Future Considerations

- Add fuzzy search for FAQs directly into the frontend as suggestions
- Cache Groq responses for popular questions (e.g., "Kapan lomba dimulai?")
- Explore fine-tuning or lighter models for further cost savings

---
