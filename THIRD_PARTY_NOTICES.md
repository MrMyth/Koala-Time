# Third-party notices / Сторонние компоненты

Koala Time распространяется под лицензией **MIT** (см. [`LICENSE`](LICENSE)).
Лицензия MIT относится только к оригинальному коду и ресурсам проекта и не
заменяет лицензии сторонних компонентов, перечисленных ниже.

## Компоненты, используемые во время работы

| Компонент | Версия | Лицензия | Где используется |
|---|---|---|---|
| **PySide6** (Qt for Python) | 6.12.0 | LGPL-3.0-only / GPL-2.0-only / GPL-3.0-only / коммерческая | GUI, QtCore, QtGui, QtWidgets, QtMultimedia |
| **Qt 6** (библиотеки в составе PySide6) | 6.12.0 | LGPL-3.0-only / GPL-2.0-only / GPL-3.0-only / коммерческая | Входит в состав PySide6 |
| **Shiboken6** | 6.12.0 | LGPL-3.0-only / GPL-2.0-only / GPL-3.0-only / коммерческая | Привязки Qt для Python |
| **Python** | 3.14 | PSF-2.0 | Среда выполнения `main.py` |

Koala Time использует PySide6/Qt на условиях **LGPL-3.0-only** и динамически
компонует библиотеки Qt с кодом приложения. Коммерческая лицензия Qt для
работы с этим проектом **не требуется**, если соблюдаются условия LGPL-3.0.

При распространении собранных EXE или других бинарных копий:

- сохраняйте текст LGPL-3.0 и уведомления об авторских правах Qt/PySide6;
- не статически компонуйте и не модифицируйте Qt так, чтобы пользователь не
  мог заменить библиотеки Qt другой совместимой версией;
- исходный код Koala Time открыт, а скрипты сборки позволяют пересобрать
  приложение с изменёнными библиотеками Qt.

Ссылки:

- Qt — условия LGPL: <https://www.qt.io/licensing/open-source-lgpl-obligations>
- PySide6 — лицензии: <https://doc.qt.io/qtforpython-6/licenses.html>
- Python — лицензия: <https://docs.python.org/3/license.html>

## Инструмент сборки EXE (в исходниках не распространяется как зависимость)

| Компонент | Версия | Лицензия |
|---|---|---|
| **PyInstaller** | 6.22.3 | GPL-2.0-or-later с Bootloader Exception |

PyInstaller используется только для сборки `build_exe.bat`. Его bootloader
можно встраивать в распространяемые программы без GPL-ограничений благодаря
специальному исключению; остальные части PyInstaller остаются под GPL-2.0-or-later.
Run-time hooks и дополнительные run-time модули PyInstaller распространяются
под Apache-2.0, а подмодуль `PyInstaller.isolated` — под MIT. Полные условия
приведены в [`LICENSES/PyInstaller-COPYING.txt`](LICENSES/PyInstaller-COPYING.txt).

## Ресурсы Koala Time

Все ресурсы, поставляемые в папках `assets/` и `sounds/`, созданы самим
проектом и покрываются лицензией MIT:

| Файл | Происхождение |
|---|---|
| `assets/koala.png`, `assets/koala.ico` | Генерируются `app/ui/theme.py` и `tools/generate_assets.py` |
| `sounds/koala_default.wav` | Генерируется `tools/generate_assets.py` |
| `sounds/Sound_01.wav` … `sounds/Sound_13.wav` | Генерируются `tools/generate_alarm_sounds.py` |

Сторонние звуковые сэмплы, шрифты и изображения в проект не входят.
Пользовательские файлы, добавленные в `sounds/`, не являются частью
оригинального проекта и не покрываются его лицензией MIT.

## Полные тексты лицензий

Тексты сторонних лицензий находятся в папке [`LICENSES/`](LICENSES/):

- [`LGPL-3.0.txt`](LICENSES/LGPL-3.0.txt) — GNU Lesser General Public License v3.0 (PySide6/Qt/Shiboken6);
- [`GPL-3.0.txt`](LICENSES/GPL-3.0.txt) — GNU General Public License v3.0 (на неё ссылается LGPL-3.0);
- [`GPL-2.0.txt`](LICENSES/GPL-2.0.txt) — GNU General Public License v2.0 (PyInstaller);
- [`PSF-2.0.txt`](LICENSES/PSF-2.0.txt) — Python Software Foundation License 2.0;
- [`PyInstaller-COPYING.txt`](LICENSES/PyInstaller-COPYING.txt) — условия PyInstaller и Bootloader Exception.
