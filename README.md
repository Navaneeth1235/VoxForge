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
