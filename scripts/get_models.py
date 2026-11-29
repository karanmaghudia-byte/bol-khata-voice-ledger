"""Download the offline models into MODEL_DIR: Vosk speech to text (Apache-2.0) and the Indic Tiny TTS Hindi read-back voice (CC-BY-4.0).
Used by the Dockerfile and for local setup."""
import io, json, os, sys, urllib.request, zipfile
dest = os.environ.get("MODEL_DIR", "/models")
os.makedirs(dest, exist_ok=True)
for name in ("vosk-model-small-hi-0.22", "vosk-model-small-en-in-0.4"):
    if os.path.isdir(os.path.join(dest, name)):
        continue
    print("downloading", name, flush=True)
    data = urllib.request.urlopen(f"https://alphacephei.com/vosk/models/{name}.zip", timeout=300).read()
    zipfile.ZipFile(io.BytesIO(data)).extractall(dest)

# Read-back voice (optional: if this download fails the app falls back to the eSpeak voice). Pinned to one revision.
TTS_REPO, TTS_REV, TTS_DIR = "sulabhkatiyar/indic-tiny-tts-hindi", "1fb1b108ee6ffb73ee74bd68b283ec13eb39e957", "indic-tiny-tts-hindi"
tts_dest = os.path.join(dest, TTS_DIR)
if not os.path.exists(os.path.join(tts_dest, "onnx", "vocoder.onnx")):
    try:
        info = json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/{TTS_REPO}/revision/{TTS_REV}", timeout=60))
        for f in info["siblings"]:
            name = f["rfilename"]
            if name.endswith(".safetensors") or name.startswith(("assets/", "samples/")):
                continue
            out = os.path.join(tts_dest, name)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as fh:
                fh.write(urllib.request.urlopen(f"https://huggingface.co/{TTS_REPO}/resolve/{TTS_REV}/{name}", timeout=300).read())
        print("read-back voice ready")
    except Exception as e:  # noqa: BLE001
        print("read-back voice download failed, eSpeak fallback will be used:", e)
print("models ready in", dest)
