"""
Extract a single speaker's voice from a WAV file using speaker diarization.

Usage:
  env\\Scripts\\python extract_single_voice.py --input input.wav --output output_speaker.wav
  env\\Scripts\\python extract_single_voice.py --input input.wav --output out.wav --speaker SPEAKER_01
  env\\Scripts\\python extract_single_voice.py --input input.wav --all --output_dir speakers_out

Notes:
  - Requires pyannote.audio and a Hugging Face token.
  - Set HUGGINGFACE_TOKEN env var before running:
      $env:HUGGINGFACE_TOKEN="hf_..."
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np

try:
    import soundfile as sf
except Exception as exc:
    print("Missing dependency: soundfile")
    print("Install it with: env\\Scripts\\python -m pip install soundfile")
    raise SystemExit(1) from exc


def _load_audio_mono(path: Path):
    audio, sr = sf.read(str(path), always_2d=True)
    # Convert to mono by averaging channels if needed.
    if audio.shape[1] > 1:
        audio = audio.mean(axis=1)
    else:
        audio = audio[:, 0]
    return audio, sr


def _pick_longest_speaker(diarization):
    durations = {}
    for turn, _, speaker in diarization.itertracks(yield_label=True):
        durations[speaker] = durations.get(speaker, 0.0) + (turn.end - turn.start)
    if not durations:
        return None
    return max(durations.items(), key=lambda kv: kv[1])[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract one or all speakers from a WAV file.")
    parser.add_argument("--input", required=True, help="Path to input WAV file.")
    parser.add_argument("--output", help="Path to output WAV file (single-speaker mode).")
    parser.add_argument("--speaker", default=None, help="Speaker label to extract (e.g., SPEAKER_00).")
    parser.add_argument("--all", action="store_true", help="Extract all speakers to separate files.")
    parser.add_argument("--output_dir", default="speakers_out", help="Directory for per-speaker outputs.")
    args = parser.parse_args()

    input_wav = Path(args.input).expanduser().resolve()
    output_wav = Path(args.output).expanduser().resolve() if args.output else None
    output_dir = Path(args.output_dir).expanduser().resolve()

    if not input_wav.exists():
        print(f"Input file not found: {input_wav}")
        return 1

    if input_wav.suffix.lower() != ".wav":
        print("Please provide a .wav file.")
        return 1

    token = os.environ.get("HUGGINGFACE_TOKEN")
    if not token:
        print("HUGGINGFACE_TOKEN is not set.")
        print('Set it first: $env:HUGGINGFACE_TOKEN="hf_..."')
        return 1

    try:
        from pyannote.audio import Pipeline
    except Exception as exc:
        print("Missing dependency: pyannote.audio")
        print("Install it with: env\\Scripts\\python -m pip install pyannote.audio")
        return 1

    print("Running speaker diarization...")
    # Use the pyannote.audio 2.1-compatible pipeline.
    pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization@2.1", use_auth_token=token)
    diarization = pipeline({"uri": "audio", "audio": str(input_wav)})

    if args.all:
        print("Extracting all speakers...")
        audio, sr = _load_audio_mono(input_wav)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Collect segments per speaker.
        segments_by_speaker = {}
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            start = max(int(turn.start * sr), 0)
            end = min(int(turn.end * sr), len(audio))
            if end <= start:
                continue
            segments_by_speaker.setdefault(speaker, []).append(audio[start:end])

        if not segments_by_speaker:
            print("No speakers detected.")
            return 1

        for speaker, segments in segments_by_speaker.items():
            if not segments:
                continue
            out_path = output_dir / f"{speaker}.wav"
            sf.write(str(out_path), np.concatenate(segments), sr)
            print(f"Saved: {out_path}")
        return 0

    if not output_wav:
        print("Please provide --output for single-speaker mode or use --all.")
        return 1

    target_speaker = args.speaker or _pick_longest_speaker(diarization)
    if not target_speaker:
        print("No speakers detected.")
        return 1

    print(f"Extracting speaker: {target_speaker}")
    audio, sr = _load_audio_mono(input_wav)

    segments = []
    for turn, _, speaker in diarization.itertracks(yield_label=True):
        if speaker != target_speaker:
            continue
        start = max(int(turn.start * sr), 0)
        end = min(int(turn.end * sr), len(audio))
        if end > start:
            segments.append(audio[start:end])

    if not segments:
        print("No segments found for the selected speaker.")
        return 1

    output_audio = np.concatenate(segments)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_wav), output_audio, sr)

    print(f"Done. Saved: {output_wav}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
