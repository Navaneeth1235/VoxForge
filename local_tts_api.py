"""
Local XTTS API server (Flask).

Loads XTTS once, uses saved reference voice(s), accepts text and returns audio.

Run:
  env\\Scripts\\python local_tts_api.py

POST /tts
  JSON: { "text": "...", "language": "en" }
  Returns: WAV audio file
"""

import os
import tempfile
from pathlib import Path

from TTS.api import TTS

try:
    from flask import Flask, jsonify, request, send_file, after_this_request
except Exception:
    print("Missing dependency: Flask")
    print("Install it with: env\\Scripts\\python -m pip install flask")
    raise

app = Flask(__name__)

# Default reference voices (override with TTS_SPEAKER_WAVS env var)
DEFAULT_SPEAKER_WAVS = [
    r"D:\mp4_to_wav\outputs\htdemucs\geto's_curse_with_bg\vocals.wav",
    r"D:\mp4_to_wav\outputs\htdemucs\kenny_s2_with_bg\vocals.wav",
    r"D:\mp4_to_wav\outputs\htdemucs\kenny_s1_with_bg\vocals.wav",
]

def _get_speaker_wavs():
    env = os.environ.get("TTS_SPEAKER_WAVS")
    if env:
        return [p.strip() for p in env.split(";") if p.strip()]
    return DEFAULT_SPEAKER_WAVS


print("Loading XTTS model...")
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")
print("XTTS loaded.")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/tts", methods=["POST"])
def tts_endpoint():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    language = data.get("language", "en").strip()

    if not text:
        return jsonify({"error": "text is required"}), 400

    speaker_wavs = _get_speaker_wavs()
    for p in speaker_wavs:
        if not Path(p).exists():
            return jsonify({"error": f"speaker_wav not found: {p}"}), 400

    # Create temp wav file
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    tmp_path = tmp.name
    tmp.close()

    tts.tts_to_file(
        text=text,
        speaker_wav=speaker_wavs,
        language=language,
        file_path=tmp_path,
    )

    @after_this_request
    def cleanup(response):
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        return response

    return send_file(tmp_path, mimetype="audio/wav", as_attachment=True, download_name="output.wav")


if __name__ == "__main__":
    # Local only by default
    app.run(host="127.0.0.1", port=8000, debug=False)
