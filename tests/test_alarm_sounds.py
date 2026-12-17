"""Contract tests for the bundled, project-generated alarm sounds."""
from __future__ import annotations

import hashlib
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.generate_alarm_sounds import SAMPLE_RATE, TARGET_PEAK, generate  # noqa: E402

EXPECTED_NAMES = [f"Sound_{index:02d}.wav" for index in range(1, 14)]


def riff_chunks(data: bytes) -> list[bytes]:
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise AssertionError("not a RIFF/WAVE file")
    chunks: list[bytes] = []
    position = 12
    while position + 8 <= len(data):
        chunk_id = data[position:position + 4]
        size = struct.unpack_from("<I", data, position + 4)[0]
        if position + 8 + size > len(data):
            raise AssertionError("truncated WAV chunk")
        chunks.append(chunk_id)
        position += 8 + size + (size & 1)
    if position != len(data):
        raise AssertionError("trailing bytes after WAV chunks")
    return chunks


class AlarmSoundTests(unittest.TestCase):
    def setUp(self):
        self.sounds_dir = ROOT / "sounds"
        self.paths = [self.sounds_dir / name for name in EXPECTED_NAMES]

    def test_all_13_bundled_sounds_exist_and_are_unique(self):
        for path in self.paths:
            self.assertTrue(path.is_file(), f"missing {path}")
            self.assertGreater(path.stat().st_size, 44)

        digests = {hashlib.sha256(path.read_bytes()).hexdigest() for path in self.paths}
        self.assertEqual(len(digests), len(EXPECTED_NAMES))

    def test_sounds_are_mono_16_bit_44k_pcm(self):
        for path in self.paths:
            with wave.open(str(path), "rb") as wav:
                self.assertEqual(wav.getnchannels(), 1, path.name)
                self.assertEqual(wav.getsampwidth(), 2, path.name)
                self.assertEqual(wav.getframerate(), SAMPLE_RATE, path.name)
                self.assertEqual(wav.getcomptype(), "NONE", path.name)
                duration = wav.getnframes() / wav.getframerate()
            self.assertGreaterEqual(duration, 2.0, path.name)
            self.assertLessEqual(duration, 5.0, path.name)

    def test_sounds_contain_only_fmt_and_data_chunks(self):
        for path in self.paths:
            self.assertEqual(riff_chunks(path.read_bytes()), [b"fmt ", b"data"], path.name)

    def test_sounds_have_normalized_audible_peak(self):
        expected_peak = int(round(TARGET_PEAK * 32767))
        for path in self.paths:
            with wave.open(str(path), "rb") as wav:
                frames = wav.readframes(wav.getnframes())
            samples = struct.unpack(f"<{len(frames) // 2}h", frames)
            peak = max(abs(sample) for sample in samples)
            self.assertEqual(peak, expected_peak, path.name)

    def test_generator_reproduces_bundled_sounds(self):
        with tempfile.TemporaryDirectory(prefix="koala_sounds_test_") as tmp:
            generated = generate(Path(tmp))
            self.assertEqual([path.name for path in generated], EXPECTED_NAMES)
            for name in EXPECTED_NAMES:
                self.assertEqual(
                    (Path(tmp) / name).read_bytes(),
                    (self.sounds_dir / name).read_bytes(),
                    name,
                )


if __name__ == "__main__":
    unittest.main()
