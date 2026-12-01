import asyncio

VOICE_MAP = {
    "en-IN": "en-IN-NeerjaNeural",
    "kn-IN": "kn-IN-SapnaNeural",
}


def _format_rate(speed: float) -> str:
    clamped = max(0.5, min(2.0, float(speed)))
    pct = round((clamped - 1.0) * 100)
    return f"{pct:+d}%"


async def _synthesize_async(text: str, voice: str, rate: str) -> bytes:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice, rate=rate)
    chunks = []
    async for message in communicate.stream():
        if message["type"] == "audio":
            chunks.append(message["data"])
    return b"".join(chunks)


def synthesize_speech(text: str, language: str = "en-IN", speed: float = 1.0) -> bytes:
    """Synthesize text into MP3 audio bytes using Edge neural voices."""
    try:
        import edge_tts  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("Server TTS engine is not installed. Run: pip install edge-tts") from exc

    clean = (text or "").strip()
    if not clean:
        raise ValueError("Text cannot be empty.")

    voice = VOICE_MAP.get(language, VOICE_MAP["en-IN"])
    rate = _format_rate(speed)
    audio = asyncio.run(_synthesize_async(clean[:8000], voice, rate))
    if not audio:
        raise RuntimeError("No audio was generated for the provided text.")
    return audio

