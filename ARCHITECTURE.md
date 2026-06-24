# Architecture

## How the system works

The bot has three small pieces wired around two external services. `call.py` uses
Twilio's REST API to place an outbound call to the test line with recording
enabled. When the call connects, Twilio fetches TwiML from `server.py`'s
`/incoming-call` endpoint, which instructs Twilio to open a bidirectional **media
stream** (a websocket) back to the server. `server.py` then acts as a relay
between two websockets: it forwards the inbound call audio (the clinic agent) to
the **OpenAI Realtime API**, and streams the Realtime model's spoken responses
(the "patient") back onto the call. Because the Realtime API is speech-to-speech,
it handles listening, deciding what the patient says, and speaking in one stateful
connection — including server-side voice-activity detection for natural
turn-taking. The patient's behavior for each scenario is driven entirely by a
system prompt, so testing a new scenario (refill, reschedule, insurance question,
edge case) is just a prompt change. Both sides of the conversation are transcribed
to a per-call file via the Realtime API's transcription events, and `get_recordings.py`
pulls the Twilio-side audio down as MP3s afterward.

## Why these choices

I chose **Twilio + the OpenAI Realtime API** because the challenge gates
submissions on voice quality first, and a single speech-to-speech model gives the
tightest, most natural turn-taking with the least glue code — far better than
stitching together separate speech-to-text, LLM, and text-to-speech steps and
trying to manage the timing myself. Twilio was the natural telephony layer because
it has a documented media-streams path that pairs directly with the Realtime API,
and `ngrok` exposes the local server so I could develop and iterate without
deploying anything. Keeping the three scripts small and separate (place call,
relay/transcribe, fetch recordings) made the system easy to debug call-by-call,
which mattered: the build surfaced a chain of real issues — a deprecated Realtime
*beta* interface, a silent call caused by GA event-name and audio-format changes,
and assorted config bugs — that were much easier to isolate with thin, readable
components. The persona-as-prompt design then made it cheap to run a wide range of
patient scenarios against the agent, which is what produced the bug report.
