# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Karan Maghudia
"""Offline Hindi speech through the eSpeak NG library (loaded with ctypes, no key, no model download).
eSpeak NG is GPL-3.0-or-later software; it is used as an unmodified library, and its output audio carries no extra licence."""
import ctypes
import io
import os
import wave

_lib = None
_rate = 22050
_chunks = []
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)


def _collect(wav, n, events):
    if wav and n > 0:
        _chunks.append(ctypes.string_at(wav, n * 2))
    return 0


_cb = CB(_collect)


def _load():
    global _lib, _rate
    if _lib is not None:
        return _lib
    path = os.environ.get("ESPEAK_LIB")
    data = os.environ.get("ESPEAK_DATA")
    if not path:
        try:
            import espeakng_loader
            path, data = espeakng_loader.get_library_path(), espeakng_loader.get_data_path()
        except ImportError:
            path = "libespeak-ng.so.1"
    lib = ctypes.CDLL(path)
    rate = lib.espeak_Initialize(1, 0, data.encode() if data else None, 0)  # 1 = AUDIO_OUTPUT_RETRIEVAL
    if rate <= 0:
        raise RuntimeError("espeak init failed")
    _rate = rate
    lib.espeak_SetSynthCallback(_cb)
    lib.espeak_SetVoiceByName(b"hi")
    lib.espeak_SetParameter(1, 140, 0)  # speaking rate, a little slower than default
    _lib = lib
    return lib


def synth_wav(text: str):
    """Return WAV bytes for the text, or None if eSpeak is not available."""
    try:
        lib = _load()
    except (OSError, RuntimeError):
        return None
    del _chunks[:]
    data = text.encode("utf-8") + b"\0"
    lib.espeak_Synth(data, len(data), 0, 0, 0, 1, None, None)  # espeakCHARS_UTF8 = 1
    lib.espeak_Synchronize()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(_rate)
        w.writeframes(b"".join(_chunks))
    return buf.getvalue()
