"""
call.py — places one outbound call to the assessment line.

The server (server.py) must already be running, and ngrok must be exposing it,
with PUBLIC_HOST set in your .env. Run this to dial.
"""

import os
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

account_sid = os.getenv("TWILIO_ACCOUNT_SID")
auth_token = os.getenv("TWILIO_AUTH_TOKEN")
from_number = os.getenv("TWILIO_FROM_NUMBER")
target = os.getenv("TARGET_NUMBER")
public_host = os.getenv("PUBLIC_HOST")

client = Client(account_sid, auth_token)

call = client.calls.create(
    to=target,
    from_=from_number,
    url=f"https://{public_host}/incoming-call",
    record=True,  # Twilio records the full call; download later with get_recordings.py
)

print(f"Calling {target} ...")
print(f"Call SID: {call.sid}")
print("Pick up nothing — just listen to the live call in your Twilio console,")
print("or watch the server logs for the conversation.")