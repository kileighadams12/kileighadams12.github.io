// InputValidator.h
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// All user input in the program goes through these two functions. The original
// code read straight into variables with cin >>, which either overflowed the
// username buffer (VULNERABILITY 2), jammed on a letter (VULNERABILITY 4), or
// accepted out of range numbers (VULNERABILITIES 5 and 6). Here every value is
// read as a whole line with getline into a std::string, which grows as needed and
// cannot overflow, and then checked for length, format, and range before the
// program uses it. This covers Green Pace STD-003 (buffer overflow) and
// Principle 1 (validate input).
//
// Both functions take the input and output streams as parameters instead of
// using cin and cout directly. That lets the unit tests feed in fake input from a
// string and check the results without anyone typing.

#ifndef INPUT_VALIDATOR_H
#define INPUT_VALIDATOR_H

#include <cctype>
#include <cstddef>
#include <istream>
#include <ostream>
#include <string>

#include "Config.h"

namespace InputValidator
{
    // Removes spaces and tabs from both ends so " 2 " still counts as 2
    inline std::string trim(const std::string& text)
    {
        const std::string whitespace = " \t\r\n";
        std::size_t start = text.find_first_not_of(whitespace);
        if (start == std::string::npos)
        {
            return "";
        }
        std::size_t end = text.find_last_not_of(whitespace);
        return text.substr(start, end - start + 1);
    }

    // Keeps asking until the user types a whole number between min and max.
    // Returns false only if the input stream ends (for example, Ctrl+D), so the
    // caller can shut down cleanly instead of looping forever.
    inline bool readValidatedInt(std::istream& in, std::ostream& out,
                                 const std::string& prompt, int min, int max,
                                 int& result)
    {
        while (true)
        {
            out << prompt;
            std::string line;
            if (!std::getline(in, line))
            {
                return false;
            }

            if (line.size() > Config::MAX_INPUT_LENGTH)
            {
                out << "Input is too long. Please enter a number from "
                    << min << " to " << max << ".\n";
                continue;
            }

            line = trim(line);

            // Only digits are allowed, and no more than nine of them, so the
            // conversion below can never overflow an int.
            bool allDigits = !line.empty() && line.size() <= Config::MAX_NUMBER_DIGITS;
            for (char c : line)
            {
                if (!std::isdigit(static_cast<unsigned char>(c)))
                {
                    allDigits = false;
                    break;
                }
            }
            if (!allDigits)
            {
                out << "Invalid entry. Please enter a number from "
                    << min << " to " << max << ".\n";
                continue;
            }

            int value = std::stoi(line);
            if (value < min || value > max)
            {
                out << value << " is out of range. Please enter a number from "
                    << min << " to " << max << ".\n";
                continue;
            }

            result = value;
            return true;
        }
    }

    // Reads one line of text and checks its length. Unlike readValidatedInt this
    // does not loop, because the login code counts each bad entry as a failed
    // attempt. Returns false if the stream ends. Sets valid to false if the text
    // is shorter than minLength or longer than maxLength.
    inline bool readBoundedString(std::istream& in, std::ostream& out,
                                  const std::string& prompt,
                                  std::size_t minLength, std::size_t maxLength,
                                  std::string& result, bool& valid)
    {
        out << prompt;
        std::string line;
        if (!std::getline(in, line))
        {
            return false;
        }
        line = trim(line);
        valid = line.size() >= minLength && line.size() <= maxLength;
        result = valid ? line : "";
        return true;
    }
}

#endif
