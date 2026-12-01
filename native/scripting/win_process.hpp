#pragma once
// Starting a worker on Windows: UTF-8 arguments, only the worker's own pipes inherited
// (sockets are inheritable there by default, and a long-lived child would keep the
// listening port and every session open), and a job that ends it with the server.
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

#include <algorithm>
#include <string>
#include <vector>

namespace vita::scripting::win {

inline std::wstring wide(const std::string& utf8) {
    const int n = MultiByteToWideChar(CP_UTF8, 0, utf8.data(), static_cast<int>(utf8.size()), nullptr, 0);
    std::wstring out(static_cast<std::size_t>(n), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, utf8.data(), static_cast<int>(utf8.size()), out.data(), n);
    return out;
}

// Quoted the way CommandLineToArgvW and the C runtime read it back.
inline std::string quoted(const std::string& a) {
    std::string q = "\"";
    unsigned slashes = 0;
    for (char c : a) {
        if (c == '\\') { ++slashes; continue; }
        if (c == '"') { q.append(slashes * 2 + 1, '\\'); q += c; slashes = 0; continue; }
        q.append(slashes, '\\'); slashes = 0; q += c;
    }
    q.append(slashes * 2, '\\');
    return q + '"';
}

// Whole number from the environment, or the fallback when absent or out of range.
inline unsigned long limit_from_env(const wchar_t* name, unsigned long fallback, unsigned long min, unsigned long max) {
    const wchar_t* text = _wgetenv(name);
    if (!text || !*text) return fallback;
    wchar_t* end = nullptr;
    const unsigned long value = wcstoul(text, &end, 10);
    return *end || value < min || value > max ? fallback : value;
}

struct Child {
    HANDLE process = nullptr, job = nullptr;
    HANDLE input = nullptr;   // write end of its stdin
    HANDLE output = nullptr;  // read end of its stdout

    Child() = default;
    Child(const Child&) = delete;
    Child& operator=(const Child&) = delete;
    ~Child() {
        close_input();
        for (HANDLE h : {output, process, job}) if (h) CloseHandle(h);
    }
    void close_input() {
        if (input) CloseHandle(input);
        input = nullptr;
    }
    // With its descendants: node and dotnet may have started their own.
    void terminate() {
        if (!job || !TerminateJobObject(job, 1)) TerminateProcess(process, 1);
    }

    bool start(const std::vector<std::string>& argv) {
        SECURITY_ATTRIBUTES sa{};
        sa.nLength = sizeof(sa);
        sa.bInheritHandle = TRUE;
        HANDLE in_read = nullptr, out_write = nullptr, error = nullptr;
        if (!CreatePipe(&in_read, &input, &sa, 0)) { input = nullptr; return false; }
        if (!CreatePipe(&output, &out_write, &sa, 0)) { output = nullptr; CloseHandle(in_read); return false; }
        SetHandleInformation(input, HANDLE_FLAG_INHERIT, 0);
        SetHandleInformation(output, HANDLE_FLAG_INHERIT, 0);
        // A duplicate: the server's own stderr may not be inheritable, or not exist at all.
        const HANDLE own_error = GetStdHandle(STD_ERROR_HANDLE);
        if (!own_error || own_error == INVALID_HANDLE_VALUE ||
            !DuplicateHandle(GetCurrentProcess(), own_error, GetCurrentProcess(), &error, 0, TRUE, DUPLICATE_SAME_ACCESS))
            error = CreateFileW(L"NUL", GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, nullptr);

        job = CreateJobObjectW(nullptr, nullptr);
        if (job) {
            JOBOBJECT_EXTENDED_LIMIT_INFORMATION limit{};
            limit.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
            // Resource policy: a script that leaks or spins must not take the server with it.
            // Memory counts the worker and its descendants; 0 turns a limit off.
            const auto megabytes = limit_from_env(L"VITA_SCRIPT_MEMORY_MB", 1024, 0, 1048576);
            if (megabytes) {
                limit.BasicLimitInformation.LimitFlags |= JOB_OBJECT_LIMIT_JOB_MEMORY;
                limit.JobMemoryLimit = static_cast<SIZE_T>(std::max(64UL, megabytes)) << 20;
            }
            limit.BasicLimitInformation.LimitFlags |= JOB_OBJECT_LIMIT_PRIORITY_CLASS | JOB_OBJECT_LIMIT_ACTIVE_PROCESS;
            limit.BasicLimitInformation.PriorityClass = BELOW_NORMAL_PRIORITY_CLASS;
            limit.BasicLimitInformation.ActiveProcessLimit = 16;
            SetInformationJobObject(job, JobObjectExtendedLimitInformation, &limit, sizeof(limit));
            if (const auto percent = limit_from_env(L"VITA_SCRIPT_CPU_PERCENT", 0, 1, 100)) {
                JOBOBJECT_CPU_RATE_CONTROL_INFORMATION cpu{};
                cpu.ControlFlags = JOB_OBJECT_CPU_RATE_CONTROL_ENABLE | JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP;
                cpu.CpuRate = percent * 100;
                SetInformationJobObject(job, JobObjectCpuRateControlInformation, &cpu, sizeof(cpu));
            }
        }

        std::string line;
        for (const auto& a : argv) { if (!line.empty()) line += ' '; line += quoted(a); }
        std::wstring command = wide(line);
        const std::wstring program = wide(argv[0]);

        STARTUPINFOEXW si{};
        si.StartupInfo.cb = sizeof(si);
        si.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
        si.StartupInfo.hStdInput = in_read;
        si.StartupInfo.hStdOutput = out_write;
        si.StartupInfo.hStdError = error;
        HANDLE inherited[] = {in_read, out_write, error};
        SIZE_T size = 0;
        InitializeProcThreadAttributeList(nullptr, 1, 0, &size);
        std::vector<unsigned char> storage(size);
        si.lpAttributeList = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(storage.data());
        bool started = false;
        if (InitializeProcThreadAttributeList(si.lpAttributeList, 1, 0, &size)) {
            PROCESS_INFORMATION pi{};
            if (UpdateProcThreadAttribute(si.lpAttributeList, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST, inherited,
                                          sizeof(inherited), nullptr, nullptr) &&
                CreateProcessW(program.c_str(), command.data(), nullptr, nullptr, TRUE,
                               CREATE_NO_WINDOW | CREATE_SUSPENDED | EXTENDED_STARTUPINFO_PRESENT, nullptr, nullptr,
                               &si.StartupInfo, &pi)) {
                started = true;
                process = pi.hProcess;
                if (job) AssignProcessToJobObject(job, process);
                ResumeThread(pi.hThread);
                CloseHandle(pi.hThread);
            }
            DeleteProcThreadAttributeList(si.lpAttributeList);
        }
        CloseHandle(in_read);
        CloseHandle(out_write);
        if (error && error != INVALID_HANDLE_VALUE) CloseHandle(error);
        return started;
    }
};

} // namespace vita::scripting::win
#endif
