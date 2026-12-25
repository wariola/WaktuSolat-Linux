"""Pure-Python 2-tone message notification chime WAV synthesizer and non-blocking player."""

from __future__ import annotations

import io
import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Optional

SAMPLE_RATE = 44_100
_NOTES_HZ = (880.0, 1174.66)  # Crisp two-tone message notification beep (A5 -> D6)
_NOTE_OFFSET_S = 0.11
_NOTE_DURATION_S = 0.28
_TOTAL_DURATION_S = 0.44


def generate_chime_wav_bytes() -> bytes:
    total_frames = int(SAMPLE_RATE * _TOTAL_DURATION_S)
    samples = [0.0] * total_frames

    for idx, freq in enumerate(_NOTES_HZ):
        start_frame = int(idx * _NOTE_OFFSET_S * SAMPLE_RATE)
        dur_frames = int(_NOTE_DURATION_S * SAMPLE_RATE)
        attack_frames = max(1, int(0.016 * SAMPLE_RATE))
        for i in range(dur_frames):
            pos = start_frame + i
            if pos >= total_frames:
                break
            t = i / SAMPLE_RATE
            if i < attack_frames:
                env = i / attack_frames
            else:
                decay_t = (i - attack_frames) / max(1, dur_frames - attack_frames)
                env = math.exp(-5.2 * decay_t)
            samples[pos] += 0.26 * env * math.sin(2.0 * math.pi * freq * t)

    pcm = bytearray()
    for val in samples:
        clamped = max(-1.0, min(1.0, val))
        pcm.extend(struct.pack("<h", int(round(clamped * 32767.0))))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(pcm))
    return buf.getvalue()


def ensure_chime_wav(cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / "prayer_chime.wav"
    if not target.is_file() or target.stat().st_size == 0:
        target.write_bytes(generate_chime_wav_bytes())
    return target


def play_notification_chime(cache_dir: Path) -> Optional[str]:
    """Plays the notification chime asynchronously using whichever native Linux audio CLI exists."""
    wav_path = ensure_chime_wav(cache_dir)
    players = (
        ("pw-play", [str(wav_path)]),
        ("paplay", [str(wav_path)]),
        ("canberra-gtk-play", ["-f", str(wav_path)]),
        ("aplay", ["-q", str(wav_path)]),
    )
    for binary, args in players:
        resolved = shutil.which(binary)
        if resolved:
            try:
                subprocess.Popen(
                    [resolved, *args],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return binary
            except OSError:
                continue
    return None
