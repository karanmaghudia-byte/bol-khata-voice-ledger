# Bol Khata (बोल खाता)

A voice-first credit ledger (udhaar khata) for small shops in India. Theme: Livelihoods and small business.

The shopkeeper taps the mic once and speaks the entry in Hindi, for example
"शर्मा जी ने डेढ़ सौ रुपये का सामान लिया उधार". The app reads it back ("शर्मा जी, 150 रुपये, उधार। सही है?").
The shopkeeper says "हाँ" to save it, or corrects it by voice ("नहीं, दो सौ"). Nothing is saved until the spoken yes.
Then "शर्मा जी का कितना बाकी है" gets a spoken balance. "शर्मा जी ने सौ रुपये दिए" records a payment.

## Run

    docker compose up --build

Docker status: `docker compose build`, `docker compose up` and a spoken test with synthetic audio (`scripts/container_flow.py`) passed on a GitHub-hosted Linux runner for the version before the neural read-back voice was added (see the Docker check workflow runs under the Actions tab). The Docker check runs again on every push; the result for the latest version is shown there. The test confirms both speech models and the Hindi read-back voice are present in the container and that the spoken flow works end to end. It has not been run on Windows, macOS or Docker Desktop, and it does not measure accuracy on real voices. If `docker compose up --build` fails on your machine, run the same steps by hand:

    pip install "flask>=3,<4" vosk gunicorn espeakng-loader numpy onnxruntime
    MODEL_DIR=./models python scripts/get_models.py
    MODEL_DIR=./models python app/server.py

Open http://localhost:3000 in Chrome or Edge and allow the microphone. No API keys and no .env file are needed.
The microphone only works on `localhost` or `https` (a browser rule). If you open it from another machine over plain http,
use the typed fallback box on the page, or put it behind https.

## How this was built

AI-assisted development, during the hackathon, for Karan Maghudia (the entry owner). The repository is new and was not started from a template.

## How it works

- Speech to text: offline Vosk small models (Hindi, Indian English), downloaded during `docker build`. Audio is processed in memory and never stored.
- Optional: "Browser speech (Chrome)" engine in the page uses Chrome's own recogniser (needs internet, no key).
- `app/bolparse.py`: rule-based parser for Hindi number words (डेढ़ सौ, ढाई हज़ार, साढ़े तीन सौ...), Roman Hinglish and English, customer name, and credit / payment / balance intent. Missing name, amount or intent makes the app ask again instead of guessing.
- Confirm step: a draft lives only in memory, is single use (a second "yes" cannot save twice), and only confirmed entries go to SQLite.
- Balance = credit given minus payments received.
- Read-back is spoken by an offline Hindi neural voice (Indic Tiny TTS Hindi, female voice, run on the CPU with ONNX Runtime; model files are downloaded with the speech models). If that model is missing, the app falls back to the offline eSpeak NG voice (robotic), then to the device's own Hindi voice. The text is always shown on screen. The voice is a synthetic voice, not a recording of a person you know; its quality on a real shop counter and on other Hindi sentences has not been measured.

## Tests

    pip install -r requirements-dev.txt
    MODEL_DIR=./models python scripts/get_models.py
    python -m pytest tests

- `tests/test_parser.py`: parser cases.
- `tests/test_behaviours.py`: typed text through the API: name correction, cancel, missing details, duplicate yes, payment larger than the balance, data kept after restart.
- `tests/test_e2e_audio.py`: audio files through speech to text, parse, confirm, correct, balance. The audio is synthetic text-to-speech (`tests/make_audio.py`), so this shows the pipeline works, not accuracy on real voices.
- `tests/browser/e2e.js` and `tests/browser/typed.js`: the spoken flow and the typed fallback box in a browser.
- `tests/test_neural_voice.py`: the read-back voice produces audio (skipped if the voice model is not downloaded).
- `scripts/container_flow.py`: the same spoken flow against a running container; the Docker check workflow runs it.
- `scripts/run_checks.sh` runs the checks in one go.

## Licence

This project's code is licensed under the GNU General Public License, version 3 or (at your option) any later version (GPL-3.0-or-later). The full text is in [LICENSE](LICENSE). You may use, study, change and share it under those terms, including for commercial use, but copies and changed versions you distribute must also be offered under the GPL with their source code. There is no warranty.

The app calls the eSpeak NG library, which is GPL-3.0-or-later (see its [COPYING](https://github.com/espeak-ng/espeak-ng/blob/master/COPYING) and [README](https://github.com/espeak-ng/espeak-ng#license-information)), so this project is released under the same licence. Source for the app is this repository.

## Third-party components

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). This repository does not contain these components. They are installed or downloaded when the app is set up (including by the Dockerfile).

## Known limits

- The tests use synthetic speech. Real-voice accuracy has not been measured.
- Small offline model: accuracy on real voices, noisy shops and mixed Hindi and English is untested and will be worse than on clean synthetic speech. Names are kept as transcribed (Devanagari), so spelling can differ between entries.
- One language flow at a time (Hindi or English). Roman-script Hinglish works in the typed fallback and the Chrome engine only.
- No accounts, no multi-shop support, no reminders in this prototype.
