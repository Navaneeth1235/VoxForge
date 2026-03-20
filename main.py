from TTS.api import TTS

print("Loading model...")
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")

print("Generating speech...")

tts.tts_to_file(
    text="Good night, Gojo Satoru. Let's meet again in the new world.",
    speaker_wav=["outputs/htdemucs/Kenny s2/vocals.wav"],  # 👈 multiple files
    language="en",
    file_path="output.wav"
)

print("Done. Check output.wav")