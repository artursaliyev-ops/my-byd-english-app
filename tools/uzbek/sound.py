"""Reading lessons, finding speech in them, and Whisper's ear for the spoken language."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

FRAME_S = 0.02
HUSH = 8            # 160 ms below the threshold: speech really stopped
MODEL = "mlx-community/whisper-large-v3-mlx"


def read(path: Path, rate: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(rate), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def quiet_frames(audio: np.ndarray, rate: int) -> np.ndarray:
    """Per 20 ms frame: is it below this lesson's own speech threshold?"""
    n = int(FRAME_S * rate)
    e = np.sqrt((audio[:len(audio) // n * n].reshape(-1, n) ** 2).mean(1))
    db = 20 * np.log10(e + 1e-6)
    return db < max(np.percentile(db, 20) + 6, np.percentile(db, 95) - 35)


def phrases(quiet: np.ndarray) -> list[tuple[float, float]]:
    """Stretches of speech (seconds), split at every hush. Clicks under 0.1 s are left out."""
    out, k = [], 0
    while k < len(quiet):
        if quiet[k]:
            k += 1
            continue
        j = last = k
        while j < len(quiet) and j - last < HUSH:
            if not quiet[j]:
                last = j
            j += 1
        if last - k >= 5:
            out.append((round(k * FRAME_S, 2), round((last + 1) * FRAME_S, 2)))
        k = last + 1
    return out


class Ear:
    """Whisper large-v3 on short clips of one lesson (16 kHz)."""

    RATE = 16000

    def __init__(self, audio: np.ndarray):
        import mlx.core as mx
        from mlx_whisper.tokenizer import get_tokenizer
        from mlx_whisper.transcribe import ModelHolder
        self.audio = audio
        self.model = ModelHolder.get_model(MODEL, mx.float16)
        self.tok = get_tokenizer(True, num_languages=self.model.num_languages)

    def clip(self, a: float, b: float, pad: float = 0.1) -> np.ndarray:
        return self.audio[int(max(0, a - pad) * self.RATE):int((b + pad) * self.RATE)]

    def hear(self, spans) -> list[float]:
        """Spoken language of each span as log odds: > 0 English, < 0 Russian."""
        import mlx.core as mx
        from mlx_whisper.audio import N_FRAMES, log_mel_spectrogram, pad_or_trim
        from mlx_whisper.decoding import detect_language
        out = []
        for k in range(0, len(spans), 16):
            mel = mx.stack([pad_or_trim(log_mel_spectrogram(self.clip(a, b), n_mels=self.model.dims.n_mels, padding=480000),
                                        N_FRAMES, axis=-2) for a, b in spans[k:k + 16]]).astype(mx.float16)
            for p in detect_language(self.model, mel, self.tok)[1]:
                out.append(round(float(np.log((p.get("en", 0) + .01) / (p.get("ru", 0) + .01))), 3))
        return out

    def transcribe(self, a: float, b: float, lang: str, pad: float = 0.1) -> tuple[str, float]:
        """The text of a span, and how sure Whisper is of it (mean log probability)."""
        import mlx_whisper
        r = mlx_whisper.transcribe(self.clip(a, b, pad), path_or_hf_repo=MODEL, language=lang, condition_on_previous_text=False)
        seg = r["segments"]
        return r["text"].strip(), float(np.mean([s["avg_logprob"] for s in seg])) if seg else -9.0

    def breath(self, a: float, b: float) -> float:
        """The quietest moment inside a span, away from its edges."""
        n = int(FRAME_S * self.RATE)
        x = self.audio[int(a * self.RATE):int(b * self.RATE)]
        e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1))
        m = np.convolve(e, np.ones(3) / 3, "same")
        m[:12] = m[-12:] = 9
        return a + (int(np.argmin(m)) + .5) * FRAME_S
