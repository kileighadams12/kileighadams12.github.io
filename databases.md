---
title: Databases
---

[Self-Assessment](./) · [Code Review](code-review.html) · [Software Design](software-design.html) · [Algorithms and Data Structures](algorithms.html) · [Databases](databases.html)

---

## Enhancement Three: Databases

**Artifact:** Grazioso Salvare CRUD Module, Python and MongoDB, CS-340 Client/Server Development

### Code

- [Original code]({{ site.github.repository_url }}/tree/main/artifacts/grazioso-salvare/original)
- [Enhanced code]({{ site.github.repository_url }}/tree/main/artifacts/grazioso-salvare/databases-enhanced)


### Narrative

The artifact for my databases enhancement is the CRUD module and dashboard I built for the Grazioso Salvare project in CS-340 Client/Server Development in January 2026. The CRUD module is a Python class called AnimalShelter that uses PyMongo to create, read, update, and delete records in a MongoDB collection of 10,000 Austin Animal Center outcomes, and the dashboard is a Dash application that uses that class to filter dogs by rescue type. My Milestone Three enhancement already reworked the dashboard's filtering and ranking, so for this milestone I focused on the code that talks to the database.

I selected this artifact because my code review showed that the database layer trusted everything it was given. The original module passed queries straight to MongoDB and ran delete_many even when the query was empty, which would have erased every animal in the collection with a single call. The dashboard notebook contained the database password in plain text, and when I logged into MongoDB during the code review, the server warned me that access control was not enabled at all. Fixing those problems required both database engineering and a security mindset, which made this artifact the strongest evidence of my database skills.

The most measurable improvement is a compound index on animal type, sex, breed, and age. I put the exact-match fields first and the age range last, because a range in the middle of an index stops the fields after it from narrowing the search. I tested the index with MongoDB's explain command: a full collection scan opened all 10,000 documents for every rescue type, while the indexed queries opened only 17, 5, and 4, exactly the number each query returned. I also enabled access control, created a separate admin account that can manage users and indexes but cannot change animal records, and confirmed that the dashboard account only holds readWrite on the aac database. My access control check went from reporting that anyone could read the database without a password to reporting that MongoDB refused an unauthenticated request. In the CRUD module itself, credentials now come from a file excluded from GitHub, every query passes through an operator allowlist that blocks \$where and other NoSQL injection paths, and empty update and delete queries are refused. A server-side schema validator, an aggregation pipeline for the dashboard summary, connection timeouts, logging, and 28 unit tests complete the enhancement.

### Index Results

MongoDB's explain output, comparing a forced full collection scan with the compound index on the same rescue queries:

| Rescue type | Documents read, full scan | Documents read, with index | Documents returned |
| --- | --- | --- | --- |
| Water Rescue | 10,000 | 17 | 17 |
| Mountain or Wilderness Rescue | 10,000 | 5 | 5 |
| Disaster or Individual Tracking | 10,000 | 4 | 4 |


I met the three course outcomes I planned for this enhancement in Module One. The index design meets outcome three, since I weighed single-field indexes against a compound index and measured the result instead of assuming it. The indexes, validator, and aggregation pipeline meet outcome four, and the access control, least-privilege accounts, and injection protection meet outcome five. This enhancement also partially meets outcomes one and two. The comments throughout db_setup.py and the CRUD module explain why each choice was made, such as the order of the index fields and the moderate validation level, so a teammate picking up the code after me could follow my reasoning without asking. The README and my explanation of the explain results translate a technical measurement into terms a stakeholder without a database background can follow. Together with my code review and professional self-assessment, I feel all five outcomes are met across the portfolio, and I do not feel any outcome went unmet.

My instructor's feedback on Milestone Three noted that defining each rescue type once in a lookup table made the system easier to extend and maintain, and I built this enhancement on that design. Instead of rewriting the rescue queries in my database setup script, db_setup.py imports the same rescue profiles and query builder the dashboard uses, so the indexes and the explain comparison are tested against exactly the queries the dashboard runs. Without other written feedback on this milestone, my own testing filled the gap: the access control check that first reported anyone could read the database gave me a clear failure to fix, and the explain output pushed me to judge the index by documents examined rather than by timing. The biggest lesson from this enhancement was that a database is protected in layers, and each layer should still work if another one is skipped. My Python validation and the server-side validator check the same rules on purpose, because a script that connects without my module would bypass the Python checks entirely. I also learned to trust the right measurement. My first explain run showed the indexed Water Rescue query taking 23 milliseconds, slightly longer than the full scan, until I realized MongoDB was choosing between my new index and a breed index from CS-340, and that timing at 10,000 records is mostly noise. The number of documents examined told the real story, and explaining that difference in plain terms is the kind of translation I want to do in a client-facing role. The most nerve-wracking step was enabling access control, since turning it on before creating an admin account would have locked me out of my own database, so I created the account first, backed up the configuration file, and verified each step before moving on.

**Download:** [Narrative (Word)](documents/CS499_Milestone4_Narrative.docx)
