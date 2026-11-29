# SPDX-License-Identifier: GPL-3.0-or-later
import io, os, sys, wave
import pytest

MODEL = os.path.join(os.environ.get("MODEL_DIR", "models"), "indic-tiny-tts-hindi", "onnx", "vocoder.onnx")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))


@pytest.mark.skipif(not os.path.exists(MODEL), reason="read-back voice model not downloaded")
def test_neural_voice_makes_audio():
    import neural_tts
    data = neural_tts.synth_wav("शर्मा जी, 200 रुपये, उधार। सही है?")
    assert data is not None
    with wave.open(io.BytesIO(data)) as w:
        assert w.getnframes() / w.getframerate() > 1.5
