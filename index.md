---
title: Professional Self-Assessment
---

[Self-Assessment](./) · [Code Review](code-review.html) · [Software Design](software-design.html) · [Algorithms and Data Structures](algorithms.html) · [Databases](databases.html)

---

## Professional Self-Assessment

### Introduction

I came to computer science from an unusual direction, with a degree in Theatre and Communication Studies from the University of Georgia and more than thirteen years in hospitality, where my job every night was to understand what a guest wanted, translate it into something a kitchen and bar could act on, and deliver it under pressure. When I started the Computer Science program at Southern New Hampshire University in 2024, I expected to become a developer, and the program gave me the technical foundation to do that work in Python, C++, and JavaScript across databases, security, full stack development, and reverse engineering.

Completing the program and building this ePortfolio also changed what I want to do with that foundation. As AI tools take on more of the routine work of writing code, I believe the most valuable people on a software team will be the ones who understand both the technology and the people it serves, and that is where my background sets me apart. My goal is a client-facing role in UI/UX design or in translating client needs into requirements engineers can build from, and this portfolio is my evidence that I can stand on both sides of that conversation: I can read the code, measure what it does, and explain it in plain terms to someone who never will.

### Collaboration and Communication

Most of what I know about working on a team I learned before I wrote my first line of code. I trained new hires at every restaurant I worked in, and I worked full venue buyouts of more than 250 guests for closing Broadway productions and corporate events, where the bar, kitchen, and management all had to move on the same plan with a curtain time that would not wait. Theatre taught me the same lesson from the other side of the stage, since an ensemble only works when every person understands their part and trusts everyone else to handle theirs. I brought those habits into the program by treating my code as something a teammate would inherit. I wrote my code review for an audience of peers and a manager, kept my CS-465 Full Stack Development work on a separate Git branch for each module so every change could be reviewed on its own, and wrote comments that explain why a choice was made, so the next person can follow my reasoning without having to ask me.

Communicating with stakeholders is the skill I most want to build a career on. In CS-405 Secure Coding, I presented a security policy for a fictional company, Green Pace, as a 19-slide narrated presentation that explained SEI CERT coding standards, a threat matrix, and a DevSecOps pipeline to an audience of decision makers who did not write code. In CS-465, I opened my software design document with an executive summary written for the client before moving into component, sequence, and class diagrams for the engineers, and in CS-340 Client/Server Development I built a dashboard around the specific rescue requirements of a client, Grazioso Salvare. Each of these asked me to take the same technical work and present it differently depending on who needed to make a decision with it, which is the same thing I did every night when I described a seasonal dish to a guest and then carried their request back to the kitchen in the kitchen’s own terms.

### Algorithms, Software Engineering, and Databases

The program taught me to ask how a solution works and what each design choice costs. In CS-410 Software Reverse Engineering, I disassembled compiled binaries with objdump, read the assembly instruction by instruction, and rebuilt the original logic in C++, which forced me to understand loops, branches, and data layout at the level the processor sees them. In CS-370 Current and Emerging Trends in Computer Science, I worked through a deep Q-learning agent and learned how epsilon decay, a target network, and the balance between exploration and exploitation shape how an algorithm learns, and that project taught me as much about the trade-offs in an algorithm’s design as any project that ran cleanly on the first try.

My strongest software engineering experience outside this portfolio is Travlr Getaways, the full stack application I built in CS-465 using the MEAN stack. I set up an Express server, refactored it into a model-view-controller structure, modeled trip data with Mongoose and seeded it into a local MongoDB database, built an Angular single-page application for administrators, and secured the admin API with JSON Web Token authentication. That project showed me how the database, server, and interface depend on each other, and it gave me practice with the planning side of the software development life cycle through design documents and milestone deadlines that built on each other module by module.

### Security

Security became the thread that runs through everything I build. In CS-405, I wrote a security policy for Green Pace that defined ten coding standards, each with its own threat table and the automated tools that would enforce it, including Cppcheck, Clang Static Analyzer, SonarQube, and AddressSanitizer, and I explained how those checks fit into a DevSecOps pipeline so security is tested on every build instead of audited at the end. In CS-410, I went looking for weaknesses in a client management application and documented eight vulnerabilities in its code, then fixed several of them, adding a login lockout after three failed attempts and validation on every menu input. Those two courses taught me to read software the way an attacker would, asking what happens when the input is empty, malformed, or deliberately hostile, and to treat validation, least privilege, and secrets kept out of source code as part of the design from the first draft.

### The Artifacts in This Portfolio

The pages that follow begin with my code review, where I walked through the original artifacts, identified their weaknesses, and laid out my plan for each enhancement before I changed a line of code. My software design and engineering enhancement takes the SNHU Investments client management application from CS-410 and redesigns it around the coding standards I wrote for Green Pace in CS-405, so the policy I wrote in one course becomes the blueprint for the code in another. In CS-410 I had documented eight vulnerabilities in this program but patched only two, and in the enhancement I fixed all eight by rebuilding ten loose global variables and copied logic into an object-oriented design with separate classes for clients, storage, input validation, authentication, and audit logging. The hard coded password became a salted, hashed credential with a three-attempt lockout and a default deny rule, and 40 unit tests, each tied to one of the original vulnerabilities, along with AddressSanitizer and Valgrind, confirm the fixes hold and the program has no memory errors.

My algorithms and data structures and databases enhancements both build on the Grazioso Salvare dashboard from CS-340. For the algorithms enhancement, I replaced a repeated chain of nearly identical queries with a lookup table of rescue profiles that defines each rescue type once, and I backed that design with 21 unit tests. For the databases enhancement, I hardened the layer underneath it by enabling access control, separating an admin account from the dashboard account, blocking NoSQL injection, adding a server-side schema validator, and backing the CRUD module with 28 more unit tests. I designed a compound index around the dashboard’s rescue queries, and MongoDB’s own explain output showed each query going from reading all 10,000 documents in the collection to reading only the 17, 5, and 4 documents it actually returned.

Across all three enhancements I wrote 89 unit tests. Taken together, the artifacts show one application taken from working code to code that is measured, tested, and protected, and another rebuilt to meet a security standard I wrote myself. Each artifact page includes the original code, the enhanced code, and a narrative explaining what I changed, what I learned, and which course outcomes the work meets.

---

**Downloads:** [Professional Self-Assessment (Word)](documents/CS499_Professional_Self_Assessment.docx)
