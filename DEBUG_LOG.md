# Build & Debug Log

Bugs encountered while getting the voice bot working end-to-end, and how each was solved.
(These are *our own* setup bugs — separate from the bug report about Pretty Good AI's agent.)

---


### 1. Trial-account restrictions (Twilio)
**Symptom (a):** `The number +1805... is unverified. Trial accounts may only make calls to
verified numbers.`
**Symptom (b):** On verified calls, Twilio played a "press any key to execute your code"
trial message before running our app, and required a keypress.
**Cause:** Twilio trial accounts can only call verified numbers and inject a trial notice.
**Fix:** Verified our own number for testing; will upgrade the Twilio account to call the
assessment line for real.

### 2. Empty PUBLIC_HOST in the stream URL
**Symptom:** Call connected then hung up instantly. Server logged `/incoming-call 200 OK`
but never logged a `/media-stream` connection.
**Cause:** The TwiML returned `<Stream url="wss:///media-stream" />` — the host was missing,
so Twilio had nowhere to connect the media stream.
**Root cause:** `PUBLIC_HOST` in `.env` was blank / had a stray leading space
(`PUBLIC_HOST= crepe-...`), and the server was started before the value was set.
**Fix:** Set `PUBLIC_HOST=<ngrok-host>` with no spaces/quotes, and restart the server so it
re-reads `.env`. Verified by loading `/incoming-call` in a browser and checking the stream URL.

### 3. OpenAI Realtime *beta* API deprecated — `beta_api_shape_disabled`
**Symptom:** Media stream connected, then OpenAI closed it with
`4000 invalid_request_error.beta_api_shape_disabled`. Call dropped after ~3 seconds.
**Cause:** The OpenAI Realtime API Beta was removed (May 12, 2026). Our code used the old
beta interface: the `OpenAI-Beta: realtime=v1` header and the `gpt-4o-realtime-preview` model.
**Fix:** Migrated to the GA interface — removed the beta header, switched the model to
`gpt-realtime-2`, and added `"type": "realtime"` to the session config.

### 4. Bot connected but produced no audio (silent call)
**Symptom:** No errors, `Stream started` logged, call stayed up — but no sound from the bot.
**Cause:** Two GA API shape changes our code didn't match:
  - Audio format config moved to a nested `session.audio.input/output.format` object
    (flat `input_audio_format` / `output_audio_format` are rejected). Correct μ-law type for
    Twilio is `{"type": "audio/pcmu"}`.
  - The audio output event was renamed from `response.audio.delta` to
    `response.output_audio.delta`, so our listener never caught the audio chunks.
**Fix:** Updated the session.update to the nested audio shape, and listened for
`response.output_audio.delta`. Added a temporary debug print of event types to diagnose this.
**Result:** Bot spoke — full voice loop working end-to-end. ✅
