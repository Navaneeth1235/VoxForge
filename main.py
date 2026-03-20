from TTS.api import TTS

print("Loading model...")
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")

print("Generating speech...")

tts.tts_to_file(
    text="Good night, Gojo Satoru. Let's meet again in the new world.",
    speaker_wav=[
        r"D:\mp4_to_wav\outputs\htdemucs\geto's_curse_with_bg\vocals.wav",
        r"D:\mp4_to_wav\outputs\htdemucs\kenny_s2_with_bg\vocals.wav",
        r"D:\mp4_to_wav\outputs\htdemucs\kenny_s1_with_bg\vocals.wav",
    ],  # multiple files
    language="en",
    file_path="output.wav"
)

print("Done. Check output.wav")

