# Third-party components

This repository's own code is GPL-3.0-or-later (see LICENSE). It does not include the components below. They are installed when you run the setup steps in the README or build the Dockerfile.

| Component | Used for | Licence | Source |
|---|---|---|---|
| eSpeak NG (library and voice data, bundled in the `espeakng-loader` package) | Fallback spoken Hindi read-back | GPL-3.0-or-later. Some files in the project use other licences (for example a 2-clause BSD file, per its README). | https://github.com/espeak-ng/espeak-ng (licence text in COPYING) |
| espeakng-loader | Packages the eSpeak NG library for Python | MIT | https://github.com/thewh1teagle/espeakng-loader |
| Indic Tiny TTS Hindi (model weights and Python package), `sulabhkatiyar/indic-tiny-tts-hindi`, pinned revision 1fb1b108, female voice used | Spoken Hindi read-back, downloaded by `scripts/get_models.py` | Model weights CC-BY-4.0 (credit this model and the AI4Bharat Rasa dataset it was trained on, which is CC-BY-4.0); Python package MIT; its vocoder is the unchanged Vocos `charactr/vocos-mel-24khz` weights, MIT. Not modified here. | https://huggingface.co/sulabhkatiyar/indic-tiny-tts-hindi , https://huggingface.co/datasets/ai4bharat/Rasa |
| NumPy, ONNX Runtime | Run the read-back voice model | BSD-3-Clause (NumPy), MIT (ONNX Runtime), per their package pages | PyPI |
| Vosk (Python package) | Offline speech to text engine | Apache-2.0 | https://github.com/alphacep/vosk-api |
| Vosk small models, Hindi and Indian English | Speech recognition models, downloaded by `scripts/get_models.py` | Apache-2.0, per the model list | https://alphacephei.com/vosk/models |
| Flask, gunicorn | Web server | Each carries its own licence; see the package pages | PyPI |

This repository distributes source only. It publishes no binaries and no Docker images, and the Docker check workflow only builds and starts the image on the runner and does not push it anywhere.

If you distribute a built copy or image of this app, the eSpeak NG library inside it (the version bundled by the installed `espeakng-loader` release) is yours to provide under the GPL: include its licence text and offer the corresponding source for that exact version, as GPL-3.0 section 6 requires. A link to upstream's latest source is not by itself that offer. Check the versions your copy actually contains.
