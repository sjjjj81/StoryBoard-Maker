from faster_whisper import WhisperModel

model = WhisperModel(
    "tiny",
    device="cuda",
    compute_type="float16",
    download_root=r"D:\CreatedByMe\VideoTranscriber\models"
)

segments, info = model.transcribe(
    r"D:\CreatedByMe\VideoTranscriber\test_audio.mp3",
    language="en",
    beam_size=5,
    vad_filter=True
)

print("\nTRANSCRIPTION RESULT\n")

for segment in segments:
    print(
        f"[{segment.start:.2f}s - {segment.end:.2f}s] "
        f"{segment.text.strip()}"
    )

print("\nGPU TRANSCRIPTION TEST COMPLETED")