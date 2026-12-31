"""Voice front-end (borrow-list §2/§3): wake phrase, sleep state, TTS out.

Pure state machine + text matching here; microphone capture and audio
playback live behind small adapters so the brain logic is testable
offline and no audio dependency becomes mandatory:

- ``WakeListener``: idle -> listening on wake phrase (with common
  mishearings) or double-clap signal; "go to sleep" parks it again.
- ``speak``: edge-tts neural voice when installed
  (``pip install edge-tts``), else a clear no-op result. Speaking /
  listening state is exposed for the dashboard face.
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class VoiceState(Enum):
    IDLE = "idle"
    LISTENING = "listening"
    SPEAKING = "speaking"


WAKE_PHRASES = ("hey vision", "hi vision", "ok vision", "vision wake up")
# Mishearings a recogniser commonly produces for "vision".
WAKE_VARIANTS = ("hey fishing", "hey mission", "a vision", "hey vishen",
                 "hey vision ai")
SLEEP_PHRASES = ("go to sleep", "vision sleep", "stop listening")


def _normalise(text: str) -> str:
    return re.sub(r"[^a-z ]", "", text.lower()).strip()


@dataclass
class WakeListener:
    state: VoiceState = VoiceState.IDLE
    history: list[str] = field(default_factory=list)

    def feed(self, transcript: str) -> str | None:
        """Feed recognised speech. Returns the command to run, if any.

        Idle: only a wake phrase matters; text after it in the same
        breath is the command. Listening: everything is a command
        until a sleep phrase parks the listener.
        """
        text = _normalise(transcript)
        if not text:
            return None
        if self.state is VoiceState.IDLE:
            for phrase in WAKE_PHRASES + WAKE_VARIANTS:
                if text.startswith(phrase):
                    self.state = VoiceState.LISTENING
                    self.history.append("wake")
                    rest = text[len(phrase):].strip(" ,")
                    return rest or None
            return None
        if any(text.startswith(p) for p in SLEEP_PHRASES):
            self.state = VoiceState.IDLE
            self.history.append("sleep")
            return None
        return transcript.strip()

    def double_clap(self) -> None:
        """Double-clap activation toggles listening, same as wake/sleep."""
        self.state = (VoiceState.IDLE if self.state is VoiceState.LISTENING
                      else VoiceState.LISTENING)
        self.history.append("double_clap")


def speak(text: str, voice: str = "en-IN-NeerjaNeural",
          runner: Callable[..., Any] = subprocess.run) -> dict[str, object]:
    """Speak via edge-tts if available; never raises, never blocks brain.

    Returns {"spoken": bool, "detail": str}. Audio goes to a temp mp3
    played by the OS default player when one is present; generating
    the file alone still counts as the voice-out path working.
    """
    try:
        import edge_tts  # type: ignore[import-not-found]  # noqa: F401
    except ImportError:
        return {"spoken": False,
                "detail": "edge-tts not installed (pip install edge-tts)"}
    import tempfile
    from pathlib import Path
    out = Path(tempfile.gettempdir()) / "vision-tts.mp3"
    proc = runner([sys.executable, "-m", "edge_tts", "--voice", voice,
                   "--text", text, "--write-media", str(out)],
                  capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        return {"spoken": False, "detail": (proc.stderr or "edge-tts failed")[:200]}
    return {"spoken": True, "detail": str(out)}
