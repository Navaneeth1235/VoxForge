# VoxForge

End-to-end local audio pipeline for:
1) MP4 → WAV conversion  
2) Speaker diarization (split speakers into separate WAVs)  
3) Background music removal (Demucs vocal isolation)  
4) TTS voice cloning/inference with Coqui XTTS v2

This README summarizes what we built, how the pipeline works, and the key issues we solved.

---

## Project Structure

- `convert_mp4_to_wav.py`  
  Convert MP4 files to WAV.
- `extract_single_voice.py`  
  Speaker diarization. Extract one speaker or split all speakers into separate WAVs.
- `remove_background_music.py`  
  Uses Demucs to isolate vocals (music-reduced WAV).
- `main.py`  
  Coqui XTTS v2 inference using speaker WAVs.
- `SESSION_NOTES.md`  
  Detailed work log of everything we did.
- `.gitignore`  
  Ignores venvs, outputs, and `*.wav`.

---

## Environments

We use **separate virtual environments** to avoid dependency conflicts:

### 1) `env` (TTS + MP4→WAV)
Used for Coqui TTS and MoviePy.
- Key packages:
  - `TTS==0.22.0`
  - `torch==2.5.1` / `torchaudio==2.5.1`
  - `transformers<5`
  - `moviepy==1.0.3`

### 2) `diarize_env` (speaker diarization)
Used for `pyannote.audio` (v2.1).
- Key packages:
  - `pyannote.audio==2.1.1`
  - `huggingface-hub<0.22`
  - `torch==1.13.1`
  - `torchaudio==0.13.1`
  - `numpy<2`
- Requires HF token and acceptance of gated models:
  - `pyannote/speaker-diarization`
  - `pyannote/segmentation`
- On Windows, needs **Admin** or **Developer Mode** for symlink permissions.

### 3) `demucs_env` (background music removal)
Used for Demucs.
- Key packages:
  - `demucs==4.0.1`
  - `torch==2.10.0`
  - `torchaudio==2.10.0`
  - `torchcodec==0.10.0`
  - `soundfile`
- Requires **FFmpeg full build** on PATH.

---

## Workflow (End-to-End)

### Step 1: Convert MP4 to WAV
```powershell
env\Scripts\python convert_mp4_to_wav.py "C:\path\to\video.mp4"
```

### Step 2: Split speakers (Diarization)
```powershell
diarize_env\Scripts\activate
$env:HUGGINGFACE_TOKEN="hf_..."
python extract_single_voice.py --input "input.wav" --all --output_dir speakers_out
```
Output: `speakers_out\SPEAKER_00.wav`, `SPEAKER_01.wav`, etc.

### Step 3: Remove background music (Demucs)
```powershell
demucs_env\Scripts\activate
$env:Path += ";C:\ffmpeg\ffmpeg-8.1-full_build\bin"
$env:TORCHAUDIO_USE_SOUNDFILE="1"
demucs_env\Scripts\python remove_background_music.py --input "kenny_s1_with_bg.wav" --output_dir outputs
```
Output: `outputs\htdemucs\<track>\vocals.wav`

### Step 4: XTTS v2 Inference
```powershell
env\Scripts\python main.py
```

`main.py` uses speaker WAVs like:
```python
speaker_wav=[
  r"D:\mp4_to_wav\outputs\htdemucs\geto's_curse_with_bg\vocals.wav",
  r"D:\mp4_to_wav\outputs\htdemucs\kenny_s2_with_bg\vocals.wav",
  r"D:\mp4_to_wav\outputs\htdemucs\kenny_s1_with_bg\vocals.wav",
]
```
Note: Use **raw strings** or forward slashes to avoid `\v` escape issues.

---

## Workflow Map

```mermaid
flowchart TD
  A["MP4 Input"] --> B["convert_mp4_to_wav.py"]
  B --> C["WAV Output"]
  C --> D["extract_single_voice.py (pyannote)"]
  D --> E["Speaker WAVs"]
  E --> F["remove_background_music.py (Demucs)"]
  F --> G["vocals.wav"]
  G --> H["main.py XTTS inference"]
  H --> I["output.wav"]
  G --> J["local_tts_api.py"]
  J --> K["HTTP /tts returns WAV"]
  C --> L["transcribe_asr.py (faster-whisper)"]
  L --> M[".txt / .srt transcripts"]
  C --> N["XTTS fine-tune demo (optional)"]
  N --> O["GPT-encoder checkpoint"]
```

---

## Commands Used (Complete Session Reference)

This section lists the commands we ran during the project so you can reproduce every step.

### General
```powershell
Get-ChildItem
Get-Content requirements.txt
Get-Content main.py
```

### MP4 → WAV
```powershell
env\Scripts\python -m pip install moviepy
env\Scripts\python -m pip install "moviepy==1.0.3"
env\Scripts\python convert_mp4_to_wav.py "C:\Users\navuz\Videos\geto's curse.mp4"
```

### XTTS Inference (local)
```powershell
env\Scripts\python -m pip install "transformers<5"
env\Scripts\python -m pip install "torch==2.5.1" "torchaudio==2.5.1"
env\Scripts\python main.py
```

### XTTS Japanese support (tokenizer)
```powershell
env\Scripts\python -m pip install cutlet unidic-lite
```

### Speaker Diarization (pyannote)
```powershell
python -m venv diarize_env
diarize_env\Scripts\activate
pip install "pyannote.audio<3"
pip install "huggingface-hub<0.22"
$env:HUGGINGFACE_TOKEN="hf_..."
python extract_single_voice.py --input "Kenny_s1.wav" --all --output_dir speakers_out
python extract_single_voice.py --input "Kenny_s1.wav" --output "Kenny_s1_speaker.wav"
python extract_single_voice.py --input "Kenny_s1.wav" --output "Kenny_s1_speaker.wav" --speaker SPEAKER_00
```

### XTTS Fine-tuning Demo (CPU-only)
```powershell
python -m venv xtts_train_env
xtts_train_env\Scripts\activate
pip install --upgrade pip
pip install TTS
pip install "transformers==4.36.2"
pip install "gradio==3.50.2"
python -m TTS.demos.xtts_ft_demo.xtts_demo
```

### Demucs (background music removal)
```powershell
python -m venv demucs_env
demucs_env\Scripts\activate
pip install --upgrade pip
pip install demucs
pip install torch==2.10.0 torchaudio==2.10.0 torchcodec==0.10.0 soundfile
$env:TORCHAUDIO_USE_SOUNDFILE="1"
demucs_env\Scripts\python remove_background_music.py --input "kenny_s1_with_bg.wav" --output_dir outputs
```

### FFmpeg (required for Demucs/TorchCodec)
```powershell
winget install Gyan.FFmpeg
where ffmpeg
Get-Item "C:\ffmpeg\ffmpeg-8.1-full_build.zip" | Select-Object FullName, Length
Get-ChildItem "C:\ffmpeg" -Directory | Select-Object Name
Get-ChildItem "C:\ffmpeg\ffmpeg-8.1-full_build\bin\ffmpeg.exe" -ErrorAction SilentlyContinue
$env:Path += ";C:\ffmpeg\ffmpeg-8.1-full_build\bin"
```

### ASR / Transcription (faster-whisper)
```powershell
xtts_train_env\Scripts\python -m pip install faster-whisper
xtts_train_env\Scripts\python transcribe_asr.py --input "outputs\htdemucs\New folder" --output_dir transcripts
```

### Local XTTS API
```powershell
env\Scripts\python -m pip install flask
env\Scripts\python local_tts_api.py
```

Test the API:
```powershell
$body = @{ text = "こんにちは。これはテストです。"; language = "ja" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8000/tts" -Method Post -Body $body -ContentType "application/json" -OutFile "output.wav"
```

UTF‑8 safe request (recommended for Japanese):
```powershell
chcp 65001
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
$json = '{ "text": "こんにちは。これはテストです。", "language": "ja" }'
$bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
Invoke-RestMethod -Uri "http://127.0.0.1:8000/tts" -Method Post -Body $bytes -ContentType "application/json; charset=utf-8" -OutFile "output.wav"
```

### Git Cleanup (remove WAVs from history)
```powershell
git rm --cached *.wav
git commit -m "remove wavs from repo"
git filter-repo --path-glob "*.wav" --invert-paths --force
git remote add origin https://github.com/Navaneeth1235/VoxForge.git
git push -u origin main --force
```

---

## Concepts & Notes

XTTS is used for **voice‑conditioned inference** (not full fine‑tuning in this pipeline).  
Speaker diarization is handled by **pyannote.audio**, which detects who spoke when.  
Demucs isolates **vocals** from mixed audio to reduce background music.  
faster‑whisper performs **ASR** to create transcripts.  
The local API keeps XTTS loaded and reuses a saved reference voice so you do **not** have to upload samples for each request.

## Key Issues Solved

- **Transformers 5.x incompatibility with Coqui TTS**
  - Fixed by installing `transformers<5`.

- **PyTorch 2.6 weights_only error**
  - Fixed by downgrading to `torch==2.5.1`.

- **Pyannote 3.x + TorchCodec failures on Windows**
  - Switched to `pyannote.audio==2.1.1` + `huggingface-hub<0.22`.

- **Hugging Face gated model access**
  - Accepted terms for `pyannote/speaker-diarization` and `pyannote/segmentation`.

- **Windows symlink errors**
  - Ran PowerShell as Admin or enabled Developer Mode.

- **Demucs failing due to missing FFmpeg / TorchCodec**
  - Installed FFmpeg full build and added to PATH.

- **MoviePy import error**
  - Downgraded to `moviepy==1.0.3` to restore `moviepy.editor`.

- **Huge Git push failures (WAVs in history)**
  - Removed WAVs and added `*.wav` to `.gitignore`.

---

## Notes

Because XTTS uses voice conditioning during inference, no new model is created or saved in this pipeline.  
Fine‑tuning requires a separate training workflow.

---

## Security Reminder

Hugging Face tokens were pasted in terminal during setup.  
**Revoke any exposed tokens and generate a new one.**
