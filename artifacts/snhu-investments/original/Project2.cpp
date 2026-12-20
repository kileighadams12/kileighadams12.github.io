#include <iostream>
#include <string>
#include <limits>   // for numeric_limits, used in the menu input fix down in main
using namespace std;

// Global variables recovered from the .data and .bss sections of the binary
// VULNERABILITY 7: pretty much everything here is a global, so any function can read
// or change it. That includes answer, which is the value that decides if login
// passed, so other code could just set it to 1 and skip the password check entirely.
char username[20];          // .bss, filled by user input
char password[20] = "123";  // VULNERABILITY 1: password is hard coded as "123" in
                            // plain text. Anyone who opens the file or runs strings
                            // on the binary can read it right away.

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
    string password = "";   // VULNERABILITY 8: this local password hides the global
                            // one above, so the stored password never even gets used.
                            // The check below just compares against "123" directly,
                            // which is a second copy of the same hard coded password.
    int passwordCheck = 0;

    cout << "Enter your username: \n";
    cin >> username;        // VULNERABILITY 2: username is only 20 bytes and cin >>
                            // does not cap the length, so anything longer than 19
                            // characters runs past the buffer and into the memory
                            // next to it. Classic buffer overflow.
    cout << "Enter your password: \n";
    cin >> password;

    passwordCheck = password.compare("123");  // VULNERABILITY 1 (again): "123" here is
                                              // the same hard coded password, written
                                              // straight into the comparison.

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
    cin >> changechoice;    // VULNERABILITY 6: no check on the client number. A letter
                            // jams cin, and anything outside 1 to 5 matches none of the
                            // branches below, so it quietly does nothing and never
                            // tells the user.
    cout << "Please enter the client's new service choice (1 = Brokerage, 2 = Retirement)\n";
    cin >> newservice;      // VULNERABILITY 5: newservice should only be 1 or 2, but it
                            // takes any number. You could set a client to 99 or -4 and
                            // it would still save it, which messes up the data.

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
    // VULNERABILITY 3: the original loop let you keep guessing the password forever,
    // which is basically how a brute force attack works.
    // FIX: I added an attempts counter and stop after 3 wrong tries so it can't just
    // be guessed over and over.
    int attempts = 0;
    do {
        answer = CheckUserPermissionAccess();
        attempts++;
        if (answer != 1)
        {
            if (attempts >= 3)
            {
                cout << "Too many failed attempts. Access denied.\n";
                return 1;   // stop here so it can't keep guessing
            }
            cout << "Invalid Password. Please try again\n";
        }
    } while (answer != 1);

    // Main menu loop
    do {
        cout << "What would you like to do?\n";
        cout << "DISPLAY the client list (enter 1)\n";
        cout << "CHANGE a client's choice (enter 2)\n";
        cout << "Exit the program.. (enter 3)\n";
        cin >> choice;

        // VULNERABILITY 4: the original code read choice with cin >> and just trusted
        // it. If you type a letter, cin fails, choice keeps whatever it had, and since
        // the bad input never gets cleared the menu loops forever.
        // FIX: I check cin.fail() here. If it failed I clear the flag, dump the bad
        // input with ignore, tell the user, and restart the loop so nothing runs on
        // junk input.
        if (cin.fail())
        {
            cin.clear();
            cin.ignore(numeric_limits<streamsize>::max(), '\n');
            cout << "Invalid entry. Please enter 1, 2, or 3.\n";
            choice = 0;     // reset it so the loop just asks again
            continue;
        }

        cout << "You chose " << choice << endl;

        if (choice == 1)
            DisplayInfo();
        else if (choice == 2)
            ChangeCustomerChoice();
        else if (choice != 3)   // FIX: also catch numbers that aren't 1, 2, or 3 and
                                // tell the user instead of just looping again
            cout << "That is not a valid menu option. Please choose 1, 2, or 3.\n";
    } while (choice != 3);

    return 0;
}