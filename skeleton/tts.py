"""
Provider-agnostic TTS for the VSL pipeline.

Every adapter's `synthesize()` returns the SAME shape — a TTSResult carrying WAV
bytes plus the real `duration_seconds` — no matter how the number was obtained:

  * Gemini returns raw PCM, so duration is exact arithmetic on the byte count.
  * The mock adapter fabricates silence sized to a words-per-second estimate,
    so the whole pipeline (enrich → Remotion) can be tested with no API key.

The Remotion side never learns which provider ran; it only reads duration_seconds.

Select a provider with the TTS_PROVIDER env var ("gemini" | "mock"), or pass one
explicitly to get_tts().
"""

from __future__ import annotations

import io
import os
import re
import time
import wave
from dataclasses import dataclass

# Gemini TTS returns single-channel 16-bit PCM at 24 kHz.
GEMINI_SAMPLE_RATE = 24_000
GEMINI_CHANNELS = 1
GEMINI_SAMPLE_WIDTH = 2  # bytes per sample (16-bit)


@dataclass
class TTSResult:
    wav_bytes: bytes
    duration_seconds: float
    sample_rate: int


def pcm_duration_seconds(pcm: bytes, sample_rate: int, channels: int, sample_width: int) -> float:
    """Exact duration of raw PCM. No decoding needed — it's just sample counting."""
    bytes_per_frame = channels * sample_width
    if bytes_per_frame == 0:
        raise ValueError("channels * sample_width must be > 0")
    frames = len(pcm) / bytes_per_frame
    return frames / sample_rate


def pcm_to_wav(pcm: bytes, sample_rate: int, channels: int, sample_width: int) -> bytes:
    """Wrap raw PCM in a WAV container so Remotion (and any player) can read it."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(sample_width)
        w.setframerate(sample_rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _is_rate_limit(err: Exception) -> bool:
    s = str(err)
    return "429" in s or "RESOURCE_EXHAUSTED" in s


def _retry_delay_seconds(err: Exception, default: float = 20.0) -> float:
    """Pull the server-suggested wait out of a 429, with a small buffer and a cap."""
    s = str(err)
    m = re.search(r"[Rr]etry[^0-9]*([0-9]+(?:\.[0-9]+)?)\s*s", s)
    if m:
        return min(float(m.group(1)) + 2.0, 65.0)
    return default


class GeminiTTS:
    """Google Gemini Flash TTS adapter. Requires GEMINI_API_KEY and google-genai.

    Retries on 429 (free tier is only 3 requests/minute), honoring the delay the
    API returns, so an 8-slide video completes on the free tier — just slowly.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.5-flash-preview-tts",
        voice: str = "Kore",
        max_retries: int = 8,
    ):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not self.api_key:
            raise RuntimeError(
                "GEMINI_API_KEY not set. Add it to your .env, or use TTS_PROVIDER=mock "
                "to exercise the pipeline without a key."
            )
        self.model = model
        self.voice = voice
        self.max_retries = max_retries

    def synthesize(self, text: str, instruction: str | None = None) -> TTSResult:
        # Imported lazily so the mock path needs no google-genai install.
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)
        prompt = f"{instruction.strip()}\n\n{text}" if instruction else text
        config = types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=self.voice)
                )
            ),
        )

        response = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=self.model, contents=prompt, config=config
                )
                break
            except Exception as err:  # noqa: BLE001 - inspect message for rate limit
                if not _is_rate_limit(err) or attempt == self.max_retries:
                    raise
                delay = _retry_delay_seconds(err)
                print(
                    f"[TTS] Rate limited (429). Waiting {delay:.0f}s, then retry "
                    f"{attempt}/{self.max_retries - 1}..."
                )
                time.sleep(delay)

        pcm = response.candidates[0].content.parts[0].inline_data.data
        duration = pcm_duration_seconds(
            pcm, GEMINI_SAMPLE_RATE, GEMINI_CHANNELS, GEMINI_SAMPLE_WIDTH
        )
        wav = pcm_to_wav(pcm, GEMINI_SAMPLE_RATE, GEMINI_CHANNELS, GEMINI_SAMPLE_WIDTH)
        return TTSResult(wav_bytes=wav, duration_seconds=duration, sample_rate=GEMINI_SAMPLE_RATE)


class MockTTS:
    """No-network adapter: emits silence sized to a words-per-second estimate.

    Produces the exact same PCM→duration→WAV path as Gemini, so the enrich step
    and Remotion timing can be verified with zero external dependencies.
    """

    def __init__(self, words_per_second: float = 2.5):
        self.wps = words_per_second

    def synthesize(self, text: str, instruction: str | None = None) -> TTSResult:
        words = max(1, len(text.split()))
        duration = max(1.0, words / self.wps)
        num_samples = int(round(duration * GEMINI_SAMPLE_RATE))
        pcm = b"\x00\x00" * num_samples  # 16-bit silence
        measured = pcm_duration_seconds(
            pcm, GEMINI_SAMPLE_RATE, GEMINI_CHANNELS, GEMINI_SAMPLE_WIDTH
        )
        wav = pcm_to_wav(pcm, GEMINI_SAMPLE_RATE, GEMINI_CHANNELS, GEMINI_SAMPLE_WIDTH)
        return TTSResult(wav_bytes=wav, duration_seconds=measured, sample_rate=GEMINI_SAMPLE_RATE)


def get_tts(provider: str | None = None):
    """Factory. provider defaults to $TTS_PROVIDER, then 'gemini'."""
    provider = (provider or os.environ.get("TTS_PROVIDER") or "gemini").lower()
    if provider == "gemini":
        return GeminiTTS()
    if provider == "mock":
        return MockTTS()
    raise ValueError(f"Unknown TTS provider: {provider!r} (expected 'gemini' or 'mock')")
