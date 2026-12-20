// main.cpp
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// SNHU Investments client management application, enhanced version.
// Original: CS-410 Project One (reverse engineered from a binary), with partial
// security fixes in CS-410 Project Two. See original/Project1.cpp and
// original/Project2.cpp.
//
// What changed in this enhancement:
//   - The ten client globals became a Client class stored in a vector inside a
//     ClientRepository (object-oriented design, Green Pace Principles 4 and 6)
//   - No global variables remain. Everything main needs is a local object, so no
//     function can flip the login result the way VULNERABILITY 7 allowed.
//   - Magic numbers became named constants and a MenuOption enum (Config.h)
//   - Every input goes through InputValidator with getline, length limits, and
//     range checks (STD-003, Principle 1)
//   - The hard coded "123" password is gone. Login uses a salted SHA-256 hash
//     from credentials.dat, checks the username too, and locks out after three
//     failures (Principles 5 and 7)
//   - An audit log records logins, lockouts, and every service change with the
//     old and new values (Triple-A accounting)
//
// Build in Codio:
//   g++ -std=c++17 -Wall -Wextra -pedantic -o SNHUInvestments main.cpp
// First run (creates the administrator account):
//   ./SNHUInvestments --setup
// Normal run:
//   ./SNHUInvestments

#include <iostream>
#include <string>

#include "AuditLog.h"
#include "AuthService.h"
#include "ClientRepository.h"
#include "Config.h"
#include "InputValidator.h"

// Shows the main menu. The numbers come from the MenuOption enum so the text and
// the switch in main can never drift apart.
void printMenu(std::ostream& out)
{
    out << "\nWhat would you like to do?\n"
        << "  " << static_cast<int>(MenuOption::Display) << ". DISPLAY the client list\n"
        << "  " << static_cast<int>(MenuOption::Change) << ". CHANGE a client's service\n"
        << "  " << static_cast<int>(MenuOption::Exit) << ". EXIT the program\n";
}

// Replaces the original ChangeCustomerChoice. Both numbers are validated before
// anything changes, and the change is only kept if the audit log entry is
// written. An unrecorded change is worse than no change for a financial company.
// Returns false only if input ended.
bool handleChangeService(ClientRepository& repo, const std::string& user,
                         const AuditLog& log, std::istream& in, std::ostream& out)
{
    repo.displayAll(out);

    int clientId = 0;
    if (!InputValidator::readValidatedInt(in, out,
            "Enter the number of the client you wish to change (1-"
            + std::to_string(repo.size()) + "): ",
            1, static_cast<int>(repo.size()), clientId))
    {
        return false;
    }

    int newService = 0;
    if (!InputValidator::readValidatedInt(in, out,
            "Enter the new service (1 = Brokerage, 2 = Retirement): ",
            static_cast<int>(ServiceType::Brokerage),
            static_cast<int>(ServiceType::Retirement), newService))
    {
        return false;
    }

    int oldService = 0;
    if (!repo.updateService(clientId, newService, oldService))
    {
        // Should not happen after the checks above, but I handle it anyway
        out << "That change could not be made.\n";
        return true;
    }

    std::string details = "client=" + std::to_string(clientId) +
                          " old=" + std::to_string(oldService) +
                          " new=" + std::to_string(newService);
    if (!log.record(user, "CHANGE_SERVICE", details))
    {
        // Roll the change back so the data never gets ahead of the log
        int ignored = 0;
        repo.updateService(clientId, oldService, ignored);
        out << "The audit log could not be written, so the change was cancelled.\n";
        return true;
    }

    const Client* client = repo.findById(clientId);
    out << client->getName() << " is now set to "
        << Client::serviceName(client->getServiceType()) << ".\n";
    return true;
}

int main(int argc, char* argv[])
{
    AuditLog log(Config::AUDIT_LOG_FILE);
    AuthService auth(Config::CREDENTIALS_FILE, log);

    // Setup mode creates the administrator account and exits
    if (argc == 2 && std::string(argv[1]) == "--setup")
    {
        return auth.createAccount(std::cin, std::cout) ? 0 : 1;
    }
    if (argc > 1)
    {
        std::cout << "Usage: ./SNHUInvestments [--setup]\n";
        return 1;
    }

    std::cout << "Created by Kileigh\n";
    std::cout << "Hello! Welcome to our Investment Company\n";

    if (!auth.login(std::cin, std::cout))
    {
        return 1;
    }

    ClientRepository repo = ClientRepository::withDefaultClients();
    const std::string& user = auth.currentUser();

    bool running = true;
    while (running)
    {
        printMenu(std::cout);

        int choice = 0;
        if (!InputValidator::readValidatedInt(std::cin, std::cout, "Enter your choice: ",
                                              static_cast<int>(MenuOption::Display),
                                              static_cast<int>(MenuOption::Exit), choice))
        {
            break;   // input ended, so shut down cleanly
        }

        switch (static_cast<MenuOption>(choice))
        {
        case MenuOption::Display:
            repo.displayAll(std::cout);
            break;
        case MenuOption::Change:
            if (!handleChangeService(repo, user, log, std::cin, std::cout))
            {
                running = false;
            }
            break;
        case MenuOption::Exit:
            running = false;
            break;
        default:
            // readValidatedInt already blocks this, but every switch gets a
            // default so nothing unexpected slips through silently
            std::cout << "That is not a valid menu option.\n";
            break;
        }
    }

    log.record(user, "LOGOUT", "session ended");
    std::cout << "Goodbye.\n";
    return 0;
}
