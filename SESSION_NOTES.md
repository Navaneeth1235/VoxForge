# Session Notes (Audio Processing Worklog)

This file summarizes everything we did and the issues we hit so far, in chronological order.

## 1) Coqui TTS (XTTS v2) setup and failure
- Ran `python main.py` which attempted to load `tts_models/multilingual/multi-dataset/xtts_v2`.
- Model downloaded successfully.
- Crash:
  - `ImportError: cannot import name 'BeamSearchScorer' from 'transformers'`
  - Root cause: `transformers` 5.x incompatible with Coqui TTS.
- Attempted to install a compatible Transformers version (`transformers<5`), but pip needed internet access; user later interrupted the run.

## 2) Created background music removal script
- Added `remove_background_music.py` using Demucs CLI (vocal isolation).
- Usage:
  - `env\Scripts\python remove_background_music.py --input "Kenny_s1.wav" --output_dir outputs`
  - `env\Scripts\python remove_background_music.py --input "Kenny s2.wav" --output_dir outputs`

## 3) Created speaker extraction script
- Added `extract_single_voice.py` to do speaker diarization.
- Features:
  - Single speaker extraction (longest speaker by default).
  - `--all` to output each speaker as separate WAV files.
- Requires: `pyannote.audio`, Hugging Face token, and gated model access acceptance.

## 4) Diarization dependency problems
- `pyannote.audio` 4.x + TorchCodec caused errors on Windows (FFmpeg/TorchCodec DLL load failure).
- Switched to `pyannote.audio<3` to avoid TorchCodec issues.
- Downgrading caused dependency conflicts and required:
  - `numpy<2` (NumPy 2.x incompatible with older compiled wheels).
  - `huggingface-hub<0.22` (because older pyannote uses `use_auth_token`).
- Created separate `diarize_env` to isolate dependencies.

## 5) Gated Hugging Face models (manual acceptance required)
- Had to accept terms for multiple gated models:
  - `pyannote/speaker-diarization`
  - `pyannote/segmentation`
- Also earlier accepted:
  - `pyannote/speaker-diarization-3.1`
  - `pyannote/segmentation-3.0`

## 6) API mismatch fix for pyannote 2.x
- Adjusted pipeline to: `pyannote/speaker-diarization@2.1`
- Kept `use_auth_token` for compatibility with older `huggingface-hub`.

## 7) Windows symlink errors
- On Windows, SpeechBrain tried to create symlinks and failed:
  - `OSError: [WinError 1314] A required privilege is not held by the client`
- Fix: run PowerShell as Administrator or enable Developer Mode.
- Also set:
  - `HF_HUB_DISABLE_SYMLINKS=1`
  - `HF_HUB_DISABLE_SYMLINKS_WARNING=1`
  - This helps Hugging Face cache but not SpeechBrain’s internal symlink usage.

## 8) Diarization ran successfully
- `extract_single_voice.py --all` worked.
- Example outputs:
  - `SPEAKER_00.wav`, `SPEAKER_01.wav`, `SPEAKER_02.wav`, `SPEAKER_03.wav`

## 9) Background music removal (Demucs) issues
- Initial error:
  - NumPy 2.x incompatibility with `torchaudio`
  - FFmpeg missing
- Installed `numpy<2` in `env` to fix NumPy errors.
- Demucs then failed with:
  - `RuntimeError: unsupported operation... Please clone() the tensor`
  - Likely Torch/Demucs version mismatch.
- FFmpeg still missing:
  - `where ffmpeg` returned nothing.

## 10) Current plan (user)
- Use the diarized `SPEAKER_*.wav` files as input to `remove_background_music.py`.
- Then use the cleaned outputs to train/run the model in `main.py`.

## 11) Added ASR transcription script
- Added `transcribe_asr.py` (faster-whisper).
- Purpose: generate `.txt` and `.srt` transcripts from audio.
- Reminder: must run with the same env where `faster-whisper` is installed.

## 12) XTTS fine-tuning demo setup (CPU-only)
- Created `xtts_train_env`.
- Installed TTS + dependencies.
- Fixed `transformers` incompatibility by pinning to `transformers==4.36.2`.
- Gradio demo needed `gradio==3.50.2`.
- Patched `TTS/demos/xtts_ft_demo/xtts_demo.py` to add `demo.queue()` so the UI launches.
- Demo running at local URL `http://127.0.0.1:5003` (avoid public share uploads).
- UI upload of large files is flaky; local URL recommended.

## 13) OpenVoice decision
- User chose OpenVoice (inference-only voice cloning) because fine-tuning was too heavy.
- Added `openvoice_tts.py` script (requires OpenVoice repo + checkpoints_v2 + MeloTTS).
- OpenVoice is inference-only (no trainable model saved).

## 14) XTTS inference fixes
- `main.py` updated with raw string paths for `speaker_wav` to avoid `\v` escape issues.
- XTTS inference now runs with `torch==2.5.1` to avoid PyTorch 2.6 weights_only error.

## Current state summary
- `env` is now dependency-conflicted:
  - Torch/torchaudio and soundfile versions changed by pyannote installs.
  - Coqui TTS still broken (transformers/torch/pandas/numpy incompatibilities).
- `diarize_env` is the stable place for speaker diarization.
- Demucs needs:
  - FFmpeg installed and on PATH.
  - Clean environment or upgraded torch/demucs to avoid the clone() error.

## Tokens security
- Hugging Face tokens were pasted in the console/chat.
- Recommendation: revoke those tokens and create new ones.

## What still needs doing
- For TTS (XTTS v2): install `transformers<5` in a clean or repaired env.
- For Demucs:
  - Install FFmpeg (e.g., `winget install Gyan.FFmpeg`), reopen terminal.
  - Run Demucs in a fresh `demucs_env`.
