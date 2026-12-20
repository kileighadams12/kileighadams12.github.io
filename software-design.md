---
title: Software Design and Engineering
---

[Self-Assessment](./) · [Code Review](code-review.html) · [Software Design](software-design.html) · [Algorithms and Data Structures](algorithms.html) · [Databases](databases.html)

---

## Enhancement One: Software Design and Engineering

**Artifact:** SNHU Investments, C++, CS-410 Software Reverse Engineering

### Code

- [Original code]({{ site.github.repository_url }}/tree/main/artifacts/snhu-investments/original)
- [Enhanced code]({{ site.github.repository_url }}/tree/main/artifacts/snhu-investments/enhanced)


### Narrative

The artifact I selected for the software design and engineering category is SNHU Investments, a command-line client management application written in C++. I created it in CS-410 Software Reverse Engineering in the Spring of 2026, where I was given only a compiled binary and had to disassemble it, read the assembly, and rebuild the C++ source by hand. The program lets an employee at an investment firm log in, view a list of five clients, and switch each client between a brokerage service and a retirement service. Later in that course, for Project Two, I reviewed my rebuilt code for security problems and documented eight vulnerabilities, ranging from a password hard coded in plain text to a username buffer that could overflow, although I only patched two of them at the time.

I chose this artifact because I already knew exactly what was wrong with it, which turned the enhancement into a chance to finish work I had started and to hold my fixes to a standard I wrote myself, the Green Pace secure coding policy from CS-405. The original program stored its five clients as ten loose global variables, repeated the same logic once for every client, and trusted every value a user typed. I redesigned it as an object-oriented application in which each class has one job: a Client class keeps each client’s data private and refuses invalid services, a ClientRepository stores the clients in a vector so a single loop or lookup handles all of them, an InputValidator checks every input for length, format, and range before the program uses it, an AuthService handles login, and an AuditLog records every action. The components that best showcase my skills are the authentication and testing work. The hard coded password is gone entirely, replaced by a salted, repeatedly hashed password stored in a separate file, a login that checks both the username and the password, a lockout after three failures, and a default deny rule that blocks everyone if the credentials file is missing or altered. I also added a suite of forty unit tests, each tied to one of the original vulnerabilities, and confirmed with AddressSanitizer and Valgrind that the program has no memory errors.

In Module One I planned for this enhancement to address course outcomes three, four, and five, and I believe it meets all three. For outcome three, the design required real trade-offs, the clearest being password hashing. Standard C++ has no built-in cryptographic hash, and I could not count on Codio having the OpenSSL library installed, so the program uses its own implementation of SHA-256 built from the published standard and verified against NIST’s official test values, with a note in the code that a production system should rely on a vetted library instead. For outcome four, I applied object-oriented design, automated unit testing, and the analysis tools named in my own security policy. For outcome five, I fixed all eight vulnerabilities from Project Two and added protections the original never had, including an audit trail that rolls back any change it cannot record and filtering that prevents log injection. My outcome-coverage plan has not changed, although I expect outcome three to be demonstrated more fully by my algorithms and data structures enhancement on the Grazioso Salvare dashboard.

The most important lesson from this enhancement was that fixing a flaw properly usually means changing the design underneath it. In Project Two I patched symptoms, adding a counter to the login loop and a check for letters at the menu, while the root causes of global variables, copied code, and unchecked input stayed in place, and restructuring the program around classes resolved several vulnerabilities at once. I also learned how closely testability depends on design. Reading input directly with cin, the way the original did, would have meant every test needed someone at the keyboard, so the input and login functions accept the input and output streams as parameters, which lets each test feed in text from a string and check the result automatically.

The challenges I faced were as much about environment as about code. The hashing decision forced me to balance security against the limits of the system my program runs on and to state that trade-off openly in the code and in this narrative. Getting the program into Codio was its own obstacle, since the workspace rejected my file uploads until I uploaded a single zip file and extracted it from the terminal with Python because the unzip command was not installed. Once the program was running, I tested it the way an attacker might, entering letters at the menu, client numbers and services that do not exist, a password that was too short, and three wrong passwords in a row, and watching each attempt get refused and recorded in the audit log. Seeing every one of those attacks fail against code that once accepted all of them was the clearest evidence of how far this artifact has come.

**Download:** [Narrative (Word)](documents/CS499_Milestone2_Narrative.docx)
