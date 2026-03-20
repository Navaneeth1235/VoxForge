"""
Remove background music from a WAV file using Demucs (vocal isolation).

Usage:
  env\Scripts\python remove_background_music.py --input input.wav --output_dir outputs

Notes:
  - Requires the "demucs" package. If missing, the script prints install guidance.
  - Produces a "vocals.wav" file (music reduced) in the output directory.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def _check_demucs_installed() -> bool:
    try:
        import demucs  # noqa: F401
        return True
    except Exception:
        return False


def _run_demucs_cli(input_wav: Path, output_dir: Path) -> None:
    # Use the Demucs CLI so it works across versions without API breakage.
    cmd = [
        sys.executable,
        "-m",
        "demucs",
        "-n",
        "htdemucs",
        "--two-stems",
        "vocals",
        "-o",
        str(output_dir),
        str(input_wav),
    ]
    subprocess.check_call(cmd)


def main() -> int:
    parser = argparse.ArgumentParser(description="Remove background music from a WAV file.")
    parser.add_argument("--input", required=True, help="Path to input WAV file.")
    parser.add_argument("--output_dir", default="outputs", help="Directory for output files.")
    args = parser.parse_args()

    input_wav = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()

    if not input_wav.exists():
        print(f"Input file not found: {input_wav}")
        return 1

    if input_wav.suffix.lower() != ".wav":
        print("Please provide a .wav file.")
        return 1

    if not _check_demucs_installed():
        print("Demucs is not installed in this environment.")
        print("Install it with:")
        print("  env\\Scripts\\python -m pip install demucs")
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    _run_demucs_cli(input_wav, output_dir)

    # Demucs outputs to: output_dir/model_name/track_name/vocals.wav
    model_dir = output_dir / "htdemucs"
    track_dir = model_dir / input_wav.stem
    vocals_path = track_dir / "vocals.wav"

    if vocals_path.exists():
        print(f"Done. Vocals file (music reduced): {vocals_path}")
        return 0

    print("Demucs completed, but vocals file was not found. Check output_dir for results.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
