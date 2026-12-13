# External API notes: Lyzr, Sarvam, WhatsApp, Telegram

What the agents service relies on, checked against the public docs on 2026-12-13.
The plan asked for `docs/lyzr-notes.md`, but `docs/` belongs to Person D, so the notes live here.
Person D may copy them.

**Nothing below has been called live from this repo.** All tests use mocks. Re-check each item
the first time real keys are used.

## Lyzr (Agent API v3)

- **Chat:** `POST https://agent-prod.studio.lyzr.ai/v3/inference/chat/`
  - header `x-api-key: <LYZR_API_KEY>`
  - body `{user_id, agent_id, session_id, message}`; optional `system_prompt_variables`,
    `filter_variables`, `features`, `provider_overrides`
  - reply text in the top-level `response` field
- **No structured output on REST.** `response_format` exists only in the Python ADK
  (`pip install lyzr-adk`, `from lyzr import Studio`, `agent.run(..., response_format=Model)`
  then `response.structured_output`). We use REST and validate the JSON ourselves with Pydantic
  (`app/intake/agent.py`).
- **Guardrails (RAI):** configured per agent in Studio or the ADK (`create_rai_policy`). We keep our
  own guardrails in code either way (`app/guardrails/checks.py`).
- **SuperFlow / Scheduler:** SuperFlow DAGs exist, but no run API is documented. A scheduler exists
  at `https://scheduler.studio.lyzr.ai` (x-api-key), but its create-body fields are not documented
  clearly enough to rely on. We use APScheduler inside the service instead.
- **How we use it (`app/agents/llm.py`):** session id = `<agent_id>-<sha256(party_id)[:16]>`.
  Lyzr is used only to (a) suggest an Intake JSON, which the rules cross-check, and (b) reword
  a reply that the code already wrote. Any new number or blame word means the reword is
  thrown away. With no key, the `LOCAL` backend returns nothing and the templates are used.

**Studio setup:** for each agent create a Lyzr agent whose instructions are
`packages/prompts/sonasetu_prompts/agents/_common.md` followed by that agent's file
(`intake.md`, `saathi.md`, …). Copy each agent id into `LYZR_AGENT_ID_<NAME>`.

## Sarvam

- **Speech-to-text:** `POST https://api.sarvam.ai/speech-to-text`, multipart `file`, `model`,
  `mode`, `language_code`; header `api-subscription-key`.
  - model `saaras:v4` (`saaras:v3` legacy); modes `transcribe | translate | verbatim | translit | codemix`
  - `language_code=unknown` auto-detects; 30 s limit on the synchronous API; OGG/Opus accepted
  - response `{request_id, transcript, language_code, language_probability}`
  - we use `codemix` (karigars mix Hindi/Kannada/English) and reject audio over 5 MB
- **Text-to-speech:** `POST https://api.sarvam.ai/text-to-speech`, JSON `{text (≤2500 chars),
  language_code, model: bulbul:v3, speaker (e.g. shubh), output_audio_codec, speech_sample_rate}`.
  Response `{request_id, audios:[base64]}`. We ask for Opus at 16000 Hz (Opus needs a rate other than 22050).
- On any failure the user is asked to type the message instead (`app/speech/pipeline.py`).

## WhatsApp Cloud API

- Verification `GET` with `hub.mode=subscribe`, `hub.verify_token`, `hub.challenge` (echo the challenge).
- Every `POST` carries `X-Hub-Signature-256: sha256=<HMAC-SHA256(app_secret, raw body)>`. We
  reject the POST if the signature is missing or wrong, or if no secret is configured.
- Send: `POST https://graph.facebook.com/<ver>/<phone_id>/messages` (text, interactive buttons
  with at most 3 buttons and titles of at most 20 characters, audio, document). Media upload:
  `/<phone_id>/media`. Download takes two steps: `GET /<media_id>`, then the returned URL with
  the same bearer token.
- Free-form replies are allowed only within 24 h of the user's last message. Scheduled Muhurat
  warnings outside that window need an approved **template** (not built yet: see limitations).

## Telegram Bot API (fallback)

- `sendMessage` with `reply_markup.inline_keyboard` (`callback_data` ≤ 64 bytes), `sendVoice`,
  `sendDocument`, `getFile`.
- `setWebhook(secret_token=...)` makes Telegram send `X-Telegram-Bot-Api-Secret-Token`, which we check.
