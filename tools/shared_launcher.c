/* Tiny Windows launcher for Koala Time using external Python + shared .venv. */
#include <windows.h>

#include <stdlib.h>
#include <wchar.h>

#define PATH_CAP 32768

static void join_path(wchar_t *out, const wchar_t *left, const wchar_t *right) {
    size_t len = wcslen(left);
    if (len == 0) {
        wcsncpy(out, right, PATH_CAP - 1);
        out[PATH_CAP - 1] = L'\0';
        return;
    }
    wchar_t last = left[len - 1];
    _snwprintf(out, PATH_CAP, L"%s%s%s", left,
               (last == L'\\' || last == L'/') ? L"" : L"\\", right);
    out[PATH_CAP - 1] = L'\0';
}

static int file_exists(const wchar_t *path) {
    DWORD attr = GetFileAttributesW(path);
    return attr != INVALID_FILE_ATTRIBUTES && !(attr & FILE_ATTRIBUTE_DIRECTORY);
}

static void parent_path(wchar_t *path) {
    wchar_t *slash = wcsrchr(path, L'\\');
    wchar_t *slash_alt = wcsrchr(path, L'/');
    if (slash_alt && (!slash || slash_alt > slash)) {
        slash = slash_alt;
    }
    if (slash) {
        *slash = L'\0';
    }
}

static void fail(const wchar_t *title, const wchar_t *message) {
    MessageBoxW(NULL, message, title, MB_OK | MB_ICONERROR);
}

static const wchar_t *env_non_empty(const wchar_t *name) {
    const wchar_t *value = _wgetenv(name);
    return (value && value[0]) ? value : NULL;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE prev_instance,
                    PWSTR command_line, int show_command) {
    (void)instance;
    (void)prev_instance;
    (void)command_line;
    (void)show_command;

    wchar_t app_dir[PATH_CAP] = L"";
    wchar_t exe_dir[PATH_CAP] = L"";
    wchar_t exe_path[PATH_CAP] = L"";
    wchar_t candidate[PATH_CAP] = L"";
    wchar_t shared_venv[PATH_CAP] = L"";
    wchar_t pythonw[PATH_CAP] = L"";
    wchar_t target[PATH_CAP] = L"";
    wchar_t command[PATH_CAP * 2 + 16] = L"";

    const wchar_t *app_override = env_non_empty(L"KOALA_APP_DIR");
    const wchar_t *venv_override = env_non_empty(L"KOALA_SHARED_VENV");

    if (app_override) {
        wcsncpy(app_dir, app_override, PATH_CAP - 1);
        app_dir[PATH_CAP - 1] = L'\0';
    } else {
        DWORD len = GetModuleFileNameW(NULL, exe_path, PATH_CAP);
        if (len == 0 || len >= PATH_CAP) {
            fail(L"Koala Time Shared", L"Could not determine launcher path.");
            return 1;
        }
        wcsncpy(exe_dir, exe_path, PATH_CAP - 1);
        exe_dir[PATH_CAP - 1] = L'\0';
        parent_path(exe_dir);

        /* Support EXE at project root, build_shared/, dist-shared/, or any output dir. */
        join_path(candidate, exe_dir, L"main.py");
        if (file_exists(candidate)) {
            wcsncpy(app_dir, exe_dir, PATH_CAP - 1);
        } else {
            wchar_t parent[PATH_CAP];
            wcsncpy(parent, exe_dir, PATH_CAP - 1);
            parent[PATH_CAP - 1] = L'\0';
            parent_path(parent);
            join_path(candidate, parent, L"main.py");
            if (file_exists(candidate)) {
                wcsncpy(app_dir, parent, PATH_CAP - 1);
            } else {
                DWORD cwd_len = GetCurrentDirectoryW(PATH_CAP, candidate);
                if (cwd_len > 0 && cwd_len < PATH_CAP) {
                    wchar_t cwd_main[PATH_CAP];
                    join_path(cwd_main, candidate, L"main.py");
                    if (file_exists(cwd_main)) {
                        wcsncpy(app_dir, candidate, PATH_CAP - 1);
                    }
                }
            }
        }
    }

    if (app_dir[0] == L'\0') {
        fail(L"Koala Time Shared",
             L"main.py not found. Set KOALA_APP_DIR to the Koala Time project folder.");
        return 1;
    }

    join_path(target, app_dir, L"main.py");
    if (!file_exists(target)) {
        wchar_t message[PATH_CAP + 128];
        _snwprintf(message, PATH_CAP + 128,
                   L"main.py not found in app directory:\n%s", app_dir);
        message[PATH_CAP + 127] = L'\0';
        fail(L"Koala Time Shared", message);
        return 1;
    }

    if (venv_override) {
        wcsncpy(shared_venv, venv_override, PATH_CAP - 1);
        shared_venv[PATH_CAP - 1] = L'\0';
    } else {
        const wchar_t *home = env_non_empty(L"USERPROFILE");
        if (!home) {
            fail(L"Koala Time Shared",
                 L"USERPROFILE is not set; set KOALA_SHARED_VENV explicitly.");
            return 1;
        }
        join_path(shared_venv, home, L".venv");
    }

    join_path(pythonw, shared_venv, L"Scripts\\pythonw.exe");
    if (!file_exists(pythonw)) {
        wchar_t message[PATH_CAP + 256];
        _snwprintf(message, PATH_CAP + 256,
                   L"Shared Python was not found:\n%s\n\n"
                   L"Run setup_shared_venv.bat or set KOALA_SHARED_VENV.",
                   pythonw);
        message[PATH_CAP + 255] = L'\0';
        fail(L"Koala Time Shared", message);
        return 1;
    }

    _snwprintf(command, PATH_CAP * 2 + 16, L"\"%s\" \"%s\"", pythonw, target);
    command[PATH_CAP * 2 + 15] = L'\0';

    STARTUPINFOW startup_info;
    PROCESS_INFORMATION process_info;
    ZeroMemory(&startup_info, sizeof(startup_info));
    ZeroMemory(&process_info, sizeof(process_info));
    startup_info.cb = sizeof(startup_info);

    if (!CreateProcessW(
            pythonw,
            command,
            NULL,
            NULL,
            FALSE,
            CREATE_NO_WINDOW,
            NULL,
            app_dir,
            &startup_info,
            &process_info)) {
        wchar_t message[PATH_CAP + 256];
        DWORD error_code = GetLastError();
        _snwprintf(message, PATH_CAP + 256,
                   L"Could not start:\n%s\n\nWindows error: %lu", pythonw, error_code);
        message[PATH_CAP + 255] = L'\0';
        fail(L"Koala Time Shared", message);
        return 1;
    }

    CloseHandle(process_info.hThread);
    CloseHandle(process_info.hProcess);
    return 0;
}
