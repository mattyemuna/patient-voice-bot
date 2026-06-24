"""
get_recordings.py — downloads your Twilio call recordings as MP3 files.

Run this AFTER making calls (recording takes a few seconds to finish processing
once a call ends). Saves each recording to recordings/<timestamp>-<sid>.mp3.

Usage:  python get_recordings.py
"""

import os
import requests
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

account_sid = os.getenv("TWILIO_ACCOUNT_SID")
auth_token = os.getenv("TWILIO_AUTH_TOKEN")

client = Client(account_sid, auth_token)

os.makedirs("recordings", exist_ok=True)

# Pull recent recordings on the account.
recordings = client.recordings.list(limit=50)

if not recordings:
    print("No recordings found yet. Note: recordings take a few seconds to "
          "process after a call ends — try again shortly.")

for rec in recordings:
    # Build a filename from the call time and recording SID.
    stamp = rec.date_created.strftime("%Y%m%d-%H%M%S") if rec.date_created else "unknown"
    filename = f"recordings/{stamp}-{rec.sid}.mp3"

    if os.path.exists(filename):
        print(f"Skipping (already downloaded): {filename}")
        continue

    # The media URL: the recording resource URI + .mp3 extension.
    media_url = f"https://api.twilio.com{rec.uri.replace('.json', '.mp3')}"
    print(f"Downloading {rec.sid} ({rec.duration}s) -> {filename}")

    resp = requests.get(media_url, auth=(account_sid, auth_token))
    if resp.status_code == 200:
        with open(filename, "wb") as f:
            f.write(resp.content)
    else:
        print(f"  Failed ({resp.status_code}) for {rec.sid}")

print("Done.")