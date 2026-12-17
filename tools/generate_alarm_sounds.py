"""Generate the 13 bundled Koala Time alarm sounds.

The sounds are original synthesized tones; no third-party samples are used.
They replace the old ``Sound_01.wav`` ... ``Sound_13.wav`` files and keep the
same names, so alarms and settings continue to work without migration.

Usage:
    venv/Scripts/python.exe tools/generate_alarm_sounds.py
    venv/Scripts/python.exe tools/generate_alarm_sounds.py --output sounds
"""
from __future__ import annotations

import argparse
import math
import struct
import sys
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path

SAMPLE_RATE = 44100
TARGET_PEAK = 0.90
EDGE_FADE = 0.012

# Frequencies of the notes used by the arrangements (equal temperament).
NOTES = {
    "C5": 523.25,
    "D5": 587.33,
    "E5": 659.25,
    "F5": 698.46,
    "G5": 783.99,
    "A5": 880.00,
    "B5": 987.77,
    "C6": 1046.50,
    "E6": 1318.51,
    "G6": 1567.98,
}

# Partials for a soft bell-like timbre. The slightly detuned second partial
# avoids a plain sine-wave sound without making the alarm harsh.
BELL = ((1.0, 1.0), (2.01, 0.34), (3.0, 0.16), (4.20, 0.07))
SOFT = ((1.0, 1.0), (2.0, 0.18), (3.0, 0.06))
BEEP = ((1.0, 1.0), (3.0, 0.20), (5.0, 0.06))


@dataclass(frozen=True)
class Event:
    start: float
    duration: float
    frequency: float
    volume: float = 0.5
    partials: tuple[tuple[float, float], ...] = SOFT
    attack: float = 0.01
    release: float = 0.06
    decay: float = 0.0
    end_frequency: float | None = None


def note(name: str) -> float:
    return NOTES[name]


def chime(
    start: float,
    frequency: float,
    *,
    duration: float = 1.6,
    volume: float = 0.50,
    decay: float = 2.8,
) -> Event:
    return Event(start, duration, frequency, volume, BELL, 0.008, 0.18, decay)


def beep(
    start: float,
    frequency: float,
    *,
    duration: float = 0.20,
    volume: float = 0.52,
) -> Event:
    return Event(start, duration, frequency, volume, BEEP, 0.006, 0.035)


def soft(start: float, frequency: float, *, duration: float = 0.30) -> Event:
    return Event(start, duration, frequency, 0.48, SOFT, 0.012, 0.08)


def sweep(
    start: float,
    start_frequency: float,
    end_frequency: float,
    *,
    duration: float = 1.0,
    volume: float = 0.44,
) -> Event:
    return Event(
        start,
        duration,
        start_frequency,
        volume,
        SOFT,
        0.02,
        0.16,
        0.0,
        end_frequency,
    )


def knock(start: float, frequency: float = 190.0, *, volume: float = 0.62) -> list[Event]:
    """A short low thump plus a quiet click, like a wooden knock."""
    return [
        Event(start, 0.18, frequency, volume, SOFT, 0.004, 0.05, 11.0, frequency * 0.55),
        Event(start, 0.035, 900.0, volume * 0.30, BEEP, 0.002, 0.015),
    ]


def build_sounds() -> dict[str, tuple[list[Event], float]]:
    """Return ``{filename: (events, total_seconds)}`` for all bundled sounds."""
    sounds: dict[str, tuple[list[Event], float]] = {}

    # 01 - soft two-note chime, repeated.
    sounds["Sound_01.wav"] = (
        [
            chime(0.00, note("E5")),
            chime(0.50, note("G5")),
            chime(2.00, note("E5")),
            chime(2.50, note("G5")),
        ],
        4.20,
    )

    # 02 - ascending bells followed by a warm chord.
    sounds["Sound_02.wav"] = (
        [
            chime(0.00, note("C5")),
            chime(0.30, note("E5")),
            chime(0.60, note("G5")),
            chime(0.90, note("C6")),
            chime(2.00, note("C5"), volume=0.34, duration=1.9),
            chime(2.00, note("E5"), volume=0.30, duration=1.9),
            chime(2.00, note("G5"), volume=0.26, duration=1.9),
        ],
        4.10,
    )

    # 03 - gentle two-stage pulse.
    sounds["Sound_03.wav"] = (
        [
            *[soft(t, 660.0) for t in (0.00, 0.42, 0.84, 1.26)],
            *[soft(t, 880.0) for t in (1.90, 2.32, 2.74, 3.16)],
        ],
        3.60,
    )

    # 04 - classic alternating two-tone alarm.
    sounds["Sound_04.wav"] = (
        [
            *[
                beep(t, 880.0 if index % 2 == 0 else 988.0)
                for index, t in enumerate((0.00, 0.28, 0.56, 0.84, 1.12, 1.40, 1.68, 1.96))
            ],
            *[
                beep(t, 880.0 if index % 2 == 0 else 988.0)
                for index, t in enumerate((2.40, 2.68, 2.96))
            ],
        ],
        3.30,
    )

    # 05 - descending chime, repeated.
    sounds["Sound_05.wav"] = (
        [
            chime(0.00, note("G5")),
            chime(0.45, note("E5")),
            chime(0.90, note("C5")),
            chime(2.10, note("G5")),
            chime(2.55, note("E5")),
            chime(3.00, note("C5")),
        ],
        4.60,
    )

    # 06 - quick major arpeggio, twice.
    sounds["Sound_06.wav"] = (
        [
            *[
                chime(t, note(name), duration=0.85, volume=0.42, decay=4.2)
                for t, name in zip(
                    (0.00, 0.16, 0.32, 0.48),
                    ("C5", "E5", "G5", "C6"),
                    strict=True,
                )
            ],
            *[
                chime(t, note(name), duration=0.85, volume=0.42, decay=4.2)
                for t, name in zip(
                    (1.40, 1.56, 1.72, 1.88),
                    ("C5", "E5", "G5", "C6"),
                    strict=True,
                )
            ],
        ],
        2.90,
    )

    # 07 - rhythmic wooden knock.
    sounds["Sound_07.wav"] = (
        [
            *knock(0.00),
            *knock(0.32),
            *knock(0.64),
            *knock(1.60),
            *knock(1.92),
            *knock(2.24),
        ],
        2.90,
    )

    # 08 - two long bell chords.
    sounds["Sound_08.wav"] = (
        [
            chime(0.00, note("C5"), duration=2.1, volume=0.30, decay=1.8),
            chime(0.00, note("E5"), duration=2.1, volume=0.27, decay=1.8),
            chime(0.00, note("G5"), duration=2.1, volume=0.24, decay=1.8),
            chime(2.00, note("C5"), duration=2.1, volume=0.30, decay=1.8),
            chime(2.00, note("E5"), duration=2.1, volume=0.27, decay=1.8),
            chime(2.00, note("G5"), duration=2.1, volume=0.24, decay=1.8),
        ],
        4.20,
    )

    # 09 - two rising sweeps.
    sounds["Sound_09.wav"] = (
        [
            sweep(0.00, 380.0, 1000.0, duration=1.10),
            sweep(1.50, 500.0, 1300.0, duration=1.10),
        ],
        3.00,
    )

    # 10 - pulsing major chord with a final sustained chord.
    sounds["Sound_10.wav"] = (
        [
            *[
                event
                for t in (0.00, 0.52, 1.04, 1.56)
                for event in (
                    Event(t, 0.30, note("C5"), 0.34, SOFT, 0.01, 0.08),
                    Event(t, 0.30, note("E5"), 0.30, SOFT, 0.01, 0.08),
                    Event(t, 0.30, note("G5"), 0.26, SOFT, 0.01, 0.08),
                )
            ],
            chime(2.20, note("C5"), duration=1.5, volume=0.28, decay=2.2),
            chime(2.20, note("E5"), duration=1.5, volume=0.25, decay=2.2),
            chime(2.20, note("G5"), duration=1.5, volume=0.22, decay=2.2),
        ],
        3.90,
    )

    # 11 - light high pings.
    sounds["Sound_11.wav"] = (
        [
            chime(0.00, note("C6"), duration=1.2, volume=0.34, decay=5.0),
            chime(0.30, note("E6"), duration=1.2, volume=0.32, decay=5.0),
            chime(0.60, note("G6"), duration=1.2, volume=0.30, decay=5.0),
            chime(0.90, note("E6"), duration=1.2, volume=0.28, decay=5.0),
            chime(1.70, note("C6"), duration=1.2, volume=0.22, decay=5.0),
            chime(2.00, note("E6"), duration=1.2, volume=0.20, decay=5.0),
        ],
        3.20,
    )

    # 12 - morning bells in E minor / G major colour.
    sounds["Sound_12.wav"] = (
        [
            chime(0.00, note("E5")),
            chime(0.30, note("G5")),
            chime(0.60, note("B5")),
            chime(0.90, note("E6")),
            chime(2.10, note("E5")),
            chime(2.40, note("G5")),
            chime(2.70, note("B5")),
        ],
        4.20,
    )

    # 13 - digital triple beep.
    sounds["Sound_13.wav"] = (
        [
            *[beep(t, 1000.0, duration=0.13, volume=0.50) for t in (0.00, 0.20, 0.40)],
            *[beep(t, 1000.0, duration=0.13, volume=0.50) for t in (0.95, 1.15, 1.35)],
            *[beep(t, 1000.0, duration=0.13, volume=0.50) for t in (1.90, 2.10, 2.30)],
        ],
        2.70,
    )

    return sounds


def render(events: list[Event], total_seconds: float) -> list[float]:
    total_samples = int(total_seconds * SAMPLE_RATE)
    buffer = [0.0] * total_samples

    for event in events:
        start = int(event.start * SAMPLE_RATE)
        count = max(1, int(event.duration * SAMPLE_RATE))
        partial_norm = sum(abs(weight) for _, weight in event.partials) or 1.0
        phase = 0.0

        for index in range(count):
            t = index / SAMPLE_RATE
            if event.end_frequency is None:
                phase = 2.0 * math.pi * event.frequency * t
            else:
                position = index / max(1, count - 1)
                frequency = event.frequency + (
                    event.end_frequency - event.frequency
                ) * position
                phase += 2.0 * math.pi * frequency / SAMPLE_RATE

            attack = min(1.0, t / event.attack) if event.attack > 0 else 1.0
            release = (
                min(1.0, (event.duration - t) / event.release)
                if event.release > 0
                else 1.0
            )
            envelope = max(0.0, min(attack, release))
            if event.decay:
                envelope *= math.exp(-event.decay * t)

            sample = sum(
                weight * math.sin(phase * multiplier)
                for multiplier, weight in event.partials
            ) / partial_norm
            target = start + index
            if 0 <= target < total_samples:
                buffer[target] += sample * envelope * event.volume

    # Normalize every alarm to the same peak so the bundled sounds have a
    # predictable maximum level at 100 % volume.
    peak = max((abs(value) for value in buffer), default=0.0)
    if peak > 0.0:
        scale = TARGET_PEAK / peak
        buffer = [value * scale for value in buffer]

    # A short fade at both ends makes every file safe to loop without a click.
    fade_samples = max(1, int(EDGE_FADE * SAMPLE_RATE))
    for index in range(min(fade_samples, total_samples)):
        factor = index / fade_samples
        buffer[index] *= factor
        buffer[total_samples - 1 - index] *= factor

    return buffer


def write_wav(path: Path, samples: list[float]) -> None:
    pcm = array(
        "h",
        (
            max(-32768, min(32767, int(round(value * 32767))))
            for value in samples
        ),
    )
    if sys.byteorder == "big":
        pcm.byteswap()

    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())


def generate(output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for filename, (events, total_seconds) in build_sounds().items():
        path = output_dir / filename
        write_wav(path, render(events, total_seconds))
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=project_root / "sounds",
        help="directory for generated WAV files (default: <project>/sounds)",
    )
    args = parser.parse_args(argv)

    written = generate(args.output)
    print(f"Generated {len(written)} alarm sounds in {args.output}")
    for path in written:
        print(f"  {path.name}: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
