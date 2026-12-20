// Config.h
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// Every "magic number" from the original program lives here now as a named
// constant. In Project1.cpp the values 3, 20, 1, and 2 were scattered through the
// code with no explanation, so changing one meant hunting down every copy of it.
// Keeping them in one place is Green Pace Principle 4 (keep it simple).

#ifndef CONFIG_H
#define CONFIG_H

#include <cstddef>

namespace Config
{
    // Login rules
    const int MAX_LOGIN_ATTEMPTS = 3;            // lockout after three failures (Principle 5, default deny)
    const std::size_t MAX_USERNAME_LENGTH = 19;  // same limit the old char[20] buffer had, now enforced
    const std::size_t MIN_PASSWORD_LENGTH = 8;   // the old password "123" would fail this
    const std::size_t MAX_PASSWORD_LENGTH = 64;

    // Password hashing. The salt is random per account, and the hash runs many
    // rounds so a stolen credentials file is slow to brute force.
    const std::size_t SALT_BYTES = 16;
    const int HASH_ITERATIONS = 10000;

    // General input limits. Any line longer than this gets rejected before it is
    // parsed, so a user cannot feed the program a giant block of text.
    const std::size_t MAX_INPUT_LENGTH = 100;
    const std::size_t MAX_NUMBER_DIGITS = 9;     // keeps every number safely inside an int

    // Files the program reads and writes. Both are listed in .gitignore so they
    // never end up in a public repository.
    const char* const CREDENTIALS_FILE = "credentials.dat";
    const char* const AUDIT_LOG_FILE = "audit.log";
}

// The three menu choices, named so the switch in main reads like the menu itself
// instead of comparing against bare numbers.
enum class MenuOption
{
    Display = 1,
    Change = 2,
    Exit = 3
};

#endif
