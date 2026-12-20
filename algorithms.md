---
title: Algorithms and Data Structures
---

[Self-Assessment](./) · [Code Review](code-review.html) · [Software Design](software-design.html) · [Algorithms and Data Structures](algorithms.html) · [Databases](databases.html)

---

## Enhancement Two: Algorithms and Data Structures

**Artifact:** Grazioso Salvare Dashboard, Python and Dash, CS-340 Client/Server Development

### Code

- [Original code]({{ site.github.repository_url }}/tree/main/artifacts/grazioso-salvare/original)
- [Enhanced code]({{ site.github.repository_url }}/tree/main/artifacts/grazioso-salvare/algorithms-enhanced)


### Narrative

The artifact for my algorithms and data structures enhancement is the Grazioso Salvare animal shelter dashboard I built in CS-340 Client/Server Development in Fall 2025. Grazioso Salvare is a fictional company that trains dogs for search and rescue, and the dashboard lets its staff browse Austin Animal Center outcome data stored in MongoDB and filter it down to dogs that fit one of three rescue types: water, mountain or wilderness, and disaster or individual tracking. The original version was a single Jupyter notebook cell built with Python, Dash, and pandas that connected to the database through a CRUD module I also wrote for that course, and it displayed the results in a data table with a breed chart and a location map.

I selected this artifact because the original code had the classic weaknesses of a first working version, and every one of them was an algorithms and data structures problem I could fix and measure. All of the filtering rules lived inside one callback as an if/elif chain that copied the same MongoDB query three times, the age limits were magic numbers typed into each copy, the results came back in whatever order the database returned them, and the map pulled values by column position, which crashed with an IndexError whenever a user selected a row and then switched to a filter with fewer results. For the enhancement, I moved the rescue logic into a new module called rescue_algorithms.py and replaced the if/elif chain with a dictionary lookup table of frozen RescueProfile objects, so each rescue type is defined once and a new type means adding one entry. I replaced the magic numbers with named constants, and I added a weighted ranking that scores each dog on breed preference and on how close it is to the ideal training age, so the strongest candidates appear on the first page. The ranking removes duplicate animals by tracking IDs in a hash set, and it keeps only the top N results the user asks for in a min-heap, which runs in O(n log k) time instead of the O(n log n) a full sort would take. I also added bounds checking for empty results, invalid row selections, missing coordinates, and unnamed animals, rewrote the map to look up columns by name, and wrote 21 unit tests that check every function without needing Dash or MongoDB running.

In Module One, I planned for this enhancement to meet outcome three, and I believe it does, since every change involved choosing a data structure for a specific job and weighing what that choice cost against what it gained. The enhancement also supports outcome four, because separating the logic into a testable module, writing a unit test suite, and building a benchmark to verify my claims are the habits of professional software engineering. My outcome coverage plan has not changed. My databases enhancement in Milestone Four will cover the rest of outcome four and outcome five through the CRUD module and the MongoDB configuration, and my finalized ePortfolio and professional self-assessment will complete outcomes one and two.

The most valuable lesson came from testing my own assumptions. I wrote a benchmark script that times each data structure choice against a simpler alternative on generated shelter records, expecting both of my changes to show large improvements. When I ran it in Codio at 10,000 records, which is close to the size of the real Austin Animal Center dataset, the hash set delivered: removing duplicates with a list took about 1.85 seconds because every lookup scanned the whole list, while the set version finished in about 4 milliseconds. At 50,000 records the gap became dramatic, with the list taking almost 44 seconds against about 16 milliseconds for the set, which showed me what quadratic growth actually looks like. The heap was more humbling, since it only cut the top-ten selection from about 73 milliseconds to about 53, because calculating each dog's score takes far more time than the sorting the heap saves. That result taught me that Big O notation describes how an algorithm grows but does not tell the whole story about where the time goes, and it gave me an honest trade-off to report. At the size of the real data, the heap is a modest gain, saving about 30 percent at both 10,000 and 50,000 records, while the set is the change that matters most today.

My biggest challenge was that the original logic was tangled into Dash callbacks, which made it impossible to test without running the full dashboard and a database. Pulling it into its own module was more work than editing the callback in place, but it is the reason I could write unit tests and benchmarks at all. Testing also exposed the map crash, which I had never noticed in CS-340 because I always clicked through the filters in the same order. The weighted score raised a question I could not answer from the code alone, since I treated the order of each breed list as Grazioso Salvare's order of preference. I documented that assumption in the code, and in a real project I would confirm it with the client before shipping, which is exactly the kind of conversation between a client and an engineering team I want my career to center on.

**Download:** [Narrative (Word)](documents/CS499_Milestone3_Narrative.docx)
