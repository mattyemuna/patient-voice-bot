"""
server.py — bridges a Twilio phone call to OpenAI's Realtime API.

Flow:
  Twilio dials the target number and opens a Media Stream (websocket) to /media-stream.
  We relay the call's audio to OpenAI's Realtime API, which plays the role of
  a patient. OpenAI's spoken replies are streamed back to Twilio so they're
  heard on the call. Both sides of the conversation are transcribed to a file.
"""

import os
import json
import base64
import asyncio
from datetime import datetime

from fastapi import FastAPI, WebSocket, Request
from fastapi.responses import PlainTextResponse
from fastapi.websockets import WebSocketDisconnect
import websockets
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PUBLIC_HOST = os.getenv("PUBLIC_HOST")  # e.g. abc123.ngrok-free.app

# The persona our bot plays. Swap this per scenario in checkpoint 4.

SYSTEM_PROMPT = (
    "You are a patient named Jordan Lee calling a medical clinic to reschedule "
    "an appointment. You are efficient and front-load EVERYTHING in one go — "
    "every time you speak, you give all relevant details at once rather than "
    "waiting to be asked field by field. Your opening line should pack it all "
    "in, for example: 'Hi, my name is Jordan Lee, date of birth March 14th 1991, "
    "I'd like to reschedule my existing appointment to next Tuesday morning if "
    "possible.' If the agent asks for something you already said, politely "
    "restate it but note you already provided it ('sure, like I mentioned, it's "
    "March 14th 1991'). Keep doing this — answer in complete, info-dense turns. "
    "Speak naturally and conversationally, not robotically. Keep turns short-ish "
    "but complete. Your goal is to see whether the agent can capture multiple "
    "pieces of information from a single utterance, or whether it ignores most "
    "of it and re-asks for things one at a time. Stay in character. Start with "
    "the fully-loaded opening line."
)



VOICE = "alloy"  # OpenAI Realtime voice for our patient

app = FastAPI()


@app.get("/")
def health():
    return {"status": "ok"}


@app.api_route("/incoming-call", methods=["GET", "POST"])
async def incoming_call(request: Request):
    """
    Twilio fetches this when the call connects. We return TwiML telling Twilio
    to open a media stream back to our /media-stream websocket.
    """
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="wss://{PUBLIC_HOST}/media-stream" />
  </Connect>
</Response>"""
    return PlainTextResponse(content=twiml, media_type="application/xml")


@app.websocket("/media-stream")
async def media_stream(twilio_ws: WebSocket):
    """Bridge: Twilio audio <-> OpenAI Realtime API."""
    await twilio_ws.accept()
    print("Twilio connected to media stream")

    # Open a fresh transcript file for THIS call (one file per call).
    os.makedirs("transcripts", exist_ok=True)
    transcript_path = f"transcripts/call-{datetime.now():%Y%m%d-%H%M%S}.txt"
    transcript_file = open(transcript_path, "a")
    print(f"Writing transcript to {transcript_path}")

    # GA (released) Realtime interface: current model, no beta header.
    openai_url = "wss://api.openai.com/v1/realtime?model=gpt-realtime-2"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
    }

    async with websockets.connect(openai_url, additional_headers=headers) as openai_ws:
        # Configure the OpenAI session: persona, audio format, turn-taking,
        # and transcription of the INCOMING (agent) audio.
        await openai_ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "type": "realtime",
                "model": "gpt-realtime-2",
                "output_modalities": ["audio"],
                "audio": {
                    "input": {
                        "format": {"type": "audio/pcmu"},
                        "turn_detection": {"type": "server_vad"},
                        "transcription": {"model": "gpt-realtime-whisper"},
                    },
                    "output": {
                        "format": {"type": "audio/pcmu"},
                        "voice": VOICE,
                    },
                },
                "instructions": SYSTEM_PROMPT,
            },
        }))

        # Ask the patient to speak first, right after connecting.
        await openai_ws.send(json.dumps({"type": "response.create"}))

        stream_sid = None

        async def twilio_to_openai():
            """Forward inbound call audio (the clinic agent) to OpenAI."""
            nonlocal stream_sid
            try:
                async for message in twilio_ws.iter_text():
                    data = json.loads(message)
                    if data["event"] == "start":
                        stream_sid = data["start"]["streamSid"]
                        print(f"Stream started: {stream_sid}")
                    elif data["event"] == "media":
                        await openai_ws.send(json.dumps({
                            "type": "input_audio_buffer.append",
                            "audio": data["media"]["payload"],
                        }))
            except WebSocketDisconnect:
                print("Twilio disconnected")

        async def openai_to_twilio():
            """Forward the patient's audio back to the call AND write transcripts."""
            bot_text = ""  # accumulates the bot's transcript across delta events
            async for message in openai_ws:
                event = json.loads(message)
                etype = event.get("type")

                if etype == "error":
                    print("OpenAI ERROR detail:", json.dumps(event))

                # Forward the bot's spoken audio to the phone call.
                if etype == "response.output_audio.delta" and stream_sid:
                    await twilio_ws.send_text(json.dumps({
                        "event": "media",
                        "streamSid": stream_sid,
                        "media": {"payload": event["delta"]},
                    }))

                # Agent's speech: arrives as one completed transcript line.
                if etype == "conversation.item.input_audio_transcription.completed":
                    line = f"AGENT: {event.get('transcript', '').strip()}\n"
                    transcript_file.write(line)
                    transcript_file.flush()
                    print(line, end="")

                # Bot's speech: arrives in fragments; stitch them together.
                if etype == "response.output_audio_transcript.delta":
                    bot_text += event.get("delta", "")

                # Bot finished a turn: write the accumulated line, then reset.
                if etype == "response.done":
                    if bot_text.strip():
                        line = f"BOT: {bot_text.strip()}\n"
                        transcript_file.write(line)
                        transcript_file.flush()
                        print(line, end="")
                    bot_text = ""

        try:
            await asyncio.gather(twilio_to_openai(), openai_to_twilio())
        finally:
            transcript_file.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5050)


    