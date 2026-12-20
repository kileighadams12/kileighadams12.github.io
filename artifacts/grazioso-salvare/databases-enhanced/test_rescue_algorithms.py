"""
test_rescue_algorithms.py
Kileigh Adams - CS 499 Milestone Three

Unit tests for rescue_algorithms.py. These run without MongoDB or Dash, which
was one of the main reasons I moved the logic out of the notebook.

Run in Codio with:
    python3 -m unittest test_rescue_algorithms -v
"""

import unittest

from rescue_algorithms import (
    RESCUE_PROFILES, RESET_FILTER, RANK_COLUMN, SCORE_COLUMN,
    PRESCHOOL_TRAINING_MIN_WEEKS, PRESCHOOL_TRAINING_MAX_WEEKS,
    get_profile, build_query, breed_score, age_score, match_score,
    remove_duplicate_animals, rank_candidates, parse_top_k, safe_row_index,
)


def make_dog(animal_id, breed, age_weeks, sex="Intact Female"):
    # Small helper so each test only spells out the fields it cares about.
    return {
        "animal_id": animal_id,
        "animal_type": "Dog",
        "breed": breed,
        "sex_upon_outcome": sex,
        "age_upon_outcome_in_weeks": age_weeks,
    }


class TestLookupTable(unittest.TestCase):

    def test_every_radio_option_has_a_profile(self):
        for key in ("WATER", "MOUNTAIN", "DISASTER"):
            self.assertIsNotNone(get_profile(key))

    def test_lookup_ignores_case(self):
        self.assertIs(get_profile("water"), RESCUE_PROFILES["WATER"])

    def test_reset_and_unknown_values_return_none(self):
        self.assertIsNone(get_profile(RESET_FILTER))
        self.assertIsNone(get_profile("SPACE"))
        self.assertIsNone(get_profile(None))
        self.assertIsNone(get_profile(42))

    def test_query_matches_original_water_query(self):
        # This is the exact query my CS-340 version built for water rescue,
        # so the refactor did not change what MongoDB returns.
        original = {
            "animal_type": "Dog",
            "breed": {"$in": ["Labrador Retriever Mix", "Chesapeake Bay Retriever", "Newfoundland"]},
            "sex_upon_outcome": "Intact Female",
            "age_upon_outcome_in_weeks": {"$gte": 26, "$lte": 156},
        }
        self.assertEqual(build_query(get_profile("WATER")), original)

    def test_query_matches_original_disaster_ages(self):
        query = build_query(get_profile("DISASTER"))
        self.assertEqual(query["age_upon_outcome_in_weeks"], {"$gte": 20, "$lte": 300})
        self.assertEqual(query["sex_upon_outcome"], "Intact Male")

    def test_reset_builds_empty_query(self):
        self.assertEqual(build_query(None), {})


class TestScoring(unittest.TestCase):

    def setUp(self):
        self.water = RESCUE_PROFILES["WATER"]

    def test_first_breed_scores_highest(self):
        first = breed_score("Labrador Retriever Mix", self.water)
        last = breed_score("Newfoundland", self.water)
        self.assertEqual(first, 1.0)
        self.assertGreater(first, last)

    def test_breed_outside_profile_scores_zero(self):
        self.assertEqual(breed_score("Poodle", self.water), 0.0)
        self.assertEqual(breed_score(None, self.water), 0.0)

    def test_ideal_age_scores_one_and_edges_score_zero(self):
        self.assertEqual(age_score(self.water.ideal_age_weeks, self.water), 1.0)
        self.assertEqual(age_score(PRESCHOOL_TRAINING_MIN_WEEKS, self.water), 0.0)
        self.assertEqual(age_score(PRESCHOOL_TRAINING_MAX_WEEKS, self.water), 0.0)

    def test_bad_ages_score_zero_instead_of_crashing(self):
        for bad in (None, "unknown", float("nan"), True, 999):
            self.assertEqual(age_score(bad, self.water), 0.0)

    def test_score_stays_between_zero_and_one_hundred(self):
        best = make_dog("A1", "Labrador Retriever Mix", self.water.ideal_age_weeks)
        worst = make_dog("A2", "Poodle", None)
        self.assertEqual(match_score(best, self.water), 100.0)
        self.assertEqual(match_score(worst, self.water), 0.0)


class TestRanking(unittest.TestCase):

    def setUp(self):
        self.water = RESCUE_PROFILES["WATER"]

    def test_duplicates_are_removed_by_animal_id(self):
        records = [make_dog("A1", "Newfoundland", 80),
                   make_dog("A1", "Newfoundland", 90),
                   make_dog("A2", "Newfoundland", 80)]
        unique = remove_duplicate_animals(records)
        self.assertEqual([r["animal_id"] for r in unique], ["A1", "A2"])
        self.assertEqual(unique[0]["age_upon_outcome_in_weeks"], 80)

    def test_records_without_id_and_non_dicts(self):
        records = [make_dog(None, "Newfoundland", 80), "not a record", None]
        self.assertEqual(len(remove_duplicate_animals(records)), 1)

    def test_results_come_back_best_first_with_ranks(self):
        records = [make_dog("A1", "Newfoundland", 30),            # weak
                   make_dog("A2", "Labrador Retriever Mix", 91),  # best
                   make_dog("A3", "Chesapeake Bay Retriever", 91)]
        ranked = rank_candidates(records, self.water)
        self.assertEqual([r["animal_id"] for r in ranked], ["A2", "A3", "A1"])
        self.assertEqual([r[RANK_COLUMN] for r in ranked], [1, 2, 3])
        scores = [r[SCORE_COLUMN] for r in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_top_k_keeps_only_the_best(self):
        records = [make_dog(f"A{i}", "Newfoundland", 26 + i) for i in range(50)]
        ranked = rank_candidates(records, self.water, top_k=5)
        self.assertEqual(len(ranked), 5)
        # The heap answer has to match a full sort, just with less work.
        full_sort = sorted(records, key=lambda r: match_score(r, self.water), reverse=True)[:5]
        self.assertEqual([r[SCORE_COLUMN] for r in ranked],
                         [match_score(r, self.water) for r in full_sort])

    def test_ties_keep_original_order(self):
        records = [make_dog("FIRST", "Newfoundland", 91),
                   make_dog("SECOND", "Newfoundland", 91)]
        ranked = rank_candidates(records, self.water, top_k=1)
        self.assertEqual(ranked[0]["animal_id"], "FIRST")

    def test_ranking_does_not_change_original_records(self):
        records = [make_dog("A1", "Newfoundland", 91)]
        rank_candidates(records, self.water)
        self.assertNotIn(RANK_COLUMN, records[0])

    def test_bounds_on_empty_input_and_bad_k(self):
        self.assertEqual(rank_candidates([], self.water), [])
        self.assertEqual(rank_candidates(None, self.water), [])
        self.assertEqual(rank_candidates([make_dog("A1", "Newfoundland", 91)], None), [])
        self.assertEqual(rank_candidates([make_dog("A1", "Newfoundland", 91)], self.water, top_k=0), [])
        self.assertEqual(rank_candidates([make_dog("A1", "Newfoundland", 91)], self.water, top_k=-3), [])

    def test_k_larger_than_data_returns_everything(self):
        records = [make_dog("A1", "Newfoundland", 91), make_dog("A2", "Newfoundland", 60)]
        self.assertEqual(len(rank_candidates(records, self.water, top_k=100)), 2)


class TestDashboardHelpers(unittest.TestCase):

    def test_parse_top_k(self):
        self.assertIsNone(parse_top_k("ALL"))
        self.assertIsNone(parse_top_k(None))
        self.assertEqual(parse_top_k(10), 10)
        self.assertEqual(parse_top_k("25"), 25)
        self.assertIsNone(parse_top_k("abc"))
        self.assertIsNone(parse_top_k(-5))

    def test_safe_row_index(self):
        self.assertEqual(safe_row_index([2], 5), 2)
        self.assertEqual(safe_row_index([8], 3), 0)    # the old IndexError case
        self.assertEqual(safe_row_index([-1], 3), 0)
        self.assertEqual(safe_row_index(None, 3), 0)
        self.assertEqual(safe_row_index([], 3), 0)
        self.assertIsNone(safe_row_index([0], 0))
        self.assertIsNone(safe_row_index([0], None))


if __name__ == "__main__":
    unittest.main()
