CS 499 Milestone Four - Databases
Kileigh Adams

original/   My CS-340 Grazioso Salvare CRUD module and dashboard, unchanged.
enhanced/   The enhanced version, including my Milestone Three algorithm work,
            which the dashboard still uses.

New or changed in Milestone Four
  CRUD_Python_Module.py   Credentials from aac.env instead of the notebook,
                          connection timeouts with a startup ping, logging
                          instead of print, an allowlist of query and update
                          operators (blocks $where and other injection paths),
                          refusal of empty update and delete queries,
                          validation of new animal records, optional
                          projection, limit, and sort on read, and a count_by
                          aggregation pipeline.
  db_setup.py             Creates a compound index for the rescue queries and
                          an animal_id index, adds a $jsonSchema validator,
                          prints a full-scan vs index comparison from
                          MongoDB's explain output, and checks that access
                          control refuses unauthenticated requests.
  test_crud_module.py     28 unit tests (no MongoDB needed).
  ProjectTwoDashboard_Enhanced.ipynb
                          No password in the notebook, reads skip _id, and a
                          database summary built from count_by.
  aac.env.example         Template for the credentials file.
  .gitignore              Keeps aac.env and the log file off GitHub.

Unchanged from Milestone Three
  rescue_algorithms.py, test_rescue_algorithms.py, benchmark_ranking.py

How to run in Codio
  1. Put all enhanced files in the same folder as "Grazioso Salvare Logo.png".
  2. cp aac.env.example aac.env, then put the real password in aac.env.
  3. Tests:      python3 -m unittest test_crud_module test_rescue_algorithms -v
  4. Database:   python3 db_setup.py
  5. Dashboard:  open ProjectTwoDashboard_Enhanced.ipynb and run the cell.
