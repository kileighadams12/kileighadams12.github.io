#include <iostream>
#include <string>
using namespace std;

// Global variables recovered from the .data and .bss sections of the binary
char username[20];          // .bss, filled by user input
char password[20] = "123";  // .data, the stored password value

string name1 = "Bob Jones";
string name2 = "Sarah Davis";
string name3 = "Amy Friendly";
string name4 = "Johnny Smith";
string name5 = "Carol Spears";

int num1 = 1;
int num2 = 2;
int num3 = 1;
int num4 = 1;
int num5 = 2;

int choice;        // .bss, menu selection
int answer;        // .bss, holds result of the password check
int changechoice;  // .bss, which client to change
int newservice;    // .bss, the new service value

// Verifies the user's password and returns 1 for a match, 2 otherwise
int CheckUserPermissionAccess()
{
    string password = "";
    int passwordCheck = 0;

    cout << "Enter your username: \n";
    cin >> username;
    cout << "Enter your password: \n";
    cin >> password;

    passwordCheck = password.compare("123");

    if (passwordCheck == 0)
        return 1;
    else
        return 2;
}

// Prints the full client list with each client's selected service
void DisplayInfo()
{
    cout << "  Client's Name    Service Selected (1 = Brokerage, 2 = Retirement)" << endl;
    cout << "1. " << name1 << " selected option " << num1 << endl;
    cout << "2. " << name2 << " selected option " << num2 << endl;
    cout << "3. " << name3 << " selected option " << num3 << endl;
    cout << "4. " << name4 << " selected option " << num4 << endl;
    cout << "5. " << name5 << " selected option " << num5 << endl;
}

// Lets the user change a single client's service selection
void ChangeCustomerChoice()
{
    cout << "Enter the number of the client that you wish to change\n";
    cin >> changechoice;
    cout << "Please enter the client's new service choice (1 = Brokerage, 2 = Retirement)\n";
    cin >> newservice;

    if (changechoice == 1)
        num1 = newservice;
    else if (changechoice == 2)
        num2 = newservice;
    else if (changechoice == 3)
        num3 = newservice;
    else if (changechoice == 4)
        num4 = newservice;
    else if (changechoice == 5)
        num5 = newservice;
}

int main()
{
    cout << "Created by Kileigh" << endl;

    cout << "Hello! Welcome to our Investment Company\n";

    // Loop the login until the correct password is entered
    do {
        answer = CheckUserPermissionAccess();
        if (answer != 1)
            cout << "Invalid Password. Please try again\n";
    } while (answer != 1);

    // Main menu loop
    do {
        cout << "What would you like to do?\n";
        cout << "DISPLAY the client list (enter 1)\n";
        cout << "CHANGE a client's choice (enter 2)\n";
        cout << "Exit the program.. (enter 3)\n";
        cin >> choice;
        cout << "You chose " << choice << endl;

        if (choice == 1)
            DisplayInfo();
        else if (choice == 2)
            ChangeCustomerChoice();
    } while (choice != 3);

    return 0;
}