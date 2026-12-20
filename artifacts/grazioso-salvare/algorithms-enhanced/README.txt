CS 499 Milestone Three - Algorithms and Data Structures
Kileigh Adams

original/   My CS-340 Grazioso Salvare dashboard and CRUD module, unchanged.
enhanced/   The enhanced version.

Files in enhanced/
  rescue_algorithms.py               Rescue profile lookup table, named constants,
                                     weighted scoring, hash-set duplicate removal,
                                     min-heap top-k ranking, and bounds-check helpers.
  ProjectTwoDashboard_Enhanced.ipynb The dashboard, now using rescue_algorithms.py,
                                     with a Top N dropdown and ranked results.
  test_rescue_algorithms.py          21 unit tests (no MongoDB or Dash needed).
  benchmark_ranking.py               Times list vs set duplicate removal and
                                     full sort vs heap top-k selection.

The enhanced dashboard imports original/CRUD_Python_Module.py unchanged. The CRUD
enhancements come in Milestone Four.

How to run in Codio
  1. Put all enhanced files in the same folder as "Grazioso Salvare Logo.png".
  2. Tests:      python3 -m unittest test_rescue_algorithms -v
  3. Benchmark:  python3 benchmark_ranking.py
  4. Dashboard:  open ProjectTwoDashboard_Enhanced.ipynb and run the cell.
