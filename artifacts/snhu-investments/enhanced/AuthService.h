// AuthService.h
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// This class replaces CheckUserPermissionAccess and the login loop in main. The
// original login had four problems I documented in CS-410 Project Two:
//   VULNERABILITY 1: the password "123" was hard coded in plain text
//   VULNERABILITY 2: the username buffer could overflow
//   VULNERABILITY 3: unlimited password guesses
//   VULNERABILITY 8: a local password variable hid the global one
// The username was also never checked at all. Any name worked as long as the
// password was "123".
//
// Now there is no password anywhere in the source code. An administrator creates
// an account once with ./SNHUInvestments --setup, and the program saves the
// username, a random salt, and a salted hash of the password to credentials.dat.
// At login the program hashes what the user typed with the same salt and compares
// the result. Both the username and the password have to match, and three
// failures locks the user out (Green Pace Principles 5 and 7).

#ifndef AUTH_SERVICE_H
#define AUTH_SERVICE_H

#include <cctype>
#include <cstddef>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>

#include <sys/stat.h>   // chmod, to make credentials.dat private
#include <termios.h>    // turning off echo so the password is not shown on screen
#include <unistd.h>     // isatty

#include "AuditLog.h"
#include "Config.h"
#include "InputValidator.h"
#include "Sha256.h"

class AuthService
{
public:
    AuthService(const std::string& credentialsPath, const AuditLog& log)
        : path_(credentialsPath), log_(log)
    {
    }

    // True if a readable, correctly formatted credentials file exists
    bool hasAccount() const
    {
        std::string user, salt, hash;
        return loadCredential(user, salt, hash);
    }

    // One-time setup for the administrator account. Refuses to overwrite an
    // existing account, so nobody can reset the password just by running setup
    // again. To replace the account, the file has to be deleted on purpose.
    bool createAccount(std::istream& in, std::ostream& out)
    {
        if (hasAccount())
        {
            out << "An administrator account already exists. Delete "
                << path_ << " first if you need to replace it.\n";
            return false;
        }

        out << "Create the administrator account.\n";

        std::string username;
        bool valid = false;
        if (!InputValidator::readBoundedString(in, out, "New username (letters and numbers, up to "
                                               + std::to_string(Config::MAX_USERNAME_LENGTH) + "): ",
                                               1, Config::MAX_USERNAME_LENGTH, username, valid))
        {
            return false;
        }
        if (!valid || !isValidUsername(username))
        {
            out << "Usernames must be 1 to " << Config::MAX_USERNAME_LENGTH
                << " letters or numbers.\n";
            return false;
        }

        std::string password, confirm;
        if (!readPassword(in, out, "New password (at least "
                          + std::to_string(Config::MIN_PASSWORD_LENGTH) + " characters): ", password))
        {
            return false;
        }
        if (password.size() < Config::MIN_PASSWORD_LENGTH ||
            password.size() > Config::MAX_PASSWORD_LENGTH)
        {
            out << "Passwords must be " << Config::MIN_PASSWORD_LENGTH << " to "
                << Config::MAX_PASSWORD_LENGTH << " characters.\n";
            return false;
        }
        if (!readPassword(in, out, "Confirm password: ", confirm))
        {
            return false;
        }
        if (password != confirm)
        {
            out << "Passwords did not match. No account was created.\n";
            return false;
        }

        std::string salt = generateSalt();
        std::string hash = hashPassword(password, salt);

        std::ofstream file(path_, std::ios::trunc);
        if (!file.is_open())
        {
            out << "Could not write " << path_ << ".\n";
            return false;
        }
        file << username << " " << salt << " " << hash << "\n";
        file.close();

        // Owner can read and write, nobody else can see the file at all
        chmod(path_.c_str(), S_IRUSR | S_IWUSR);

        log_.record(username, "ACCOUNT_CREATED", "administrator account set up");
        out << "Account created for " << username << ".\n";
        return true;
    }

    // Runs the login process. Returns true only for a matching username and
    // password within the attempt limit. Everything else is a denial.
    bool login(std::istream& in, std::ostream& out)
    {
        std::string storedUser, storedSalt, storedHash;
        if (!loadCredential(storedUser, storedSalt, storedHash))
        {
            // Default deny: with no valid account on file, nobody gets in
            out << "No administrator account is set up. Run ./SNHUInvestments --setup first.\n";
            log_.record("-", "LOGIN_BLOCKED", "missing or invalid credentials file");
            return false;
        }

        for (int attempt = 1; attempt <= Config::MAX_LOGIN_ATTEMPTS; ++attempt)
        {
            std::string username;
            bool usernameValid = false;
            if (!InputValidator::readBoundedString(in, out, "Enter your username: ", 1,
                                                   Config::MAX_USERNAME_LENGTH,
                                                   username, usernameValid))
            {
                return false;
            }

            std::string password;
            if (!readPassword(in, out, "Enter your password: ", password))
            {
                return false;
            }

            // The password is hashed even when the username is wrong, so a wrong
            // username and a wrong password take the same amount of time. That
            // way timing does not reveal which part was wrong.
            std::string attemptHash = hashPassword(password, storedSalt);
            bool userMatches = usernameValid && isValidUsername(username) &&
                               constantTimeEquals(username, storedUser);
            bool passMatches = password.size() <= Config::MAX_PASSWORD_LENGTH &&
                               constantTimeEquals(attemptHash, storedHash);

            if (userMatches && passMatches)
            {
                currentUser_ = storedUser;
                log_.record(currentUser_, "LOGIN_SUCCESS", "attempt " + std::to_string(attempt));
                out << "Login successful. Welcome, " << currentUser_ << ".\n";
                return true;
            }

            // Log the name that was typed (cleaned up), not the password
            log_.record(usernameValid && isValidUsername(username) ? username : "(invalid)",
                        "LOGIN_FAILED", "attempt " + std::to_string(attempt));

            int remaining = Config::MAX_LOGIN_ATTEMPTS - attempt;
            if (remaining > 0)
            {
                // Same message either way, so an attacker cannot tell whether the
                // username exists
                out << "Invalid username or password. " << remaining
                    << (remaining == 1 ? " attempt" : " attempts") << " remaining.\n";
            }
        }

        out << "Too many failed attempts. Access denied.\n";
        log_.record("-", "LOCKOUT", std::to_string(Config::MAX_LOGIN_ATTEMPTS) + " failed attempts");
        return false;
    }

    const std::string& currentUser() const
    {
        return currentUser_;
    }

    // Salted, stretched hash. The salt means two users with the same password get
    // different hashes, and running SHA-256 thousands of times makes each guess
    // slower for an attacker. A production system would use a dedicated password
    // hashing algorithm like bcrypt or Argon2, which work on the same idea.
    static std::string hashPassword(const std::string& password, const std::string& salt)
    {
        std::string hash = Sha256::hashHex(salt + password);
        for (int i = 1; i < Config::HASH_ITERATIONS; ++i)
        {
            hash = Sha256::hashHex(hash + salt);
        }
        return hash;
    }

    // Random salt from the operating system's random number source, as hex
    static std::string generateSalt()
    {
        std::random_device device;
        std::ostringstream hex;
        for (std::size_t i = 0; i < Config::SALT_BYTES; ++i)
        {
            hex << std::hex << std::setw(2) << std::setfill('0') << (device() & 0xff);
        }
        return hex.str();
    }

    // Letters and numbers only, within the length limit
    static bool isValidUsername(const std::string& username)
    {
        if (username.empty() || username.size() > Config::MAX_USERNAME_LENGTH)
        {
            return false;
        }
        for (char c : username)
        {
            if (!std::isalnum(static_cast<unsigned char>(c)))
            {
                return false;
            }
        }
        return true;
    }

    // Compares every character even after finding a difference, so the time it
    // takes does not leak how many leading characters were right
    static bool constantTimeEquals(const std::string& a, const std::string& b)
    {
        if (a.size() != b.size())
        {
            return false;
        }
        unsigned char difference = 0;
        for (std::size_t i = 0; i < a.size(); ++i)
        {
            difference |= static_cast<unsigned char>(a[i] ^ b[i]);
        }
        return difference == 0;
    }

private:
    // Reads "username salt hash" from the credentials file and checks the format.
    // Anything unexpected counts as no account, which keeps the default at deny.
    bool loadCredential(std::string& user, std::string& salt, std::string& hash) const
    {
        std::ifstream file(path_);
        if (!file.is_open())
        {
            return false;
        }
        if (!(file >> user >> salt >> hash))
        {
            return false;
        }
        return isValidUsername(user) &&
               salt.size() == Config::SALT_BYTES * 2 &&
               hash.size() == 64 &&
               isHex(salt) && isHex(hash);
    }

    static bool isHex(const std::string& text)
    {
        for (char c : text)
        {
            if (!std::isxdigit(static_cast<unsigned char>(c)))
            {
                return false;
            }
        }
        return true;
    }

    // Reads a password. When a real person is typing in the terminal, echo is
    // turned off so the password does not appear on screen. When input comes from
    // a test or a pipe, it just reads the line.
    bool readPassword(std::istream& in, std::ostream& out, const std::string& prompt,
                      std::string& result)
    {
        out << prompt << std::flush;

        bool hideTyping = (&in == &std::cin) && isatty(STDIN_FILENO);
        termios original{};
        if (hideTyping)
        {
            tcgetattr(STDIN_FILENO, &original);
            termios silent = original;
            silent.c_lflag &= ~static_cast<tcflag_t>(ECHO);
            tcsetattr(STDIN_FILENO, TCSANOW, &silent);
        }

        bool gotLine = static_cast<bool>(std::getline(in, result));

        if (hideTyping)
        {
            tcsetattr(STDIN_FILENO, TCSANOW, &original);   // always turn echo back on
            out << "\n";
        }

        // An overly long password is rejected later by the length check, but I
        // cap what gets kept in memory here too
        if (result.size() > Config::MAX_INPUT_LENGTH)
        {
            result = result.substr(0, Config::MAX_INPUT_LENGTH);
        }
        return gotLine;
    }

    std::string path_;
    const AuditLog& log_;
    std::string currentUser_;
};

#endif
