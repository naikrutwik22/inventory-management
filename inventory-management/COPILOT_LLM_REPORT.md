# Conversational LLM Copilot — 23 November 2026

**OpenRouter update:** Nemotron is supported via a separate, fixed OpenRouter
endpoint and `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` configuration. The exact
model is `nvidia/nemotron-3-ultra-550b-a55b:free`. A real provider connection and
function-call probe succeeded after the user configured the key. The earlier
OpenAI-only setup and unavailable-key statements below describe the original
baseline. Eight additional provider/routing/batched-call tests pass (180 total Python tests).
Nemotron does not enforce strict structured output; tool arguments and evidence
references remain validated by the application. No paid model fallback is
configured. The UI discloses OpenRouter/model-provider data sharing and NVIDIA
free-endpoint restrictions against confidential or personal data.


The previous OpenAI integration only forced a single predefined query plan.
It could not synthesize a multi-part answer, explain project architecture, or
use actual conversation messages. The missing API key was a separate blocker:
no live LLM was configured. This upgrade replaces the default planner-only
path with a bounded, multi-step OpenAI function-calling conversation.

## Implemented

- Natural-language answers about the project, workflows, architecture, formulas,
  data separation, forecasting evaluation, troubleshooting and viva preparation.
  Implementation claims use retrieval from `PROJECT_KNOWLEDGE.md`; current stock
  and financial facts use fresh shared services.
- Read-only tools for source metadata, multiple inventory/POS/Favorita queries,
  genuine daily/weekly/monthly forecast fitting and arithmetic on verified
  evidence references. The existing strict query plan is reusable as one tool,
  rather than the entire chatbot. No raw SQL, Mongo operators, executable code,
  arbitrary paths or provider URLs are accepted from the model.
- Server-side numerical placeholders: generated numerical literals are rejected;
  values, dates and product names can be inserted from actual scalar evidence.
  Invalid references and citations are rejected and returned to the model for
  correction. This blocks raw numeric literals and invalid value references;
  qualitative claims and quantities spelled out in words still need evidence
  review. It does not guarantee that every model interpretation is correct.
- Recent user/assistant messages provide conversational context, with a maximum
  of twelve messages and six thousand characters per message. Only user and
  assistant roles are accepted. Prior text is context, not a database. The UI
  stores conversation only in page memory, preserves original retry context,
  and clears it for a new conversation. No browser storage contains API keys.
- Selected UI data source and Favorita storage are enforced. Presentation
  receipts cannot substitute for operational POS forecasting. Synthetic practice
  must be explicitly requested. Missing sources produce limitations, not fake
  values. Each tool result has an evidence ID; the answer shows expandable
  evidence, supporting metrics/tables and tool/query details.
- Real provider connection check via `POST /copilot/connection-check`. This tests
  function calling without sending product data. Missing keys, authentication,
  model access, quota/rate limits, malformed responses and timeouts have clear,
  sanitized messages. A configured key is never called a verified connection.
- Bounded processing: nine provider rounds, at most twelve data tools, a provider
  deadline, bounded responses and bounded evidence. The final round only permits
  finishing. The browser supports timeout, cancellation and stale-response
  protection. Stopping a browser request does not guarantee cancellation of an
  already running synchronous backend/model call; it remains time bounded and
  read-only. Forecast fitting can run until its bounded computation completes.

## Setup and data sharing

Put a valid `OPENAI_API_KEY` in `backend/.env`. Optionally configure `OPENAI_MODEL`
(default `gpt-4.1-mini`, a Chat Completions function-calling model). Restart the
backend and open Copilot → Connect your LLM → Test LLM connection. Never paste
the key into the app chat, commit it or place it in frontend code. The configured
endpoint is fixed to OpenAI HTTPS and does not forward credentials to redirects.

**Changed from the old planner:** questions, recent conversation, selected
product/analytics results and allowlisted project documentation are sent to
OpenAI. This is disclosed in the UI and configuration example. Credentials,
customer contact information and raw receipt objects are not sent by the data
tools. Requests set `store: false`; that flag is not a claim about all provider
retention policies. Avoid entering secrets into conversation text.

Without a key, the app truthfully runs limited local data queries and project
document search. Search excerpts are not presented as AI-generated answers.
If a provider fails during a query, a visibly labelled local fallback is used.
No fake LLM answer or simulated connection success is displayed.

## Verification and limits

**172 Python tests pass**, including 27 new conversation/provider boundary tests,
along with the existing 33 Copilot tests. They exercise real service calculations,
multi-source tool sequences, project retrieval, conversation roles/context,
numeric hallucination rejection and repair, evidence arithmetic, source locking,
forecast granularity/no-write policy, unavailable databases, tool limits,
missing credentials, actual HTTP request shape and sanitized provider errors.
The provider responses in these tests are mocked, deliberately and explicitly.
They do not establish live provider connectivity or real-model answer quality.

The Copilot JavaScript suite checks safe text rendering of model/document input,
conversation history and follow-ups, original-context retry, cancellation,
clearing history and truthful connection checks. Existing forecasting and
analytics suites continue to cover shared business logic.

**Live LLM inference is not verified:** no API key is configured in this
environment. Once a key is supplied, run the connection check and sample project,
combined analytics, source-separation and forecasting conversations before a
professor presentation. A key can incur API usage charges. Operational MongoDB
access remains a separate external requirement; local presentation data is
explicitly sample data. This Copilot has broad project-related language ability
when connected, not unlimited access to arbitrary questions or data.

The implementation follows the OpenAI function-calling contract:
<https://developers.openai.com/api/docs/guides/function-calling>.
