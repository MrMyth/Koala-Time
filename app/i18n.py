"""Локализация интерфейса и журнальных сообщений.

Все строки, видимые пользователю (окна, кнопки, уведомления, диалоги),
и технические сообщения журнала находятся в этом модуле.
Язык выбирается настройкой ``language`` в config.json.
"""
from __future__ import annotations

DEFAULT_LANGUAGE = "ru"

RU = {
    "app.name": "Koala Time",

    #Общие
    "common.save": "Сохранить",
    "common.cancel": "Отмена",
    "common.none": "—",
    "common.json_filter": "JSON (*.json)",
    "name.quoted": "«{name}»",
    "name.value": "«{name}» — {value}",
    "names.separator": ", ",

    #Даты и время
    "date.full": "{day} {month} {year}",
    "date.full_with_time": "{day} {month} {year}, {time}",
    "date.short": "{day}.{month}.{year}",
    "date.edit": "dd.MM.yyyy",
    "month.1": "января",
    "month.2": "февраля",
    "month.3": "марта",
    "month.4": "апреля",
    "month.5": "мая",
    "month.6": "июня",
    "month.7": "июля",
    "month.8": "августа",
    "month.9": "сентября",
    "month.10": "октября",
    "month.11": "ноября",
    "month.12": "декабря",
    "weekday.short.0": "Пн",
    "weekday.short.1": "Вт",
    "weekday.short.2": "Ср",
    "weekday.short.3": "Чт",
    "weekday.short.4": "Пт",
    "weekday.short.5": "Сб",
    "weekday.short.6": "Вс",
    "weekday.acc.0": "в понедельник",
    "weekday.acc.1": "во вторник",
    "weekday.acc.2": "в среду",
    "weekday.acc.3": "в четверг",
    "weekday.acc.4": "в пятницу",
    "weekday.acc.5": "в субботу",
    "weekday.acc.6": "в воскресенье",
    "humanize.now": "Сейчас",
    "humanize.less_minute": "Меньше минуты",
    "humanize.minutes": "Через {minutes} мин",
    "humanize.today": "Сегодня в {time}",
    "humanize.tomorrow": "Завтра в {time}",
    "humanize.weekday": "{day} в {time}",
    "humanize.date": "{date} в {time}",

    #Модель будильника
    "alarm.default_name": "Будильник",
    "alarm.type.once": "Разовый",
    "alarm.type.daily": "Ежедневный",
    "alarm.type.weekly": "По дням недели",
    "alarm.days.every": "Каждый день",
    "alarm.days.empty": "Дни не выбраны",
    "alarm.error.not_dict": "будильник должен быть словарём",
    "alarm.error.bad_time": "Некорректное время: {value}",
    "alarm.error.bad_volume": "Некорректная громкость: {value}",
    "alarm.error.duplicate_id": "повторяющийся идентификатор будильника: {alarm_id}",
    "alarm.error.not_found": "будильник не найден: {alarm_id}",

    #Главное окно
    "header.subtitle": "будильник",
    "btn.silent": "🔕 Тихий режим",
    "btn.silent.tooltip": "Отключить все звуки; будильники продолжат срабатывать",
    "btn.settings": "⚙ Настройки",
    "btn.settings.tooltip": "Настройки приложения",
    "btn.add": "＋  Добавить будильник",
    "empty.list": "Пока нет будильников\n\nНажмите «Добавить будильник», чтобы создать первый",
    "caption.no_active": "Нет активных будильников",
    "caption.next": "Ближайший будильник: «{name}» — {when}",
    "delete.title": "Удаление будильника",
    "delete.question": "Удалить будильник «{name}» ({time})?",
    "alarms.save_fail.title": "Не удалось сохранить будильники",
    "alarms.save_fail.body": "Изменение не применено. Подробности — в журнале.",
    "notify.started": "Приложение запущено и работает в трее",
    "notify.already_running": "Приложение уже работает",
    "notify.tray_hint": "Приложение продолжает работать в системном трее",
    "notify.alarm.title": "Будильник «{name}»",
    "notify.missed": "пропущенный",
    "notify.snoozed": "отложенный",
    "notify.without_sound": ", без звука",
    "notify.sound_error.title": "Ошибка звука",
    "notify.sound_error.body": "Не удалось воспроизвести звук «{sound}».\n"
                              "Проверьте файл в папке sounds.",
    "notify.snooze.title": "Будильник отложен",
    "notify.snooze.body": "{names} — сигнал через {minutes} мин",

    #Карточка будильника
    "card.sound": "🔊 {sound}",
    "card.no_sound": "   •   🔇 без звука",
    "card.notify_only": "   •   🔔 уведомление",
    "card.done": "   •   ✅ Сработал",
    "card.missed": "   •   ⚠ Пропущен",
    "card.meta": "{sound_text}   •   {type}   •   громкость {volume}%",
    "card.disabled": "Отключён",
    "card.fired": "Сработал",
    "card.missed_short": "Пропущен",
    "card.edit.tooltip": "Редактировать будильник",
    "card.delete.tooltip": "Удалить будильник",
    "toggle.tooltip": "Включить / отключить будильник",

    #Трей
    "tray.tooltip": "Koala Time",
    "tray.unavailable": "Системный трей недоступен",
    "tray.tooltip.silent": "Koala Time — тихий режим",
    "tray.open": "Открыть Koala Time",
    "tray.silent": "Тихий режим",
    "tray.next": "Показать ближайший будильник",
    "tray.quit": "Выход из приложения",
    "tray.next.title": "Ближайший будильник",

    #Диалог будильника
    "alarmdlg.title.edit": "Редактирование будильника",
    "alarmdlg.title.new": "Новый будильник",
    "alarmdlg.name": "Название",
    "alarmdlg.name.placeholder": "Например: Рабочий подъём",
    "alarmdlg.repeat": "Режим повторения",
    "alarmdlg.repeat.once": "Разовый (одна дата)",
    "alarmdlg.repeat.daily": "Ежедневный",
    "alarmdlg.repeat.weekly": "По выбранным дням недели",
    "alarmdlg.time": "Время срабатывания",
    "alarmdlg.date": "Дата срабатывания",
    "alarmdlg.days": "Дни недели",
    "alarmdlg.sound": "Звук (файлы WAV из папки sounds)",
    "alarmdlg.sound_none": "Без звука",
    "alarmdlg.preview": "▶ Прослушать",
    "alarmdlg.preview.stop": "■ Остановить",
    "alarmdlg.preview.tooltip": "Прослушать выбранный звук с текущей громкостью",
    "alarmdlg.volume": "Громкость",
    "alarmdlg.volume.value": "{volume} %",
    "alarmdlg.notify_group": "Оповещение",
    "alarmdlg.silent": "🔇 Без звука — окно появится без сигнала",
    "alarmdlg.notify_only": "🔔 Без окна будильника — только системное уведомление",
    "alarmdlg.notify_only.tooltip": "Вместо окна придёт системное уведомление с названием и временем.\n"
                                    "Звук (если не отключён) прозвучит три раза — останавливать его будет нечем.",
    "alarmdlg.silent_hint": "Общий тихий режим из настроек приложения действует поверх этих флажков.",
    "alarmdlg.sounds_empty": "— в папке sounds нет WAV-файлов —",
    "alarmdlg.sound_missing": "{sound} (файл отсутствует)",
    "alarmdlg.default_name": "Будильник {time}",
    "alarmdlg.preview.title": "Нет звука",
    "alarmdlg.preview.body": "Положите WAV-файлы в папку sounds приложения и повторите попытку.",
    "alarmdlg.preview.error": "Не удалось воспроизвести выбранный звуковой файл.\n"
                             "Проверьте файл в папке sounds (поддерживаются WAV).",
    "alarmdlg.duplicate.title": "Похожий будильник",
    "alarmdlg.duplicate.body": "Уже есть будильник «{name}», который сработает в это же время\n"
                               "({time}, {days}).\n\nДобавить ещё один?",
    "alarmdlg.days_warn.title": "Дни недели",
    "alarmdlg.days_warn.body": "Выберите хотя бы один день недели.",
    "alarmdlg.past.title": "Время в прошлом",
    "alarmdlg.past.body": "Указанные дата и время уже прошли. Такой будильник будет помечен как пропущенный.\n"
                          "Сохранить всё равно?",

    #Окно срабатывания
    "ring.window_title": "Будильник — Koala Time",
    "ring.title": "Будильник!",
    "ring.name_default": "Будильник",
    "ring.badge.missed": "пропущенный — срабатываю сейчас",
    "ring.badge.snoozed": "отложенный",
    "ring.silent_note": "Тихий режим: сигнал без звука",
    "ring.sound_error": "Звуковой файл не найден или не воспроизведён.\n"
                        "Проверьте файлы в папке sounds (поддерживаются WAV).",
    "ring.snooze": "Отложить ▾",
    "ring.snooze.minutes": "{minutes} минут",
    "ring.stop": "Остановить",

    #Настройки
    "settings.title": "Настройки — Koala Time",
    "settings.tab.general": "Общие",
    "settings.tab.sounds": "Звуки",
    "settings.tab.behavior": "Поведение будильников",
    "settings.tab.service": "Сервис",
    "settings.silent": "Тихий режим (без звука; будильники продолжают срабатывать)",
    "settings.close_group": "Кнопка закрытия окна",
    "settings.close.tray": "Сворачивать в трей (приложение продолжает работать)",
    "settings.close.exit": "Завершать приложение",
    "settings.start_group": "Запуск",
    "settings.autostart": "Запускать Koala Time при входе в Windows",
    "settings.autostart.tooltip": "Создаётся ярлык в папке автозагрузки. При переносе папки приложения ярлык обновится автоматически.",
    "settings.autostart.fail": "Не удалось изменить автозапуск. Настройка сохранена как выключенная;\n"
                              "фактическое состояние ярлыка проверьте вручную. Подробности — в журнале.",
    "settings.autostart.sync_fail": "Не удалось синхронизировать автозапуск с Windows.\n"
                                   "Проверьте состояние ярлыка вручную. Подробности — в журнале.",
    "settings.save_fail.title": "Не удалось сохранить настройки",
    "settings.save_fail.body": "Изменение не применено. Подробности — в журнале.",
    "settings.rollback_fail.title": "Не удалось отменить изменение",
    "settings.rollback_fail.body": "Сервисное изменение осталось применённым. Повторите отмену;\n"
                                  "подробности — в журнале.",
    "settings.start_to_tray": "Сворачивать в трей сразу после запуска",
    "settings.start_to_tray.tooltip": "Окно ненадолго появится и сразу уйдёт в трей — приложение будет работать в фоне.\n"
                                      "Открыть его можно двойным щелчком по значку в трее.",
    "settings.desktop_shortcut": "Создать ярлык на рабочем столе",
    "settings.sounds.info": "Поддерживаются файлы WAV.\n\n"
                            "Положите WAV-файлы в папку sounds внутри папки приложения —\n"
                            "они появятся в списке выбора звука у будильника автоматически.\n\n"
                            "Папка звуков:\n{path}",
    "settings.sounds.count": "Найдено звуков: {count}",
    "settings.sounds.empty": "\nСейчас в папке нет ни одного WAV-файла.",
    "settings.sounds.open": "Открыть папку звуков",
    "settings.behavior.info": "Если компьютер был выключен или спал в момент срабатывания,\n"
                              "приложение должно решить, что делать с пропущенным будильником:",
    "settings.missed.skip": "Пропускать пропущенные будильники (рекомендуется)",
    "settings.missed.fire": "Срабатывать сразу после запуска или пробуждения",
    "settings.grace.label": "Интервал «догона», не более",
    "settings.grace.suffix": " мин",
    "settings.grace.tooltip": "Пропущенный будильник сработает, если прошло не больше этого времени",
    "settings.backup": "Создать резервную копию будильников",
    "settings.restore": "Восстановить будильники из файла",
    "settings.export": "Экспортировать настройки в файл",
    "settings.import": "Импортировать настройки из файла",
    "settings.reset_alarms": "Сбросить список будильников",
    "settings.reset_settings": "Сбросить настройки",
    "settings.reset_all": "Полный сброс (будильники и настройки)",
    "settings.logs": "Открыть папку журналов",
    "settings.pycache": "Очистить кеш Python (__pycache__)",
    "settings.pycache.tooltip": "Удаляет папки __pycache__ проекта (venv не затрагивается).\n"
                                "Полезно после правок исходного кода — при следующем запуске код скомпилируется заново.",
    "settings.shortcut.title": "Ярлык",
    "settings.shortcut.ok": "Ярлык создан на рабочем столе.",
    "settings.shortcut.fail": "Не удалось создать ярлык. Подробности — в журнале.",
    "settings.backup.title": "Резервная копия",
    "settings.backup.ok": "Копия сохранена:\n{path}",
    "settings.backup.fail": "Файл будильников ещё не создан.",
    "settings.restore.pick": "Выберите файл будильников",
    "settings.import.title": "Импорт",
    "settings.import.read_fail": "Не удалось прочитать или распознать файл.\n"
                                 "Проверьте формат JSON. Подробности — в журнале.",
    "settings.no_valid_alarms": "В файле нет допустимых будильников.",
    "settings.import.alarms.title": "Импорт будильников",
    "settings.import.alarms.question": "Заменить текущий список ({current}) на {alarms} из файла?",
    "settings.import.alarms.ok": "Импортировано: {alarms}.",
    "settings.export.title": "Экспорт",
    "settings.export.pick": "Куда сохранить настройки",
    "settings.export.ok": "Настройки сохранены.",
    "settings.export.fail": "Не удалось сохранить файл.\n"
                            "Проверьте путь и права доступа. Подробности — в журнале.",
    "settings.import.settings.pick": "Выберите файл настроек",
    "settings.import.settings.ok": "Настройки применены.",
    "settings.bad_structure": "структура файла не распознана",
    "settings.bad_object": "ожидается JSON-объект",
    "settings.reset_alarms.title": "Сброс будильников",
    "settings.reset_alarms.body": "Удалить все будильники? Настройки останутся без изменений.",
    "settings.reset_settings.title": "Сброс настроек",
    "settings.reset_settings.body": "Вернуть настройки к значениям по умолчанию? Будильники останутся.",
    "settings.reset_all.title": "Полный сброс",
    "settings.reset_all.body": "Удалить все будильники И вернуть настройки по умолчанию?",
    "settings.cache.title": "Очистка кеша",
    "settings.cache.done": "Удалено папок __pycache__: {count}.\nПри следующем запуске код будет скомпилирован заново.",
    "settings.cache.clean": "Кеш уже чист — удалять нечего.",
    "settings.language_group": "Язык интерфейса",
    "settings.language.hint": "Язык элементов интерфейса меняется после перезапуска приложения.",
    "settings.language.restart": "Новый язык будет применён после перезапуска приложения.",
    "language.ru": "Русский",
    "language.en": "English",

    #Восстановление данных при запуске
    "recovery.title": "Koala Time",
    "recovery.read_error": "Не удалось прочитать файл данных.\nПодробности — в журнале.",
    "recovery.instance_error": "Не удалось запустить обработку повторных запусков.\n"
                               "Защита от второго экземпляра в этой папке продолжает работать.",
    "recovery.bak": "Файл будильников отсутствовал или был повреждён.\n"
                    "Данные восстановлены из резервной копии (сохранённая ранее версия).\n"
                    "Дополнительные копии — на вкладке «Сервис» в настройках.",
    "recovery.empty": "Не удалось прочитать файл будильников и его резервную копию.\n"
                      "Повреждённые файлы сохранены рядом (с пометкой .corrupt), список начат заново.\n"
                      "При наличии экспортированного файла будильники можно вернуть импортом\n"
                      "на вкладке «Сервис» в настройках.",
    "recovery.config_bak": "Файл настроек отсутствовал или был повреждён.\n"
                           "Настройки восстановлены из резервной копии.",
    "recovery.config_empty": "Не удалось прочитать файл настроек и его резервную копию.\n"
                             "Использованы настройки по умолчанию. Повреждённые файлы сохранены рядом.",

    #Ярлыки Windows
    "shortcut.autostart.description": "Автозапуск Koala Time",
    "shortcut.desktop.description": "Koala Time — будильник",
}

EN = {
    "app.name": "Koala Time",

    "common.save": "Save",
    "common.cancel": "Cancel",
    "common.none": "—",
    "common.json_filter": "JSON (*.json)",
    "name.quoted": "“{name}”",
    "name.value": "“{name}” — {value}",
    "names.separator": ", ",

    "date.full": "{day} {month} {year}",
    "date.full_with_time": "{day} {month} {year}, {time}",
    "date.short": "{month}/{day}/{year}",
    "date.edit": "MM/dd/yyyy",
    "month.1": "January",
    "month.2": "February",
    "month.3": "March",
    "month.4": "April",
    "month.5": "May",
    "month.6": "June",
    "month.7": "July",
    "month.8": "August",
    "month.9": "September",
    "month.10": "October",
    "month.11": "November",
    "month.12": "December",
    "weekday.short.0": "Mon",
    "weekday.short.1": "Tue",
    "weekday.short.2": "Wed",
    "weekday.short.3": "Thu",
    "weekday.short.4": "Fri",
    "weekday.short.5": "Sat",
    "weekday.short.6": "Sun",
    "weekday.acc.0": "on Monday",
    "weekday.acc.1": "on Tuesday",
    "weekday.acc.2": "on Wednesday",
    "weekday.acc.3": "on Thursday",
    "weekday.acc.4": "on Friday",
    "weekday.acc.5": "on Saturday",
    "weekday.acc.6": "on Sunday",
    "humanize.now": "Now",
    "humanize.less_minute": "Less than a minute",
    "humanize.minutes": "In {minutes} min",
    "humanize.today": "Today at {time}",
    "humanize.tomorrow": "Tomorrow at {time}",
    "humanize.weekday": "{day} at {time}",
    "humanize.date": "{date} at {time}",

    "alarm.default_name": "Alarm",
    "alarm.type.once": "One-time",
    "alarm.type.daily": "Daily",
    "alarm.type.weekly": "Weekly",
    "alarm.days.every": "Every day",
    "alarm.days.empty": "No days selected",
    "alarm.error.not_dict": "alarm must be a dictionary",
    "alarm.error.bad_time": "Invalid time: {value}",
    "alarm.error.bad_volume": "Invalid volume: {value}",
    "alarm.error.duplicate_id": "duplicate alarm ID: {alarm_id}",
    "alarm.error.not_found": "alarm not found: {alarm_id}",

    "header.subtitle": "alarm clock",
    "btn.silent": "🔕 Silent mode",
    "btn.silent.tooltip": "Mute all sounds; alarms still go off",
    "btn.settings": "⚙ Settings",
    "btn.settings.tooltip": "Application settings",
    "btn.add": "＋  Add alarm",
    "empty.list": "No alarms yet\n\nClick “Add alarm” to create the first one",
    "caption.no_active": "No active alarms",
    "caption.next": "Next alarm: “{name}” — {when}",
    "delete.title": "Delete alarm",
    "delete.question": "Delete alarm “{name}” ({time})?",
    "alarms.save_fail.title": "Could not save alarms",
    "alarms.save_fail.body": "The change was not applied. See the log for details.",
    "notify.started": "The app is running in the system tray",
    "notify.already_running": "The app is already running",
    "notify.tray_hint": "The app keeps running in the system tray",
    "notify.alarm.title": "Alarm “{name}”",
    "notify.missed": "missed",
    "notify.snoozed": "snoozed",
    "notify.without_sound": ", no sound",
    "notify.sound_error.title": "Sound error",
    "notify.sound_error.body": "Could not play the sound “{sound}”.\n"
                              "Check the file in the sounds folder.",
    "notify.snooze.title": "Alarm snoozed",
    "notify.snooze.body": "{names} — ringing in {minutes} min",

    "card.sound": "🔊 {sound}",
    "card.no_sound": "   •   🔇 no sound",
    "card.notify_only": "   •   🔔 notification",
    "card.done": "   •   ✅ Fired",
    "card.missed": "   •   ⚠ Missed",
    "card.meta": "{sound_text}   •   {type}   •   volume {volume}%",
    "card.disabled": "Disabled",
    "card.fired": "Fired",
    "card.missed_short": "Missed",
    "card.edit.tooltip": "Edit alarm",
    "card.delete.tooltip": "Delete alarm",
    "toggle.tooltip": "Enable / disable alarm",

    "tray.tooltip": "Koala Time",
    "tray.unavailable": "The system tray is unavailable",
    "tray.tooltip.silent": "Koala Time — silent mode",
    "tray.open": "Open Koala Time",
    "tray.silent": "Silent mode",
    "tray.next": "Show next alarm",
    "tray.quit": "Exit application",
    "tray.next.title": "Next alarm",

    "alarmdlg.title.edit": "Edit alarm",
    "alarmdlg.title.new": "New alarm",
    "alarmdlg.name": "Name",
    "alarmdlg.name.placeholder": "For example: Weekday wake-up",
    "alarmdlg.repeat": "Repeat mode",
    "alarmdlg.repeat.once": "One-time (single date)",
    "alarmdlg.repeat.daily": "Every day",
    "alarmdlg.repeat.weekly": "On selected weekdays",
    "alarmdlg.time": "Alarm time",
    "alarmdlg.date": "Alarm date",
    "alarmdlg.days": "Weekdays",
    "alarmdlg.sound": "Sound (WAV files from the sounds folder)",
    "alarmdlg.sound_none": "No sound",
    "alarmdlg.preview": "▶ Preview",
    "alarmdlg.preview.stop": "■ Stop",
    "alarmdlg.preview.tooltip": "Preview the selected sound at the current volume",
    "alarmdlg.volume": "Volume",
    "alarmdlg.volume.value": "{volume} %",
    "alarmdlg.notify_group": "Notification",
    "alarmdlg.silent": "🔇 No sound — the window appears silently",
    "alarmdlg.notify_only": "🔔 No alarm window — system notification only",
    "alarmdlg.notify_only.tooltip": "A system notification with the name and time is shown instead of a window.\n"
                                    "Sound (unless muted) plays three times — there is no stop button.",
    "alarmdlg.silent_hint": "The global silent mode overrides these options.",
    "alarmdlg.sounds_empty": "— no WAV files in the sounds folder —",
    "alarmdlg.sound_missing": "{sound} (file missing)",
    "alarmdlg.default_name": "Alarm {time}",
    "alarmdlg.preview.title": "No sound",
    "alarmdlg.preview.body": "Put WAV files into the app's sounds folder and try again.",
    "alarmdlg.preview.error": "Could not play the selected sound file.\n"
                             "Check the file in the sounds folder (WAV files are supported).",
    "alarmdlg.duplicate.title": "Similar alarm",
    "alarmdlg.duplicate.body": "Alarm “{name}” already goes off at the same time\n"
                               "({time}, {days}).\n\nAdd another one?",
    "alarmdlg.days_warn.title": "Weekdays",
    "alarmdlg.days_warn.body": "Select at least one weekday.",
    "alarmdlg.past.title": "Time in the past",
    "alarmdlg.past.body": "The selected date and time have already passed. This alarm will be marked as missed.\n"
                          "Save anyway?",

    "ring.window_title": "Alarm — Koala Time",
    "ring.title": "Alarm!",
    "ring.name_default": "Alarm",
    "ring.badge.missed": "missed — ringing now",
    "ring.badge.snoozed": "snoozed",
    "ring.silent_note": "Silent mode: ringing without sound",
    "ring.sound_error": "Sound file not found or cannot be played.\n"
                        "Check the sounds folder (WAV files are supported).",
    "ring.snooze": "Snooze ▾",
    "ring.snooze.minutes": "{minutes} minutes",
    "ring.stop": "Stop",

    "settings.title": "Settings — Koala Time",
    "settings.tab.general": "General",
    "settings.tab.sounds": "Sounds",
    "settings.tab.behavior": "Alarm behavior",
    "settings.tab.service": "Service",
    "settings.silent": "Silent mode (no sound; alarms still go off)",
    "settings.close_group": "Window close button",
    "settings.close.tray": "Minimize to tray (the app keeps running)",
    "settings.close.exit": "Exit the application",
    "settings.start_group": "Startup",
    "settings.autostart": "Start Koala Time at Windows login",
    "settings.autostart.tooltip": "A shortcut is created in the Startup folder. Moving the app folder updates it automatically.",
    "settings.autostart.fail": "Could not change the startup setting. It has been saved as disabled;\n"
                              "check the actual shortcut state manually. See the log for details.",
    "settings.autostart.sync_fail": "Could not synchronize the startup setting with Windows.\n"
                                   "Check the shortcut state manually. See the log for details.",
    "settings.save_fail.title": "Could not save settings",
    "settings.save_fail.body": "The change was not applied. See the log for details.",
    "settings.rollback_fail.title": "Could not undo the change",
    "settings.rollback_fail.body": "The service change is still applied. Try Cancel again;\n"
                                  "see the log for details.",
    "settings.start_to_tray": "Start minimized to the tray",
    "settings.start_to_tray.tooltip": "The window appears briefly and then hides in the tray.\n"
                                      "Double-click the tray icon to open it.",
    "settings.desktop_shortcut": "Create a desktop shortcut",
    "settings.sounds.info": "WAV files are supported.\n\n"
                            "Put WAV files into the app's sounds folder —\n"
                            "they appear in the alarm sound list automatically.\n\n"
                            "Sounds folder:\n{path}",
    "settings.sounds.count": "Sounds found: {count}",
    "settings.sounds.empty": "\nThere are no WAV files in the folder yet.",
    "settings.sounds.open": "Open the sounds folder",
    "settings.behavior.info": "If the computer was off or asleep when an alarm was due,\n"
                              "the app must decide what to do with the missed alarm:",
    "settings.missed.skip": "Skip missed alarms (recommended)",
    "settings.missed.fire": "Ring right after startup or wake-up",
    "settings.grace.label": "Catch-up window, at most",
    "settings.grace.suffix": " min",
    "settings.grace.tooltip": "A missed alarm rings if no more than this time has passed",
    "settings.backup": "Back up alarms",
    "settings.restore": "Restore alarms from a file",
    "settings.export": "Export settings to a file",
    "settings.import": "Import settings from a file",
    "settings.reset_alarms": "Reset the alarm list",
    "settings.reset_settings": "Reset settings",
    "settings.reset_all": "Full reset (alarms and settings)",
    "settings.logs": "Open the logs folder",
    "settings.pycache": "Clear Python cache (__pycache__)",
    "settings.pycache.tooltip": "Removes the project's __pycache__ folders (venv is skipped).\n"
                                "Useful after editing source code.",
    "settings.shortcut.title": "Shortcut",
    "settings.shortcut.ok": "The shortcut has been created on the desktop.",
    "settings.shortcut.fail": "Could not create the shortcut. See the log for details.",
    "settings.backup.title": "Backup",
    "settings.backup.ok": "Backup saved:\n{path}",
    "settings.backup.fail": "The alarms file has not been created yet.",
    "settings.restore.pick": "Choose an alarms file",
    "settings.import.title": "Import",
    "settings.import.read_fail": "Could not read or recognize the file.\n"
                                 "Check the JSON format. See the log for details.",
    "settings.no_valid_alarms": "The file contains no valid alarms.",
    "settings.import.alarms.title": "Import alarms",
    "settings.import.alarms.question": "Replace the current list ({current}) with {alarms} from the file?",
    "settings.import.alarms.ok": "Imported: {alarms}.",
    "settings.export.title": "Export",
    "settings.export.pick": "Where to save the settings",
    "settings.export.ok": "Settings saved.",
    "settings.export.fail": "Could not save the file.\n"
                            "Check the path and access permissions. See the log for details.",
    "settings.import.settings.pick": "Choose a settings file",
    "settings.import.settings.ok": "Settings applied.",
    "settings.bad_structure": "unrecognized file structure",
    "settings.bad_object": "a JSON object is expected",
    "settings.reset_alarms.title": "Reset alarms",
    "settings.reset_alarms.body": "Delete all alarms? Settings will be left unchanged.",
    "settings.reset_settings.title": "Reset settings",
    "settings.reset_settings.body": "Restore default settings? Alarms will be left unchanged.",
    "settings.reset_all.title": "Full reset",
    "settings.reset_all.body": "Delete all alarms and restore default settings?",
    "settings.cache.title": "Cache cleanup",
    "settings.cache.done": "Removed __pycache__ folders: {count}.\nThe code will be compiled again on the next run.",
    "settings.cache.clean": "The cache is already clean.",
    "settings.language_group": "Interface language",
    "settings.language.hint": "Interface labels change after the application is restarted.",
    "settings.language.restart": "The new language will be applied after restarting the application.",
    "language.ru": "Русский",
    "language.en": "English",

    "recovery.title": "Koala Time",
    "recovery.read_error": "Could not read a data file.\nSee the log for details.",
    "recovery.instance_error": "Could not start the second-launch handler.\n"
                               "Single-instance protection in this folder still works.",
    "recovery.bak": "The alarms file was missing or corrupted.\n"
                    "Data has been restored from the backup (a previously saved version).\n"
                    "Additional copies are available on the Service tab in settings.",
    "recovery.empty": "Could not read the alarms file or its backup.\n"
                      "Corrupted files were kept nearby (marked .corrupt) and the list was reset.\n"
                      "If you exported your alarms, you can import them on the Service tab in settings.",
    "recovery.config_bak": "The settings file was missing or corrupted.\n"
                           "Settings have been restored from the backup.",
    "recovery.config_empty": "Could not read the settings file or its backup.\n"
                             "Default settings were used. Corrupted files were kept nearby.",

    "shortcut.autostart.description": "Start Koala Time",
    "shortcut.desktop.description": "Koala Time — alarm clock",
}

# Журнальные сообщения. Плейсхолдеры оставляем в стиле logging (%s),
# чтобы строки можно было напрямую передавать в log.info/warning/error.
LOG_RU = {
    "log.start": "=== Запуск Koala Time ===",
    "log.stop": "=== Завершение Koala Time ===",
    "log.old_logs_cleaned": "Удалено старых журналов: %s",
    "log.old_logs_cleanup_failed": "Не удалось очистить старые журналы %s: %s",
    "log.app_id_fail": "Не удалось задать AppUserModelID: %s",
    "log.already_running": "Обнаружен уже запущенный экземпляр — завершаемся",
    "log.instance_server_failed": "Не удалось запустить сервер одиночного экземпляра: %s",
    "log.instance_lock_not_held": "Блокировка одиночного экземпляра не удерживается",
    "log.alarms_from_bak": "Список будильников восстановлен из резервной копии",
    "log.config_from_bak": "Настройки восстановлены из резервной копии",
    "log.config_defaults_after_failure": "После ошибки использованы настройки по умолчанию",
    "log.empty_after_crash": "Запуск с пустым списком будильников после сбоя",
    "log.tray_unavailable": "Системный трей недоступен: %s",
    "log.minimized_on_start": "Сворачиваю в трей сразу после запуска",
    "log.main_ready": "Главное окно создано, приложение готово",
    "log.state_save_failed": "Не удалось сохранить состояние будильника: %s",
    "log.settings_save_failed": "Не удалось сохранить настройки: %s",
    "log.autostart_sync_failed": "Не удалось синхронизировать автозапуск с Windows",

    "log.snoozed": "Отложено на %s мин: %s",
    "log.catch_up": "Догоняю пропущенный будильник «%s» (%s)",
    "log.one_time_missed": "Разовый будильник «%s» пропущен (время %s)",
    "log.alarm_error": "Ошибка обработки будильника: %s",
    "log.firing": "Срабатывание будильников: %s",
    "log.firing.item": "«{name}» ({time})",

    "log.uncaught": "Необработанное исключение",

    "log.sound_missing": "Файл звука не найден: %s",
    "log.sound_invalid_path": "Недопустимое имя или путь звукового файла",
    "log.play_error": "Ошибка воспроизведения %s: %s",
    "log.play_error_generic": "Ошибка воспроизведения звука: %s",

    "log.file_corrupt": "Повреждён файл %s: %s",
    "log.file_read_error": "Ошибка чтения файла %s: %s",
    "log.main_missing": "Основной файл %s отсутствует — проверяю резервную копию",
    "log.bak_corrupt": "Повреждён резервный файл %s: %s",
    "log.write_error": "Ошибка записи %s: %s",
    "log.alarms_restored": "Будильники восстановлены из резервной копии",
    "log.restore_failed": "Файл будильников повреждён, восстановить данные не удалось",
    "log.alarms_bad_structure": "Некорректная структура файла будильников",
    "log.config_bad_structure": "Некорректная структура файла настроек",
    "log.safety_copy": "Сохраняется пустой список, но в файле %s будильников — создаю страховочную копию",
    "log.pre_save_check_failed": "Не удалось проверить файл перед сохранением: %s",
    "log.backup_created": "Создана резервная копия: %s",
    "log.backup_failed": "Не удалось создать резервную копию: %s",

    "log.identity_registered": "Имя приложения зарегистрировано: %s -> «%s»",
    "log.identity_failed": "Не удалось зарегистрировать имя приложения: %s",
    "log.shortcut_created": "Создан ярлык: %s",
    "log.shortcut_failed": "Не удалось создать ярлык %s: %s%s",
    "log.shortcut_failed_alt": "Не удалось создать ярлык %s: %s",
    "log.shortcut_removed": "Удалён ярлык: %s",
    "log.shortcut_remove_failed": "Не удалось удалить ярлык %s: %s",
    "log.desktop_dir_failed": "Не удалось определить папку рабочего стола: %s",
    "log.open_folder_failed": "Не удалось открыть папку %s: %s",
    "log.cache_cleaned": "Очищен кеш Python: %s",
    "log.cache_clean_failed": "Не удалось очистить %s: %s",
    "log.autostart_meta_fail": "Не удалось сохранить признак ярлыка автозапуска: %s",

    "log.second_instance": "Запуск второго экземпляра — показываю окно работающей копии",
    "log.alarm_created": "Создан будильник «%s» (%s %s)",
    "log.alarm_changed": "Изменён будильник «%s»",
    "log.alarm_deleted": "Удалён будильник «%s»",
    "log.alarm_state": "Будильник «%s»: %s",
    "log.alarm_enabled": "включён",
    "log.alarm_disabled": "отключён",
    "log.sound_failed": "Звук для «%s» не воспроизведён",
    "log.notify": "Уведомление по будильнику «%s» (%s)",
    "log.minimized": "Окно свернуто в трей",
    "log.tray_missing_exit": "Трей недоступен — завершаем приложение вместо скрытия окна",
    "log.window_closed": "Окно закрыто — завершение приложения",

    "log.import_read_failed": "Не удалось прочитать импортируемый файл %s: %s",
    "log.export_failed": "Не удалось сохранить экспортируемый файл %s: %s",
    "log.rollback_failed": "Не удалось откатить изменение при отмене: %s",
    "log.icon_generated": "Сгенерирован значок приложения: %s",
    "log.icon_generate_failed": "Не удалось сгенерировать значок приложения: %s",
    "log.tray_notify_failed": "Не удалось показать уведомление в трее: %s",
    "log.assets_ready": "Готово:",
}

LOG_EN = {
    "log.start": "=== Koala Time started ===",
    "log.stop": "=== Koala Time shutting down ===",
    "log.old_logs_cleaned": "Removed %s old log files",
    "log.old_logs_cleanup_failed": "Could not clean old logs %s: %s",
    "log.app_id_fail": "Failed to set AppUserModelID: %s",
    "log.already_running": "Another instance is already running — exiting",
    "log.instance_server_failed": "Could not start the single-instance server: %s",
    "log.instance_lock_not_held": "Single-instance lock is not held",
    "log.alarms_from_bak": "Alarms restored from backup",
    "log.config_from_bak": "Settings restored from backup",
    "log.config_defaults_after_failure": "Default settings used after a failure",
    "log.empty_after_crash": "Starting with an empty alarm list after a failure",
    "log.tray_unavailable": "System tray is unavailable: %s",
    "log.minimized_on_start": "Minimizing to tray right after startup",
    "log.main_ready": "Main window created, application is ready",
    "log.state_save_failed": "Could not save alarm state: %s",
    "log.settings_save_failed": "Could not save settings: %s",
    "log.autostart_sync_failed": "Could not synchronize the startup setting with Windows",

    "log.snoozed": "Snoozed for %s min: %s",
    "log.catch_up": "Catching up missed alarm '%s' (%s)",
    "log.one_time_missed": "One-time alarm '%s' was missed (time %s)",
    "log.alarm_error": "Error processing alarm: %s",
    "log.firing": "Firing alarms: %s",
    "log.firing.item": "“{name}” ({time})",

    "log.uncaught": "Unhandled exception",

    "log.sound_missing": "Sound file not found: %s",
    "log.sound_invalid_path": "Invalid sound filename or path",
    "log.play_error": "Playback error %s: %s",
    "log.play_error_generic": "Sound playback error: %s",

    "log.file_corrupt": "File %s is corrupted: %s",
    "log.file_read_error": "Could not read file %s: %s",
    "log.main_missing": "Main file %s is missing — checking backup",
    "log.bak_corrupt": "Backup file %s is corrupted: %s",
    "log.write_error": "Error writing %s: %s",
    "log.alarms_restored": "Alarms restored from backup",
    "log.restore_failed": "Alarms file is corrupted, data could not be restored",
    "log.alarms_bad_structure": "Invalid alarms file structure",
    "log.config_bad_structure": "Invalid settings file structure",
    "log.safety_copy": "Saving an empty list, but the file contains %s alarms — creating a safety copy",
    "log.pre_save_check_failed": "Could not check the file before saving: %s",
    "log.backup_created": "Backup created: %s",
    "log.backup_failed": "Failed to create backup: %s",

    "log.identity_registered": "Application identity registered: %s -> '%s'",
    "log.identity_failed": "Failed to register application identity: %s",
    "log.shortcut_created": "Shortcut created: %s",
    "log.shortcut_failed": "Failed to create shortcut %s: %s%s",
    "log.shortcut_failed_alt": "Failed to create shortcut %s: %s",
    "log.shortcut_removed": "Shortcut removed: %s",
    "log.shortcut_remove_failed": "Failed to remove shortcut %s: %s",
    "log.desktop_dir_failed": "Could not determine the Desktop folder: %s",
    "log.open_folder_failed": "Failed to open folder %s: %s",
    "log.cache_cleaned": "Python cache cleaned: %s",
    "log.cache_clean_failed": "Failed to clean %s: %s",
    "log.autostart_meta_fail": "Failed to save autostart shortcut marker: %s",

    "log.second_instance": "Second instance started — showing the running copy's window",
    "log.alarm_created": "Alarm created: '%s' (%s %s)",
    "log.alarm_changed": "Alarm changed: '%s'",
    "log.alarm_deleted": "Alarm deleted: '%s'",
    "log.alarm_state": "Alarm '%s': %s",
    "log.alarm_enabled": "enabled",
    "log.alarm_disabled": "disabled",
    "log.sound_failed": "Sound for '%s' was not played",
    "log.notify": "Notification for alarm '%s' (%s)",
    "log.minimized": "Window minimized to tray",
    "log.tray_missing_exit": "Tray unavailable — exiting instead of hiding the window",
    "log.window_closed": "Window closed — shutting down",

    "log.import_read_failed": "Could not read imported file %s: %s",
    "log.export_failed": "Could not save exported file %s: %s",
    "log.rollback_failed": "Failed to roll back a change on cancel: %s",
    "log.icon_generated": "Application icon generated: %s",
    "log.icon_generate_failed": "Failed to generate application icon: %s",
    "log.tray_notify_failed": "Failed to show tray notification: %s",
    "log.assets_ready": "Done:",
}

RU.update(LOG_RU)
EN.update(LOG_EN)

_LANGUAGE = DEFAULT_LANGUAGE


def set_language(code: str) -> None:
    """Устанавливает текущий язык. Неизвестные коды откатываются на русский."""
    global _LANGUAGE
    _LANGUAGE = code if code in languages() else DEFAULT_LANGUAGE


def language() -> str:
    return _LANGUAGE


def languages() -> list[str]:
    return [DEFAULT_LANGUAGE, "en"]


def plural_alarm(count: int) -> str:
    """Возвращает число и правильно согласованное слово «будильник»/«alarm»."""
    count = int(count)
    if _LANGUAGE == "ru":
        tail = count % 100
        if 11 <= tail <= 19:
            word = "будильников"
        elif count % 10 == 1:
            word = "будильник"
        elif count % 10 in (2, 3, 4):
            word = "будильника"
        else:
            word = "будильников"
    else:
        word = "alarm" if count == 1 else "alarms"
    return f"{count} {word}"


def install_qt_translations(app):
    """Устанавливает перевод стандартных диалогов Qt для выбранного языка.

    Возвращает загруженный QTranslator либо None, если файл перевода недоступен.
    Ссылка на переводчик хранится в приложении, чтобы он не был уничтожен сборщиком мусора.
    """
    import os
    import sys

    import PySide6
    from PySide6.QtCore import QTranslator

    previous = getattr(app, "_koala_qt_translator", None)
    if previous is not None:
        app.removeTranslator(previous)
        previous.deleteLater()
        app._koala_qt_translator = None

    filename = f"qtbase_{language()}.qm"
    directories = []
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        directories.append(os.path.join(bundle, "PySide6", "translations"))
    module_file = getattr(PySide6, "__file__", None)
    if module_file:
        directories.append(os.path.join(os.path.dirname(module_file), "translations"))

    translator = QTranslator()
    for directory in dict.fromkeys(directories):
        if translator.load(filename, directory) and not translator.isEmpty():
            app.installTranslator(translator)
            app._koala_qt_translator = translator
            return translator
    translator.deleteLater()
    return None


def t(key: str, **kwargs) -> str:
    """Возвращает строку для текущего языка с подстановкой ``{placeholders}``."""
    table = RU if _LANGUAGE == "ru" else EN
    text = table.get(key)
    if text is None:
        text = RU.get(key, key)
    return text.format(**kwargs) if kwargs else text
