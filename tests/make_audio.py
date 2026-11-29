"""Generate the synthetic test sentences (needs internet, gTTS and ffmpeg). Real-voice testing is separate."""
import os, subprocess
from gtts import gTTS
D = os.path.join(os.path.dirname(__file__), "audio")
os.makedirs(D, exist_ok=True)
S = {"e1": "शर्मा जी ने डेढ़ सौ रुपये का सामान लिया उधार", "e2": "रमेश ने दो सौ रुपये उधार लिए",
     "e3": "गीता ने पाँच सौ पचास रुपये का सामान उधार लिया", "p1": "शर्मा जी ने सौ रुपये दिए",
     "q1": "शर्मा जी का कितना बाकी है", "y1": "हाँ", "n1": "नहीं दो सौ"}
for k, t in S.items():
    gTTS(t, lang="hi").save(f"{D}/{k}.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{D}/{k}.mp3", "-ar", "16000", "-ac", "1", f"{D}/{k}.wav"], check=True)
    os.remove(f"{D}/{k}.mp3")
