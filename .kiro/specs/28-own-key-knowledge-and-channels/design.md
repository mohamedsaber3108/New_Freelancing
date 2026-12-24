# Design: Own key knowledge and channels

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- `ai.UserProviderKey` encrypted with the same pattern as `accounts/mfa.py`, but a separate key env var `USER_KEYS_ENCRYPTION_KEY` with rotation support.
- Adapter call takes a credential object, never a global setting. Redact headers in logs and Sentry.
- Knowledge index uses the existing pgvector search and local embeddings. No new vector database.
- Telegram bot: `aiogram` (MIT) in its own worker with webhook secret check. Text from Telegram is untrusted input.
- Langfuse tracing stays behind its flag and receives redacted text only.
