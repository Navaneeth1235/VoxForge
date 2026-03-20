import argparse
from pathlib import Path

from moviepy.editor import AudioFileClip


def convert_one(mp4_path: Path, wav_path: Path) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with AudioFileClip(str(mp4_path)) as clip:
        clip.write_audiofile(str(wav_path), codec="pcm_s16le")


def iter_mp4s(path: Path):
    if path.is_file():
        yield path
        return
    yield from sorted(path.glob("*.mp4"))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert MP4 files to WAV."
    )
    parser.add_argument("input", type=Path, help="MP4 file or directory containing MP4s")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output WAV file (if input is a file) or output directory (if input is a directory)",
    )
    args = parser.parse_args()

    input_path = args.input
    if not input_path.exists():
        raise SystemExit(f"Input path not found: {input_path}")

    if input_path.is_file():
        if input_path.suffix.lower() != ".mp4":
            raise SystemExit("Input file must be an .mp4")
        output_path = args.output
        if output_path is None:
            output_path = input_path.with_suffix(".wav")
        elif output_path.suffix.lower() != ".wav":
            raise SystemExit("Output file must be a .wav")
        convert_one(input_path, output_path)
        return 0

    output_dir = args.output if args.output is not None else input_path
    if output_dir.exists() and output_dir.is_file():
        raise SystemExit("Output must be a directory when input is a directory")
    for mp4_path in iter_mp4s(input_path):
        wav_path = output_dir / (mp4_path.stem + ".wav")
        convert_one(mp4_path, wav_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
