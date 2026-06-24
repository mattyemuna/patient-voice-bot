# Patient Voice Bot — Pretty Good AI Engineering Challenge

An automated voice bot that calls the Pretty Good AI test line, plays a realistic
"patient," and records + transcribes the conversation so the clinic agent can be
evaluated for bugs.

The bot places a real phone call via Twilio, bridges the call audio to OpenAI's
Realtime API (which plays the patient speech-to-speech), and saves a transcript of
both sides plus an audio recording of each call.

---

## How it works (quick version)

1. `call.py` tells Twilio to dial the test line and records the call.
2. When the call connects, Twilio opens a media stream to `server.py`.
3. `server.py` relays the call audio to the OpenAI Realtime API and streams the
   AI patient's speech back onto the call.
4. Both sides of the conversation are transcribed to `transcripts/`.
5. After calls, `get_recordings.py` downloads the audio as MP3s into `recordings/`.

See `ARCHITECTURE.md` for the design and the reasoning behind it.

---

## Requirements

- Python 3.10+
- A **paid** Twilio account (trial accounts can't call the test line) with a
  voice-capable phone number
- An OpenAI account with API credit and access to the Realtime model
- [ngrok](https://ngrok.com) (free) to expose the local server to Twilio

---

## Setup

1. **Clone and enter the repo**
   ```bash
   git clone <your-repo-url>
   cd patient-bot
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy the example file and fill in your real values:
   ```bash
   cp .env.example .env
   ```
   Then edit `.env`:
   - `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` — from console.twilio.com
   - `TWILIO_FROM_NUMBER` — your Twilio number, E.164 format (e.g. `+1...`)
   - `TARGET_NUMBER` — the assessment line, `+18054398008`
   - `OPENAI_API_KEY` — from platform.openai.com
   - `PUBLIC_HOST` — leave blank for now (set after starting ngrok)

   Do **not** commit `.env`; it holds secrets and is gitignored.

4. **Authenticate ngrok** (one time)
   ```bash
   ngrok config add-authtoken <your-ngrok-authtoken>
   ```

---

## Running a call

You need three terminal tabs, all in the project folder with the venv active.

**Tab 1 — start the server**
```bash
source .venv/bin/activate
python server.py
```

**Tab 2 — start ngrok**
```bash
ngrok http 5050
```
Copy the forwarding host (e.g. `abc123.ngrok-free.dev`) from the output.

**Set `PUBLIC_HOST`**: put that host into `.env` (no `https://`, no trailing
slash), then **restart the server** in Tab 1 so it picks up the change
(`Ctrl+C`, then `python server.py`).

> Note: the free ngrok URL changes every time ngrok restarts. If you restart
> ngrok, update `PUBLIC_HOST` and restart the server again.

**Tab 3 — place the call**
```bash
source .venv/bin/activate
python call.py
```
The bot calls the test line and has the conversation automatically. A transcript
is written live to `transcripts/call-<timestamp>.txt`.

**After the call — download the recording**
```bash
python get_recordings.py
```
MP3s land in `recordings/`. (Recordings take a few seconds to process after a
call ends; if one is missing, run it again shortly.)

---

## Choosing a scenario

The patient persona is the `SYSTEM_PROMPT` near the top of `server.py`. To test a
different scenario (refill, reschedule, insurance question, edge case, etc.),
edit that prompt and restart the server before calling. Each scenario used in
testing is described in `BUG_REPORT.md` alongside what it found.

---

## Files

| File | Purpose |
|------|---------|
| `server.py` | Bridges Twilio call audio to the OpenAI Realtime API; writes transcripts |
| `call.py` | Places the outbound call (with recording enabled) |
| `get_recordings.py` | Downloads Twilio call recordings as MP3s |
| `.env.example` | Documents required environment variables |
| `transcripts/` | Saved conversation transcripts (one file per call) |
| `recordings/` | Downloaded call audio (MP3) |
| `BUG_REPORT.md` | Issues found in the clinic agent |
| `ARCHITECTURE.md` | How the system works and why |
| `DEBUG_LOG.md` | Bugs hit while building, and how they were fixed |

---

## Notes

- Telephony + API usage costs a few dollars total for ~10 calls.
- The bot uses the GA OpenAI Realtime interface (`gpt-realtime-2`), with audio in
  `audio/pcmu` (G.711 μ-law) to match Twilio's media stream format.
