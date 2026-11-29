# Third-party components

This repository's own code is GPL-3.0-or-later (see LICENSE). It does not include the components below. They are installed when you run the setup steps in the README or build the Dockerfile.

| Component | Used for | Licence | Source |
|---|---|---|---|
| eSpeak NG (library and voice data, bundled in the `espeakng-loader` package) | Spoken Hindi read-back | GPL-3.0-or-later. Some files in the project use other licences (for example a 2-clause BSD file, per its README). | https://github.com/espeak-ng/espeak-ng (licence text in COPYING) |
| espeakng-loader | Packages the eSpeak NG library for Python | MIT | https://github.com/thewh1teagle/espeakng-loader |
| Vosk (Python package) | Offline speech to text engine | Apache-2.0 | https://github.com/alphacep/vosk-api |
| Vosk small models, Hindi and Indian English | Speech recognition models, downloaded by `scripts/get_models.py` | Apache-2.0, per the model list | https://alphacephei.com/vosk/models |
| Flask, gunicorn | Web server | Each carries its own licence; see the package pages | PyPI |

This repository distributes source only. It publishes no binaries and no Docker images, and the Docker check workflow only builds and starts the image on the runner and does not push it anywhere.

If you distribute a built copy or image of this app, the eSpeak NG library inside it (the version bundled by the installed `espeakng-loader` release) is yours to provide under the GPL: include its licence text and offer the corresponding source for that exact version, as GPL-3.0 section 6 requires. A link to upstream's latest source is not by itself that offer. Check the versions your copy actually contains.
