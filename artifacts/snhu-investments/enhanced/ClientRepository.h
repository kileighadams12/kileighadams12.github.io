// ClientRepository.h
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// The repository owns every client in a vector and is the single place that
// looks them up or changes them. The original ChangeCustomerChoice used a chain
// of five if statements, one per client, and silently did nothing when the
// number was out of range (VULNERABILITY 6). Here the lookup works for any
// number of clients, and a bad ID comes back as a clear failure.

#ifndef CLIENT_REPOSITORY_H
#define CLIENT_REPOSITORY_H

#include <algorithm>
#include <cstddef>
#include <iomanip>
#include <ostream>
#include <vector>

#include "Client.h"

class ClientRepository
{
public:
    void add(const Client& client)
    {
        clients_.push_back(client);
    }

    // Loads the same five clients the original program had hard coded as globals
    static ClientRepository withDefaultClients()
    {
        ClientRepository repo;
        repo.add(Client(1, "Bob Jones", ServiceType::Brokerage));
        repo.add(Client(2, "Sarah Davis", ServiceType::Retirement));
        repo.add(Client(3, "Amy Friendly", ServiceType::Brokerage));
        repo.add(Client(4, "Johnny Smith", ServiceType::Brokerage));
        repo.add(Client(5, "Carol Spears", ServiceType::Retirement));
        return repo;
    }

    std::size_t size() const
    {
        return clients_.size();
    }

    // Prints the list in a table. The loop replaces the five copied cout lines
    // from DisplayInfo, so adding a sixth client takes no new display code.
    void displayAll(std::ostream& out) const
    {
        out << "\n  #  Client Name       Service\n";
        out << "  -  ----------------  ----------\n";
        for (const Client& client : clients_)
        {
            out << "  " << client.getId() << "  "
                << std::left << std::setw(16) << client.getName() << "  "
                << Client::serviceName(client.getServiceType()) << "\n";
        }
        out << std::right << "\n";
    }

    // Returns nullptr when no client has that ID, so the caller has to check
    const Client* findById(int id) const
    {
        auto it = std::find_if(clients_.begin(), clients_.end(),
                               [id](const Client& c) { return c.getId() == id; });
        return it == clients_.end() ? nullptr : &(*it);
    }

    // Changes one client's service. On success, oldType holds the previous value
    // so main can write a before and after entry to the audit log. Fails if the
    // ID does not exist or the service is not 1 or 2.
    bool updateService(int id, int newType, int& oldType)
    {
        Client* client = findMutable(id);
        if (client == nullptr)
        {
            return false;
        }
        int previous = static_cast<int>(client->getServiceType());
        if (!client->setServiceType(newType))
        {
            return false;
        }
        oldType = previous;
        return true;
    }

private:
    // Private so outside code can only change clients through updateService
    Client* findMutable(int id)
    {
        auto it = std::find_if(clients_.begin(), clients_.end(),
                               [id](const Client& c) { return c.getId() == id; });
        return it == clients_.end() ? nullptr : &(*it);
    }

    std::vector<Client> clients_;
};

#endif
