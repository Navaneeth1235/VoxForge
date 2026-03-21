"""
OpenVoice V2 voice cloning (text -> speech) using a reference voice clip.

Requires:
  - openvoice (from myshell-ai/OpenVoice)
  - melo TTS
  - OpenVoice V2 checkpoints

Usage:
  openvoice_env\\Scripts\\python openvoice_tts.py ^
    --reference "path\\to\\reference.wav" ^
    --text "こんにちは。これはテストです。" ^
    --language JP ^
    --checkpoint_dir "D:\\mp4_to_wav\\openvoice_checkpoints_v2" ^
    --output "D:\\mp4_to_wav\\openvoice_outputs\\geto_ja.wav"
"""

import argparse
import os
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenVoice V2 text-to-speech with voice cloning.")
    parser.add_argument("--reference", required=True, help="Reference speaker audio (wav/mp3).")
    parser.add_argument("--text", required=True, help="Text to synthesize.")
    parser.add_argument("--language", default="JP", help="MeloTTS language code, e.g., JP, EN, ES.")
    parser.add_argument("--checkpoint_dir", required=True, help="Path to extracted checkpoints_v2 folder.")
    parser.add_argument("--output", default="openvoice_output.wav", help="Output WAV path.")
    parser.add_argument("--device", default="cpu", help="Device: cpu or cuda:0")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed (MeloTTS).")
    parser.add_argument("--speaker_key", default=None, help="Optional base speaker key override.")
    args = parser.parse_args()

    try:
        import torch
        from openvoice import se_extractor
        from openvoice.api import ToneColorConverter
        from melo.api import TTS
    except Exception:
        print("Missing dependencies. Please install OpenVoice and MeloTTS first.")
        return 1

    reference = Path(args.reference).expanduser().resolve()
    if not reference.exists():
        print(f"Reference file not found: {reference}")
        return 1

    ckpt_dir = Path(args.checkpoint_dir).expanduser().resolve()
    converter_dir = ckpt_dir / "converter"
    base_ses_dir = ckpt_dir / "base_speakers" / "ses"

    if not converter_dir.exists():
        print(f"Converter checkpoint not found: {converter_dir}")
        return 1

    os.makedirs(Path(args.output).parent, exist_ok=True)

    device = args.device
    tone_color_converter = ToneColorConverter(str(converter_dir / "config.json"), device=device)
    tone_color_converter.load_ckpt(str(converter_dir / "checkpoint.pth"))

    target_se, _ = se_extractor.get_se(str(reference), tone_color_converter, vad=True)

    # Use MeloTTS as the base speaker model
    model = TTS(language=args.language, device=device)
    speaker_ids = model.hps.data.spk2id

    # Pick a base speaker
    if args.speaker_key:
        speaker_key = args.speaker_key
    else:
        # Default to the first available speaker for the selected language
        speaker_key = next(iter(speaker_ids.keys()))

    speaker_id = speaker_ids[speaker_key]
    speaker_key_file = speaker_key.lower().replace("_", "-")
    source_se_path = base_ses_dir / f"{speaker_key_file}.pth"

    if not source_se_path.exists():
        available = sorted(p.stem for p in base_ses_dir.glob("*.pth"))
        print(f"Base speaker embedding not found: {source_se_path}")
        print(f"Available base speakers: {', '.join(available)}")
        return 1

    source_se = torch.load(str(source_se_path), map_location=device)

    tmp_path = Path(args.output).with_suffix(".tmp.wav")
    model.tts_to_file(args.text, speaker_id, str(tmp_path), speed=args.speed)

    # Convert to target tone color
    tone_color_converter.convert(
        audio_src_path=str(tmp_path),
        src_se=source_se,
        tgt_se=target_se,
        output_path=str(Path(args.output)),
        message="@MyShell",
    )

    if tmp_path.exists():
        tmp_path.unlink(missing_ok=True)

    print(f"Done. Output: {Path(args.output).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
