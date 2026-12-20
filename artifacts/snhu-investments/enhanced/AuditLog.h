// AuditLog.h
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// The original program kept no record of anything, so if a client's service got
// changed there was no way to know who did it or what it used to be. Green Pace
// Principle 7 calls for Triple-A security: authentication, authorization, and
// accounting. This class handles the accounting part by appending a timestamped
// line to audit.log for every login attempt, lockout, logout, and service change.

#ifndef AUDIT_LOG_H
#define AUDIT_LOG_H

#include <ctime>
#include <fstream>
#include <string>

class AuditLog
{
public:
    explicit AuditLog(const std::string& path) : path_(path)
    {
    }

    // Appends one entry. Returns false if the file could not be written, so the
    // caller can refuse to make an unlogged change.
    bool record(const std::string& user, const std::string& action,
                const std::string& details) const
    {
        std::ofstream file(path_, std::ios::app);
        if (!file.is_open())
        {
            return false;
        }
        file << timestamp() << " | user=" << clean(user)
             << " | action=" << clean(action)
             << " | " << clean(details) << "\n";
        return static_cast<bool>(file);
    }

    const std::string& path() const
    {
        return path_;
    }

private:
    // Local date and time, for example 2026-11-22 18:40:05
    static std::string timestamp()
    {
        std::time_t now = std::time(nullptr);
        std::tm local{};
        localtime_r(&now, &local);   // thread-safe version of localtime on Linux
        char buffer[20];
        std::strftime(buffer, sizeof(buffer), "%Y-%m-%d %H:%M:%S", &local);
        return buffer;
    }

    // Swaps out newlines and the | separator so nobody can type a username that
    // fakes an extra log line (log injection). Usernames are already limited to
    // letters and numbers, but this keeps the log safe even if that changes.
    static std::string clean(const std::string& text)
    {
        std::string safe = text;
        for (char& c : safe)
        {
            if (c == '\n' || c == '\r' || c == '|')
            {
                c = '_';
            }
        }
        return safe;
    }

    std::string path_;
};

#endif
