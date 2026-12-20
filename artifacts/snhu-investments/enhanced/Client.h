// Client.h
// Kileigh Adams, CS 499 Enhancement One: Software Design and Engineering
//
// In the original program each client was two loose globals (name1 and num1,
// name2 and num2, and so on), and any function could overwrite them with any
// value. The Client class bundles a client's data together and keeps it private,
// so the only way to change a service is through setServiceType, which refuses
// anything other than 1 or 2. That closes VULNERABILITY 5 from Project Two and
// follows Green Pace Principle 6 (least privilege).

#ifndef CLIENT_H
#define CLIENT_H

#include <string>

// The two services the company offers. Using an enum means a client can never
// hold a service like 99 or -4, which the old int variables allowed.
enum class ServiceType
{
    Brokerage = 1,
    Retirement = 2
};

class Client
{
public:
    Client(int id, const std::string& name, ServiceType service)
        : id_(id), name_(name), service_(service)
    {
    }

    int getId() const { return id_; }
    const std::string& getName() const { return name_; }
    ServiceType getServiceType() const { return service_; }

    // Returns false and leaves the client unchanged if the new value is not a
    // real service. The caller has to deal with the failure instead of the bad
    // value quietly getting saved.
    bool setServiceType(int newType)
    {
        if (!isValidServiceType(newType))
        {
            return false;
        }
        service_ = static_cast<ServiceType>(newType);
        return true;
    }

    static bool isValidServiceType(int value)
    {
        return value == static_cast<int>(ServiceType::Brokerage) ||
               value == static_cast<int>(ServiceType::Retirement);
    }

    // Turns the enum into a readable word for the client list
    static std::string serviceName(ServiceType service)
    {
        switch (service)
        {
        case ServiceType::Brokerage:
            return "Brokerage";
        case ServiceType::Retirement:
            return "Retirement";
        }
        return "Unknown";   // unreachable, but it keeps the compiler happy
    }

private:
    int id_;
    std::string name_;
    ServiceType service_;
};

#endif
