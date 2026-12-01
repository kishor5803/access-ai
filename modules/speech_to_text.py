import importlib


def transcribe_audio(path, language="en"):
    try:
        whisper_mod = importlib.import_module("faster_whisper")
    except ImportError:
        raise RuntimeError("Optional Whisper engine is not installed. Run: pip install faster-whisper")
    # CPU/int8 keeps the model more practical on typical student laptops.
    model = whisper_mod.WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(path, language=language if language in ("en", "kn") else None)
    text = " ".join(segment.text.strip() for segment in segments)
    return {"text": text, "language": info.language, "language_probability": round(info.language_probability, 3)}
