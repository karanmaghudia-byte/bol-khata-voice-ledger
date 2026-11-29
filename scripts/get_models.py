"""Download the offline Vosk speech models (Apache-2.0) into MODEL_DIR. Used by the Dockerfile and for local setup."""
import io, os, sys, urllib.request, zipfile
dest = os.environ.get("MODEL_DIR", "/models")
os.makedirs(dest, exist_ok=True)
for name in ("vosk-model-small-hi-0.22", "vosk-model-small-en-in-0.4"):
    if os.path.isdir(os.path.join(dest, name)):
        continue
    print("downloading", name, flush=True)
    data = urllib.request.urlopen(f"https://alphacephei.com/vosk/models/{name}.zip", timeout=300).read()
    zipfile.ZipFile(io.BytesIO(data)).extractall(dest)
print("models ready in", dest)
