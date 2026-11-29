# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Karan Maghudia
"""Offline Hindi read-back voice: Indic Tiny TTS Hindi (female voice), run with ONNX Runtime on the CPU. No key, no internet at run time.
Model weights are CC-BY-4.0 (credit: the model page and the AI4Bharat Rasa dataset, see THIRD_PARTY_NOTICES.md); the vocoder is MIT.
The model files are downloaded by scripts/get_models.py. If they are missing, synth_wav returns None and the app uses the eSpeak voice."""
import io
import os
import sys
import wave

_tts = None
_failed = False


def _load():
    global _tts, _failed
    if _tts is not None or _failed:
        return _tts
    folder = os.path.join(os.environ.get("MODEL_DIR", "/models"), "indic-tiny-tts-hindi")
    try:
        if not os.path.exists(os.path.join(folder, "onnx", "vocoder.onnx")):
            raise FileNotFoundError(folder)
        sys.path.insert(0, folder)
        from indic_tiny_tts import TinyTTSOnnx
        _tts = TinyTTSOnnx.from_pretrained(folder)
    except Exception:  # noqa: BLE001 - any failure means: use the fallback voice
        _failed = True
    return _tts


def synth_wav(text: str):
    """Return WAV bytes (female voice) or None when the model is not available."""
    t = _load()
    if t is None:
        return None
    try:
        wav = t.synthesize(text, voice="female")
        buf = io.BytesIO()
        path = "/tmp/_bk_tts_%d.wav" % os.getpid()
        t.save_wav(wav, path)
        with open(path, "rb") as f:
            data = f.read()
        os.remove(path)
        return data
    except Exception:  # noqa: BLE001
        return None
