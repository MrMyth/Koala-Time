"""Генерация ресурсов: значок-коала (PNG + ICO) и звук по умолчанию (WAV).

Запуск: venv/Scripts/python.exe tools/generate_assets.py
Файлы создаются заново, если их удалить.
"""
import math
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app import i18n, paths  # noqa: E402
from app.storage import ConfigStore  # noqa: E402
from app.ui.theme import koala_pixmap, pixmap_png_bytes, write_ico  # noqa: E402


def make_default_sound(out_path: str) -> None:
    """Приятный двухтональный сигнал «динь-динь»."""
    sr = 44100

    def ding(freq: float, dur: float, vol: float = 0.8) -> list:
        n = int(sr * dur)
        out = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 5.5) * min(1.0, t * 60.0)
            value = (math.sin(2 * math.pi * freq * t)
                     + 0.35 * math.sin(2 * math.pi * freq * 2 * t)) * env * vol
            out.append(max(-1.0, min(1.0, value)))
        return out

    def silence(dur: float) -> list:
        return [0.0] * int(sr * dur)

    melody = (ding(784, 0.32) + silence(0.08) + ding(1046, 0.42) + silence(0.3)
              + ding(784, 0.32) + silence(0.08) + ding(1046, 0.55))
    frames = b"".join(struct.pack("<h", int(v * 32767)) for v in melody)
    with wave.open(out_path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(frames)


def main() -> None:
    paths.ensure_dirs()
    i18n.set_language(str(ConfigStore(paths.settings_json()).get("language", "ru")))
    app = QApplication.instance() or QApplication(sys.argv)

    png_by_size = {}
    for size in (16, 32, 48, 64, 128, 256):
        png_by_size[size] = pixmap_png_bytes(koala_pixmap(size))

    main_png = paths.icon_png()
    with open(main_png, "wb") as f:
        f.write(png_by_size[256])
    write_ico(png_by_size, paths.icon_ico())

    wav_path = os.path.join(paths.sounds_dir(), "koala_default.wav")
    if not os.path.isfile(wav_path):
        make_default_sound(wav_path)

    print(i18n.t("log.assets_ready"))
    print(" ", main_png)
    print(" ", paths.icon_ico())
    print(" ", wav_path)


if __name__ == "__main__":
    main()
