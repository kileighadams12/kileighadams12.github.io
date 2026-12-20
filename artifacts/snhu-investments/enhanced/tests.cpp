// tests.cpp
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// Unit tests for the enhanced SNHU Investments classes. Each test feeds in input
// from a string instead of the keyboard, so the whole suite runs on its own and
// proves every fix from CS-410 Project Two actually holds. My CS-405 Green Pace
// policy called for automated tests on input validation, and this is that.
//
// Build and run in Codio:
//   g++ -std=c++17 -Wall -Wextra -pedantic -o run_tests tests.cpp
//   ./run_tests

#include <cstdio>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#include "AuditLog.h"
#include "AuthService.h"
#include "Client.h"
#include "ClientRepository.h"
#include "InputValidator.h"
#include "Sha256.h"

static int passed = 0;
static int failed = 0;

// Prints PASS or FAIL for one check and keeps a running count
void check(bool condition, const std::string& name)
{
    if (condition)
    {
        ++passed;
        std::cout << "PASS  " << name << "\n";
    }
    else
    {
        ++failed;
        std::cout << "FAIL  " << name << "\n";
    }
}

// Counts how many lines a file has, used to confirm audit entries were written
int countLines(const std::string& path)
{
    std::ifstream file(path);
    int lines = 0;
    std::string line;
    while (std::getline(file, line))
    {
        ++lines;
    }
    return lines;
}

// Writes a credentials file for testing, using the real hashing code
void writeTestCredentials(const std::string& path, const std::string& user,
                          const std::string& password)
{
    std::string salt = AuthService::generateSalt();
    std::ofstream file(path, std::ios::trunc);
    file << user << " " << salt << " " << AuthService::hashPassword(password, salt) << "\n";
}

void testSha256()
{
    std::cout << "\n-- SHA-256 against NIST test values --\n";
    check(Sha256::hashHex("") ==
          "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
          "empty string");
    check(Sha256::hashHex("abc") ==
          "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
          "\"abc\"");
    check(Sha256::hashHex("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq") ==
          "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
          "two-block message");
}

void testPasswordHashing()
{
    std::cout << "\n-- Password hashing (VULNERABILITY 1) --\n";
    std::string saltA = AuthService::generateSalt();
    std::string saltB = AuthService::generateSalt();
    check(saltA.size() == 32, "salt is 16 random bytes in hex");
    check(saltA != saltB, "two salts are different");
    check(AuthService::hashPassword("Password123", saltA) ==
          AuthService::hashPassword("Password123", saltA),
          "same password and salt give the same hash");
    check(AuthService::hashPassword("Password123", saltA) !=
          AuthService::hashPassword("Password123", saltB),
          "same password with a different salt gives a different hash");
    check(AuthService::hashPassword("Password123", saltA).find("Password123") == std::string::npos,
          "hash does not contain the password");
}

void testClient()
{
    std::cout << "\n-- Client service validation (VULNERABILITY 5) --\n";
    Client client(1, "Bob Jones", ServiceType::Brokerage);
    check(client.setServiceType(2) && client.getServiceType() == ServiceType::Retirement,
          "accepts service 2");
    check(!client.setServiceType(99), "rejects service 99");
    check(!client.setServiceType(-4), "rejects service -4");
    check(!client.setServiceType(0), "rejects service 0");
    check(client.getServiceType() == ServiceType::Retirement,
          "rejected values leave the client unchanged");
}

void testRepository()
{
    std::cout << "\n-- Client repository lookup (VULNERABILITY 6) --\n";
    ClientRepository repo = ClientRepository::withDefaultClients();
    check(repo.size() == 5, "loads the five original clients");
    check(repo.findById(3) != nullptr && repo.findById(3)->getName() == "Amy Friendly",
          "finds client 3 by ID");
    check(repo.findById(0) == nullptr, "client 0 does not exist");
    check(repo.findById(6) == nullptr, "client 6 does not exist");

    int oldType = 0;
    check(repo.updateService(1, 2, oldType) && oldType == 1,
          "update reports the old service for the audit log");
    check(!repo.updateService(9, 1, oldType), "update fails for a missing client");
    check(!repo.updateService(2, 7, oldType), "update fails for an invalid service");
}

void testInputValidation()
{
    std::cout << "\n-- Input validation (VULNERABILITIES 2 and 4) --\n";
    std::ostringstream out;
    int value = 0;

    std::istringstream letters("abc\n2\n");
    check(InputValidator::readValidatedInt(letters, out, "", 1, 3, value) && value == 2,
          "letters are rejected and the menu asks again");

    std::istringstream outOfRange("0\n4\n-1\n3\n");
    check(InputValidator::readValidatedInt(outOfRange, out, "", 1, 3, value) && value == 3,
          "0, 4, and -1 are rejected for a 1 to 3 menu");

    std::istringstream huge("99999999999999999999\n1\n");
    check(InputValidator::readValidatedInt(huge, out, "", 1, 3, value) && value == 1,
          "a number too big for an int is rejected without crashing");

    std::istringstream spaces("  2  \n");
    check(InputValidator::readValidatedInt(spaces, out, "", 1, 3, value) && value == 2,
          "spaces around a number are ignored");

    std::istringstream mixed("2abc\n1\n");
    check(InputValidator::readValidatedInt(mixed, out, "", 1, 3, value) && value == 1,
          "\"2abc\" is rejected instead of read as 2");

    std::istringstream ended("");
    check(!InputValidator::readValidatedInt(ended, out, "", 1, 3, value),
          "end of input returns false instead of looping forever");

    std::string text;
    bool valid = true;
    std::istringstream longName(std::string(500, 'A') + "\n");
    InputValidator::readBoundedString(longName, out, "", 1, 19, text, valid);
    check(!valid, "a 500-character username is rejected with no overflow");

    std::istringstream goodName("kileigh\n");
    InputValidator::readBoundedString(goodName, out, "", 1, 19, text, valid);
    check(valid && text == "kileigh", "a normal username is accepted");

    check(!AuthService::isValidUsername("bob; rm -rf"), "usernames with symbols are rejected");
}

void testLogin()
{
    std::cout << "\n-- Login, lockout, and audit log (VULNERABILITIES 1, 3, 8) --\n";
    const std::string credPath = "test_credentials.dat";
    const std::string logPath = "test_audit.log";
    std::remove(credPath.c_str());
    std::remove(logPath.c_str());

    AuditLog log(logPath);
    std::ostringstream out;

    {
        AuthService auth(credPath, log);
        std::istringstream input("admin\nPassword123\n");
        check(!auth.login(input, out), "login is denied when no account exists");
    }

    writeTestCredentials(credPath, "admin", "Password123");

    {
        AuthService auth(credPath, log);
        std::istringstream input("admin\nPassword123\n");
        check(auth.login(input, out) && auth.currentUser() == "admin",
              "correct username and password logs in");
    }
    {
        AuthService auth(credPath, log);
        std::istringstream input("admin\n123\n");
        check(!auth.login(input, out), "the old password \"123\" no longer works");
    }
    {
        AuthService auth(credPath, log);
        std::istringstream input("intruder\nPassword123\n"
                                 "intruder\nPassword123\n"
                                 "intruder\nPassword123\n");
        check(!auth.login(input, out), "the right password with the wrong username fails");
    }
    {
        AuthService auth(credPath, log);
        std::istringstream input("admin\nwrong1\nadmin\nwrong2\nadmin\nwrong3\nadmin\nPassword123\n");
        check(!auth.login(input, out),
              "three wrong passwords lock the user out even if the fourth is right");
    }
    {
        AuthService auth(credPath, log);
        std::istringstream input("admin\nwrong\nadmin\nPassword123\n");
        check(auth.login(input, out), "a correct password on the second try still works");
    }

    check(countLines(logPath) >= 10, "every attempt and lockout was written to the audit log");

    std::ifstream logFile(logPath);
    std::string logText((std::istreambuf_iterator<char>(logFile)), std::istreambuf_iterator<char>());
    check(logText.find("LOCKOUT") != std::string::npos, "the lockout appears in the log");
    check(logText.find("Password123") == std::string::npos, "passwords are never written to the log");

    std::remove(credPath.c_str());
    std::remove(logPath.c_str());
}

void testCorruptCredentials()
{
    std::cout << "\n-- Tampered credentials file (default deny) --\n";
    const std::string credPath = "test_bad_credentials.dat";
    {
        std::ofstream file(credPath);
        file << "admin 123\n";   // someone tried to put a plain password back in
    }
    AuditLog log("test_bad_audit.log");
    AuthService auth(credPath, log);
    std::ostringstream out;
    std::istringstream input("admin\n123\n");
    check(!auth.hasAccount(), "a malformed credentials file is not accepted");
    check(!auth.login(input, out), "login is denied with a malformed credentials file");
    std::remove(credPath.c_str());
    std::remove("test_bad_audit.log");
}

int main()
{
    std::cout << "SNHU Investments enhancement unit tests\n";

    testSha256();
    testPasswordHashing();
    testClient();
    testRepository();
    testInputValidation();
    testLogin();
    testCorruptCredentials();

    std::cout << "\n" << passed << " passed, " << failed << " failed\n";
    return failed == 0 ? 0 : 1;
}
