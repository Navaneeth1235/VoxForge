"""
ASR transcription using faster-whisper (CPU-friendly).

Default:
  - model: small
  - language: ja
  - output: .txt and .srt

Usage:
  env\\Scripts\\python transcribe_asr.py --input input.wav
  env\\Scripts\\python transcribe_asr.py --input input.wav --model tiny --language ja --format txt
  env\\Scripts\\python transcribe_asr.py --input .\\audio_folder --output_dir transcripts
"""

import argparse
from pathlib import Path
from typing import Iterable, List


def _iter_audio_files(path: Path) -> Iterable[Path]:
    if path.is_file():
        yield path
        return
    exts = {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".opus"}
    for p in sorted(path.iterdir()):
        if p.suffix.lower() in exts and p.is_file():
            yield p


def _srt_timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h = ms // 3_600_000
    ms %= 3_600_000
    m = ms // 60_000
    ms %= 60_000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _write_txt(path: Path, text: str) -> None:
    path.write_text(text.strip() + "\n", encoding="utf-8")


def _write_srt(path: Path, segments: List[dict]) -> None:
    lines = []
    for i, seg in enumerate(segments, start=1):
        start = _srt_timestamp(seg["start"])
        end = _srt_timestamp(seg["end"])
        text = seg["text"].strip()
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe audio with faster-whisper.")
    parser.add_argument("--input", required=True, help="Audio file or directory.")
    parser.add_argument("--output_dir", default="transcripts", help="Output directory.")
    parser.add_argument("--model", default="small", help="Model size: tiny/base/small/medium/large-v3.")
    parser.add_argument("--language", default="ja", help="Language code (e.g., ja, en) or leave empty for auto.")
    parser.add_argument("--format", default="txt,srt", help="Comma-separated output formats: txt,srt,json")
    parser.add_argument("--device", default="cpu", help="Device: cpu or cuda.")
    parser.add_argument("--compute_type", default="int8", help="Compute type: int8, int8_float16, float16, float32.")
    parser.add_argument("--beam_size", type=int, default=5, help="Beam size.")
    args = parser.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        from faster_whisper import WhisperModel
    except Exception:
        print("Missing dependency: faster-whisper")
        print("Install it with: env\\Scripts\\python -m pip install faster-whisper")
        return 1

    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
    formats = {f.strip().lower() for f in args.format.split(",") if f.strip()}

    for audio_path in _iter_audio_files(input_path):
        print(f"Transcribing: {audio_path}")
        segments, info = model.transcribe(
            str(audio_path),
            language=args.language or None,
            beam_size=args.beam_size,
        )

        seg_list = []
        full_text = []
        for seg in segments:
            seg_list.append({"start": seg.start, "end": seg.end, "text": seg.text})
            full_text.append(seg.text)

        base = output_dir / audio_path.stem
        if "txt" in formats:
            _write_txt(base.with_suffix(".txt"), "".join(full_text))
        if "srt" in formats:
            _write_srt(base.with_suffix(".srt"), seg_list)
        if "json" in formats:
            import json

            base.with_suffix(".json").write_text(
                json.dumps({"language": info.language, "segments": seg_list}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
