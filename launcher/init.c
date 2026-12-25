/* Source for init.exe: runs the init.bat that sits beside it.
   Rebuild (see "Rebuilding init.exe" in README.md) only if this file changes;
   edits to init.bat take effect without a rebuild. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

#define PATH_CAPACITY 32768

static wchar_t folder[PATH_CAPACITY];

/* Stay alive on Ctrl+C so the server can shut down before the window closes. */
static BOOL WINAPI ignore_ctrl_c(DWORD event) {
    return event == CTRL_C_EVENT || event == CTRL_BREAK_EVENT;
}

static int fail(const char *message) {
    fprintf(stderr, "%s\nPress Enter to close.", message);
    getchar();
    return 1;
}

int main(void) {
    DWORD length = GetModuleFileNameW(NULL, folder, PATH_CAPACITY);
    wchar_t *slash = length && length < PATH_CAPACITY ? wcsrchr(folder, L'\\') : NULL;
    if (!slash) return fail("Could not find the app folder.");
    slash[1] = L'\0';

    if (!SetCurrentDirectoryW(folder) || GetFileAttributesW(L"init.bat") == INVALID_FILE_ATTRIBUTES)
        return fail("init.bat was not found. Keep init.exe in the Verse Display Server folder.");

    SetConsoleCtrlHandler(ignore_ctrl_c, TRUE);

    /* A relative name avoids quoting problems with unusual folder names. */
    wchar_t command[] = L"cmd.exe /d /c .\\init.bat";
    STARTUPINFOW startup = {.cb = sizeof startup};
    PROCESS_INFORMATION process;
    if (!CreateProcessW(NULL, command, NULL, NULL, TRUE, 0, NULL, NULL, &startup, &process))
        return fail("Could not start init.bat.");

    DWORD status = 1;
    WaitForSingleObject(process.hProcess, INFINITE);
    GetExitCodeProcess(process.hProcess, &status);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return (int)status;
}
