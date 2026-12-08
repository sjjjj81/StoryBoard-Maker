from faster_whisper import WhisperModel
import time

MODEL_DIR = r"D:\CreatedByMe\VideoTranscriber\models"
AUDIO = r"D:\CreatedByMe\VideoTranscriber\test_audio.mp3"

print("Loading Whisper Medium on RTX 2050...")

start = time.time()

model = WhisperModel(
    "medium",
    device="cuda",
    compute_type="int8_float16",
    download_root=MODEL_DIR
)

print(f"Model loaded in {time.time() - start:.2f} seconds")

print("\nStarting transcription...")

start = time.time()

segments, info = model.transcribe(
    AUDIO,
    language="en",
    beam_size=5,
    vad_filter=True,
    word_timestamps=True
)

for segment in segments:
    print(
        f"[{segment.start:.2f}s - {segment.end:.2f}s] "
        f"{segment.text.strip()}"
    )

print(f"\nTranscription completed in {time.time() - start:.2f} seconds")