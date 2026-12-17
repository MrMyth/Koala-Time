<div align="center">

<img src="assets/koala.png" width="128" alt="Koala Time logo">

# Koala Time

**Надёжный будильник для Windows.**  
Работает в фоне, сворачивается в трей, сохраняет данные локально и не требует облака.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/)
[![Windows](https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white)](#)
[![Portable](https://img.shields.io/badge/Data-Portable-22a06b)](#данные-и-портативность)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## Возможности

### Будильники

- **Разовые**, **ежедневные** и **недельные** будильники.
- Любые дни недели.
- Отдельное **имя**, **время**, **дата**, **звук**, **громкость 1–100 %**.
- Режимы:
  - обычный будильник со звуком;
  - `silent` — окно без звука;
  - `notify_only` — только системное уведомление, звук не более трёх повторов.
- **Snooze:** 5 / 10 / 15 / 30 минут; исходное расписание не меняется.
- **Stop** для остановки звука.
- Объединение одновременных срабатываний в одно окно.
- Пропуск пропущенных или «догоняние» в заданный интервал.
- Глобальный **silent mode**.
- Включение / отключение, редактирование, удаление, поиск времени следующего срабатывания.
- Предотвращение дублированных срабатываний.
- Предупреждение о похожих будильниках.

### Система

- Работа в **system tray**.
- Закрытие окна → трей или полный выход.
- Сворачивание в трей после запуска.
- Автозапуск с Windows.
- Ярлык на рабочем столе.
- Режимы source / EXE autostart отдельно.
- **Single instance** — второй запуск показывает окно уже работающей копии.
- **RU / EN** для интерфейса и журнала; применяется после перезапуска.
- Локализованные Qt-диалоги.

### Данные

- Атомарная запись JSON.
- `.bak`.
- Карантин повреждённых файлов `.corrupt-*`.
- Восстановление из backup.
- Защита от случайного пустого сохранения.
- Backup, restore, import/export.
- Три варианта reset:
  - только будильники;
  - только настройки;
  - полный reset.
- Ротация журналов + очистка старых копий.
- **Очистка `__pycache__`.**
- Неизвестные legacy-ключи не мигрируются и backwards-compatibility shims не используются.

---

## Быстрый старт из исходников

### Требования

- Windows
- Python **3.10+**
- Доступ в интернет для первоначальной установки PySide6

При установке Python отметьте **Add Python to PATH**.

### Установка и запуск

```bat
git clone <repository-url>
cd "Koala Time"

call setup.bat
call start.bat
```

Если папка уже скачана:

```bat
cd /d "E:\Ai\Ai_Coding\Koala Time"
call setup.bat
call start.bat
```

- `setup.bat` создаёт `venv`, устанавливает зависимости из `requirements.txt`.
- `start.bat` запускает `main.py` через `venv\Scripts\pythonw.exe`.
- Можно сделать ярлык на `start.bat`.
- Основная зависимость: `PySide6>=6.10`.

### Запуск без `.bat`

```bat
venv\Scripts\pythonw.exe main.py
```

---

## Использование

1. **Добавить будильник** — большая кнопка.
2. Укажите название, время, тип повторения, дату / дни, звук, громкость.
3. Выберите обычный / `silent` / `notify_only`.
4. Сохраните.
5. Включайте / отключайте будильник переключателем на карточке.
6. **Настройки → Общие / Звуки / Поведение будильников / Сервис.**
7. Закрытие окна по умолчанию сворачивает его в трей.
8. Полный выход — через **меню трея**.

### Свои звуки

Положите **WAV**-файлы в:

```text
sounds\
```

Они появятся в списке без изменения исходного кода.  
Только WAV; пользовательский путь вне `sounds` не выбирается.  
Встроенные звуки `koala_default.wav`, `Sound_01.wav` … `Sound_13.wav` уже включены и сгенерированы кодом проекта.  
Пересоздать 13 сигналов будильника:

```bat
venv\Scripts\python.exe tools\generate_alarm_sounds.py
```

### Пропущенные будильники

- **Пропускать** пропущенные.
- **Срабатывать сразу**, если прошло не больше `missed_grace_minutes`.
- Диапазон «догона»: `1..720` минут.
- Одноразовые будильники могут получить `done` / `missed`.

---

## Сборка EXE: выбор режима

| Режим | Что получаем | Требования | Команда |
|---|---|---|---|
| **Source** | `main.py` + venv | Python + shared/local `.venv` | `call start.bat` |
| **Portable one-file EXE** | `dist\Koala Time.exe`, Python/Qt внутри | Python + `setup.bat` + PyInstaller | `call build_exe.bat` |
| **Small shared EXE** | маленький launcher + external shared `.venv` | external Python + shared `.venv`; `cl` только для сборки | `call setup_shared_venv.bat` → `call build_shared_exe.bat` |

### 1. Portable standalone EXE — текущий `build_exe.bat`

```bat
cd /d "E:\Ai\Ai_Coding\Koala Time"
call setup.bat
call build_exe.bat
```

Output:

```text
dist/Koala Time.exe
```

- PyInstaller one-file.
- Python, PySide6, Qt и зависимости **внутри EXE**.
- Рядом копируются `sounds/` и `assets/`.
- Целевому пользователю не нужны Python, `venv`, PySide6.
- `data`, `settings`, `logs`, `backups` создаются рядом с EXE.
- `build_exe.bat` сам устанавливает PyInstaller; `setup.bat` сначала готовит `venv`.
- `prepare_github` репозиторий может исключить `build`, `dist`, `build_shared`, `.exe`, `.obj`, generated artifacts.

### 2. Маленький EXE + shared `.venv` — отдельный режим

**Не заменяет** `build_exe.bat`.

```bat
cd /d "E:\Ai\Ai_Coding\Koala Time"

rem Общий runtime для нескольких проектов, если нужно:
set "KOALA_SHARED_VENV=C:\Users\Me\.venv"

call setup_shared_venv.bat
call build_shared_exe.bat
```

Output:

```text
build_shared\Koala Time Shared.exe
```

- **Small native launcher**, а не PyInstaller bundle.
- Маленький EXE **не содержит** Python, PySide6, Qt, `_MEIPASS`, встроенные библиотеки.
- Запускает:

```text
<KOALA_SHARED_VENV>\Scripts\pythonw.exe <KOALA_APP_DIR>\main.py
```

#### Shared `.venv`

`KOALA_SHARED_VENV` default:

```text
%USERPROFILE%\.venv
```

`KOALA_APP_DIR` можно задать вместо автоопределения project root.  
Если не задано, launcher ищет `main.py` рядом с EXE, в родительской папке и в current directory.  
Working directory = Koala Time project dir.

`setup_shared_venv.bat`:

- использует external Python 3.10+;
- создаёт shared `.venv`, если его нет;
- `pip install -r requirements.txt`;
- **ничего не удаляет / не пересоздаёт**;
- не удаляет пакеты других проектов.

#### Build requirements

Для сборки launcher нужен **Visual Studio 2022 C++ Build Tools** (`cl`, `vcvars64.bat`).  
Для запуска уже собранного launcher нужен только external Python + shared `.venv` + Koala Time source / `main.py`, `app`, `sounds`, `assets`.

`call start_shared.bat` — `.bat` fallback без native EXE-launcher.

#### Размер

**Маленький EXE-launcher не уменьшает общий runtime.** Если Python/Qt shared `.venv` уже установлено, output EXE маленький; если shared runtime нужно установить только для Koala Time, общий размер runtime + приложение остаётся.

Фактическая локальная проверка `Koala Time Shared.exe`: около **136 КиБ**, но конкретный размер зависит от MSVC.  
Текущий PyInstaller one-file в проверенной сборке был около **55 MiB**.

---

## Данные и портативность

Обычный source-запуск хранит данные в папке Koala Time.  
Portable EXE хранит данные рядом с EXE.  
`KOALA_HOME` может перенаправить data/settings/sounds/logs/backups в другую папку, прежде всего для изолированных tests / smoke checks.

```text
data\alarms.json
data\alarms.json.bak
settings\config.json
settings\config.json.bak
backups\
sounds\
logs\app.log
assets\koala.ico
assets\koala.png
```

Поля будильника:

```text
id, name, type, time, date, days,
sound, volume, enabled, silent, notify_only,
status, last_fired
```

Конфигурация:

```text
version, language, silent_mode, close_action,
missed_policy, missed_grace_minutes,
autostart, start_to_tray
```

### Перенос на другой компьютер

Скопируйте папку Koala Time **без `venv`** — будильники и настройки едут вместе с ней.  
На новом компьютере установите Python 3.10+ и запустите `setup.bat`.  
Для shared `.venv`, поскольку он привязан к пути Python, создайте/наполните `.venv` на новом компьютере.  
Для portable EXE переносите EXE + `sounds` + `assets` + локальные `data/settings/logs/backups`, если нужны.  
Включённый autostart обновляется при первом запуске после переноса.  
**Source и EXE autostart shortcuts отдельные:** `Koala Time.lnk`, `Koala Time (EXE).lnk`; Shared launcher при запуске под external Python не смешивается с PyInstaller EXE autostart при проверках.

### Не выкладывать на GitHub

- личные `data`, `settings`, `backups`, `logs`;
- `.env`, keys, tokens, passwords, credentials;
- `.corrupt-*`, `.tmp`, `.bak`;
- `.git`, `.vscode`, `.idea`, `__pycache__`, `venv`, `.venv`;
- `build`, `dist`, `build_shared`, `dist_shared`;
- `.exe`, `.dll`, `.obj`, generated artifacts;
- user-added `sounds`;
- `__pycache__` cache.

---

## Язык

Настройки → Общие → **Язык интерфейса**:

```text
ru
en
```

Все UI/log keys синхронизированы RU/EN.  
Batch helper `koala_message.bat` выбирает output по `"language": "ru"` / `"en"`.  
Даты, системные уведомления, logs, Qt standard dialogs и i18n поддерживают выбранный язык.  
Смена языка применяется после перезапуска.

---

## Уведомления, иконка, autostart

- App name: **Koala Time**.
- Icon: `assets/koala.png`, `assets/koala.ico`.
- `ensure_icon_files()` может сгенерировать `koala.ico`.
- `tools/generate_assets.py` пересоздаёт `koala.png`, `koala.ico`, `koala_default.wav`, если нужно.
- `tools/generate_alarm_sounds.py` пересоздаёт `Sound_01.wav` … `Sound_13.wav` — оригинальные синтезированные сигналы без сторонних сэмплов.
- System notification name registered as `Koala.Time.App`.
- AppUserModelID integration in HKCU; **settings are not stored in registry**.
- Icon cannot be customized in app.

---

## Проверки

```powershell
$env:QT_QPA_PLATFORM="offscreen"
```

Если используется `.bat`:

```bat
set QT_QPA_PLATFORM=offscreen
```

### Полный прогон

```bat
venv\Scripts\python.exe -m unittest discover -s tests -q
venv\Scripts\python.exe tests\checks_review_fixes.py
venv\Scripts\python.exe tests\test_engine_e2e.py
venv\Scripts\python.exe -m compileall -q app main.py tests tools
```

### Отдельные проверки

```text
tests/test_entrypoint.py
tests/test_scheduler.py
tests/test_storage.py
tests/test_logger.py
tests/test_sound.py
tests/test_alarm_sounds.py
tests/test_ui_smoke.py
tests/test_settings_rollback.py
tests/test_engine_missed.py
tests/checks_review_fixes.py
tests/test_engine_e2e.py
tests/test_prepare_github.py
```

Запуск:

```bat
venv\Scripts\python.exe tests\test_scheduler.py
```

Текущий verified result:

```text
Ran 47 tests
OK (skipped=1)

checks_review_fixes: 22 checks
test_prepare_github: 8 tests, 1 skipped without symlink permission
test_alarm_sounds: 5 tests
```

Skipped:

- symlink test требует Windows symlink privilege;
- **Windows junctions отдельно проверены**;
- real audio, real tray, DST, sleep, actual Windows startup — отдельная ручная проверка.

### Сборка EXE test

```bat
call build_exe.bat
```

или shared launcher:

```bat
call build_shared_exe.bat
```

---

## Подготовка **очищенной копии** для GitHub

```bat
call prepare_github.bat
```

или:

```bat
venv\Scripts\python.exe tools\prepare_github.py
```

Output по умолчанию:

```text
<project-root>\export\Koala Time
```

То есть `export\` создаётся **в текущей/оригинальной папке**, а внутри появляется папка **с именем оригинального проекта**.  
Не используется output-папка с именем `export`; output-name = original folder name.

Свой output:

```bat
call prepare_github.bat --output "C:\Temp\KoalaTimeGitHub"
```

Перезаписать **только output**:

```bat
call prepare_github.bat --output "C:\Temp\KoalaTimeGitHub" --force
```

### Guarantees

- **Original source is untouched.**
- No in-place deletion.
- No `.gitignore`; dangerous content is physically absent from output.
- Output cannot be inside source **except** `source\export\<output-name>`.
- `export\` is excluded from copying; no recursive output.
- `--force` removes only existing output, never source.

### Removed

- runtime `data`, `settings`, `backups`, `logs`;
- `.bak`, `.tmp`, `.corrupt-*`, `.old`, `.orig`;
- `venv`, `.venv`, caches;
- `.git`, `.idea`, `.vscode`, `.gitignore`;
- `build`, `dist`, `build_shared`, `dist_shared`, generated output;
- `*.exe`, `*.dll`, `*.obj`, `*.pyc`, `*.pyo`, `*.pyd`, archives;
- shortcuts `.lnk`, `.url`;
- `instance.lock`, `autostart.lnk.meta`;
- secrets: `.env`, `.env.*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.ppk`, `*.kdbx`, `id_rsa`, `id_ed25519`, `id_ecdsa`, `id_dsa`, credentials/token/password files;
- private keys, GitHub/AWS/OpenAI/Google/Slack/Stripe tokens, JWT, secret assignments;
- symlinks, Windows junctions;
- files too large to scan safely;
- unknown binary that cannot be verified;
- user-added `sounds`; only resources shipped with Koala Time are retained from `sounds/`;
- accidentally exported `koala_settings.json`.

Secret reports contain **only path + line + pattern type**, never secret contents.  
Before publishing, also check **Git history**, issues, screenshots, comments and accidental clipboard exports.

### `prepare_github` source included

```text
prepare_github.bat
tools/prepare_github.py
tests/test_prepare_github.py
```

---

## Очистка кеша Python

`__pycache__` не нужно чистить при каждом запуске. Python обновляет bytecode сам.

Вручную:

```bat
call cleanup.bat
```

или **Настройки → Сервис → Очистить кеш Python**.

`venv` никогда не затрагивается.  
`cleanup.bat` использует `tools/clean_pycache.py`.  
`koala_message.bat`, `start_shared`, `setup_shared`, `build_shared`, `prepare_github` не удаляют shared `.venv`.

---

## Если «не стартует»

1. Запустите `setup.bat` и повторите `start.bat`.
2. Проверьте Python 3.10+ и `Add Python to PATH`.
3. Проверьте `venv\Scripts\pythonw.exe`.
4. Если приложение уже работает, второй запуск не создаст вторую копию; окно работающей копии откроется.
5. Проверьте tray / Task Manager `pythonw.exe`.
6. Проверьте `logs\app.log`.
7. Проверьте WAV-файлы в `sounds`.
8. Для portable EXE проверьте `sounds`, `assets`, `settings`, `data`, `logs`, `backups` рядом с EXE.
9. Для shared launcher проверьте `KOALA_SHARED_VENV`, `KOALA_APP_DIR`, `<shared .venv>\Scripts\pythonw.exe`, `main.py`, `app`, `PySide6`.
10. Для сборки shared launcher проверьте Visual Studio C++ Build Tools `cl` + `vcvars64.bat`.
11. Для `prepare_github` выберите отсутствующий output или `--force`, если output можно удалить.

---

## Ограничения Windows

Обычное приложение не может разбудить **выключенный** или **спящий** компьютер.

- При полном выключении сигнал не прозвучит.
- Во время сна сигнал прозвучит после пробуждения Windows; затем применится политика пропущенных будильников.
- Windows sleep / power settings, real audio output, real tray visibility, DST transitions и actual startup checked separately / manually.
- Source startup shortcut uses external `venv\Scripts\pythonw.exe`.
- Portable EXE startup shortcut points to portable `Koala Time.exe`.
- Shared launcher startup shortcut points only if you create it yourself; `build_shared_exe` does not create one.

---

## Структура проекта

```text
Koala Time/
├── main.py
├── app/
│   ├── engine.py             scheduling, missed, snooze, retries
│   ├── scheduler.py          pure schedule logic
│   ├── models.py             Alarm + validation + serialization
│   ├── storage.py            atomic JSON + .bak + recovery + config
│   ├── sound.py              WAV QSoundEffect, volume, safe paths
│   ├── system.py             Windows shortcuts, startup, folders, cache
│   ├── instance.py           single instance + local IPC
│   ├── i18n.py               RU/EN UI + logs + placeholders
│   ├── logger.py             rotation + cleanup + exception hook
│   ├── paths.py              portable paths
│   └── ui/
│       ├── main_window.py    cards, grouping, rings, tray, snooze
│       ├── alarm_dialog.py   create/edit + preview + validation
│       ├── ring_window.py    ringing + snooze + remove_alarm
│       ├── settings_dialog.py
│       ├── tray.py
│       ├── widgets.py
│       ├── theme.py          QSS + koala icons
│       └── toggle.py
├── tests/
│   ├── checks_review_fixes.py
│   ├── test_*.py
│   └── ...
├── tools/
│   ├── prepare_github.py
│   ├── clean_pycache.py
│   ├── shared_launcher.c
│   ├── generate_assets.py
│   └── generate_alarm_sounds.py
├── sounds/                   generated bundled WAV + user WAV for app
├── assets/                   koala.png + koala.ico
├── docs/ТЗ.md
├── LICENSE                   MIT (код и оригинальные ресурсы)
├── THIRD_PARTY_NOTICES.md    лицензии компонентов и происхождение ресурсов
├── LICENSES/                 полные тексты сторонних лицензий
├── KoalaTime.spec            portable PyInstaller
├── requirements.txt
├── setup.bat / start.bat
├── cleanup.bat
├── build_exe.bat             portable one-file
├── setup_shared_venv.bat
├── start_shared.bat
├── build_shared_exe.bat      small shared launcher
├── koala_message.bat         RU/EN batch output
└── prepare_github.bat        sanitized GitHub copy
```

---

## Технические заметки

- Schema `version=1`; `SCHEMA_VERSION=1`.
- No legacy migrations; no backwards-compatibility shims; no `.gitignore` in `prepare_github`.
- No `TODO` / `FIXME` / `NotImplemented`.
- i18n keys RU/EN match; placeholders match; QSS IDs match; app/config/alarm keys match.
- `MainWindow.rebuild()` reuses `AlarmCard`; per-refresh `next_trigger()` memoization; `next_when`.
- JSON recovery + `.bak` + `.corrupt` + safety backups retained.
- Global scheduler cache / JSON batching intentionally not added without profiling.
- Portable `data`, `settings`, `backups`, `logs`, `sounds`, `assets`.
- `docs/ТЗ.md` — technical assignment.
- `prepare_github` scans text + binary, secrets not printed; only shipped `sounds` resources retained.
- Windows source + EXE autostart shortcuts separate; source/EXE user data separate.
- Koala Time icon generated programmatically if needed; custom icon not supported.
- `LICENSE`, `THIRD_PARTY_NOTICES.md` и `LICENSES/` входят в GitHub-copy.
- `Sound_01.wav` … `Sound_13.wav` детерминированно генерируются `tools/generate_alarm_sounds.py`; проверяются `tests/test_alarm_sounds.py`.

---

## Лицензия

- **Код и оригинальные ресурсы Koala Time:** лицензия [MIT](LICENSE) © 2026 MrMyth92.
- MIT — бесплатная лицензия; покупать лицензию для публикации проекта **не нужно**.
- **PySide6 / Qt / Shiboken6:** LGPL-3.0-only, GPL-2.0-only, GPL-3.0-only или коммерческая лицензия. Проект использует вариант **LGPL-3.0-only**; коммерческая лицензия Qt не требуется при соблюдении условий LGPL.
- **PyInstaller:** GPL-2.0-or-later с Bootloader Exception; используется только для сборки EXE.
- **Python:** PSF-2.0.
- Полные тексты сторонних лицензий — в [`LICENSES/`](LICENSES/), уведомления и ссылки — в [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- Все встроенные звуки (`koala_default.wav`, `Sound_01.wav` … `Sound_13.wav`) и иконки созданы самим проектом; сторонних звуковых сэмплов, шрифтов и изображений нет.
- Пользовательские WAV, добавленные в `sounds/`, не входят в оригинальный проект и не покрываются его лицензией MIT.

Если вы публикуете собранные EXE, сохраняйте рядом `LICENSE`, `THIRD_PARTY_NOTICES.md` и папку `LICENSES/`.
