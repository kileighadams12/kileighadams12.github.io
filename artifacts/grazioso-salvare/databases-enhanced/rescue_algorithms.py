"""
rescue_algorithms.py
Kileigh Adams - CS 499 Milestone Three (Algorithms and Data Structures)

In my original CS-340 dashboard, all of the rescue filtering logic lived inside
one Dash callback as an if/elif chain with three nearly identical copies of the
same MongoDB query. I pulled that logic out into this module so that:

  1. Each rescue type is described once, as data, in a dictionary lookup table.
  2. The rules can be tested on their own without Dash or MongoDB running.
  3. I could add a weighted ranking that puts the best training candidates first,
     using a hash set to skip duplicate animals and a min-heap to keep only the
     top k results.

The dashboard notebook imports everything it needs from here.
"""

import heapq
import math
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Named constants
# ---------------------------------------------------------------------------
# The original code had magic numbers like 26, 156, 20, and 300 typed straight
# into each query. I gave them names so a reader knows what they mean and so
# a change to the client's age rules only has to happen in one place.

PRESCHOOL_TRAINING_MIN_WEEKS = 26     # about six months old
PRESCHOOL_TRAINING_MAX_WEEKS = 156    # about three years old
DISASTER_TRAINING_MIN_WEEKS = 20      # disaster dogs can start a little younger
DISASTER_TRAINING_MAX_WEEKS = 300     # and stay eligible a lot longer

# The weighted score is built from two parts. I weighted breed a little higher
# than age because breed is the main thing Grazioso Salvare's requirements
# are organized around, while age is already filtered to an acceptable window.
BREED_WEIGHT = 0.6
AGE_WEIGHT = 0.4
MAX_SCORE = 100

# Filter values that come from the dashboard radio buttons
RESET_FILTER = "RESET"

# Column names I add to ranked results
RANK_COLUMN = "rank"
SCORE_COLUMN = "match_score"


# ---------------------------------------------------------------------------
# Rescue profiles (the lookup table)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RescueProfile:
    """Everything that defines one rescue type.

    I made this frozen so a profile cannot be changed by accident while the
    dashboard is running. Breeds are stored two ways on purpose:
      - breeds keeps the order, which I treat as the client's preference order
        when scoring (the first breed listed scores highest).
      - breed_set is a hash set built from the same names, so checking whether
        an animal's breed qualifies is O(1) on average instead of scanning
        the list every time.
    """
    label: str
    breeds: tuple
    sex: str
    min_age_weeks: int
    max_age_weeks: int

    @property
    def breed_set(self):
        return frozenset(self.breeds)

    @property
    def ideal_age_weeks(self):
        # I treat the middle of the allowed age window as the ideal age, since
        # a dog there has the most usable training time on either side.
        return (self.min_age_weeks + self.max_age_weeks) / 2


# One dictionary replaces the whole if/elif chain. Adding a new rescue type
# now means adding one entry here instead of copying another query block.
RESCUE_PROFILES = {
    "WATER": RescueProfile(
        label="Water Rescue",
        breeds=("Labrador Retriever Mix", "Chesapeake Bay Retriever", "Newfoundland"),
        sex="Intact Female",
        min_age_weeks=PRESCHOOL_TRAINING_MIN_WEEKS,
        max_age_weeks=PRESCHOOL_TRAINING_MAX_WEEKS,
    ),
    "MOUNTAIN": RescueProfile(
        label="Mountain or Wilderness Rescue",
        breeds=("German Shepherd", "Alaskan Malamute", "Old English Sheepdog",
                "Siberian Husky", "Rottweiler"),
        sex="Intact Male",
        min_age_weeks=PRESCHOOL_TRAINING_MIN_WEEKS,
        max_age_weeks=PRESCHOOL_TRAINING_MAX_WEEKS,
    ),
    "DISASTER": RescueProfile(
        label="Disaster or Individual Tracking",
        breeds=("Doberman Pinscher", "German Shepherd", "Golden Retriever",
                "Bloodhound", "Rottweiler"),
        sex="Intact Male",
        min_age_weeks=DISASTER_TRAINING_MIN_WEEKS,
        max_age_weeks=DISASTER_TRAINING_MAX_WEEKS,
    ),
}


def get_profile(filter_key):
    """Look up a rescue profile by its radio button value.

    Returns None for RESET or for anything unexpected. The original code
    silently fell through to "show everything" on an unknown value too, but
    now that behavior is deliberate and in one place instead of an accident
    of the if/elif chain.
    """
    if not isinstance(filter_key, str):
        return None
    return RESCUE_PROFILES.get(filter_key.upper())


def build_query(profile):
    """Turn a profile into a MongoDB query document.

    An empty dictionary asks MongoDB for every animal, which is what RESET
    should do.
    """
    if profile is None:
        return {}
    return {
        "animal_type": "Dog",
        "breed": {"$in": list(profile.breeds)},
        "sex_upon_outcome": profile.sex,
        "age_upon_outcome_in_weeks": {
            "$gte": profile.min_age_weeks,
            "$lte": profile.max_age_weeks,
        },
    }


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _as_number(value):
    """Return value as a float, or None if it is missing or not a real number.

    Records from the shelter data are not always clean, so I check this
    before doing any math instead of letting a bad value crash the callback.
    """
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def breed_score(breed, profile):
    """Score from 0.0 to 1.0 based on where the breed falls in the profile list.

    The first breed scores 1.0 and each later breed scores a little less.
    A breed that is not in the profile at all scores 0.0. I check the hash set
    first so non-matching breeds are rejected in constant time before I ever
    look up the position.
    """
    if breed not in profile.breed_set:
        return 0.0
    position = profile.breeds.index(breed)
    return (len(profile.breeds) - position) / len(profile.breeds)


def age_score(age_weeks, profile):
    """Score from 0.0 to 1.0 based on how close the dog is to the ideal age.

    A dog exactly at the middle of the window scores 1.0, and the score drops
    in a straight line to 0.0 at either edge. Anything outside the window, or
    a missing age, scores 0.0.
    """
    age = _as_number(age_weeks)
    if age is None:
        return 0.0
    if age < profile.min_age_weeks or age > profile.max_age_weeks:
        return 0.0
    half_window = (profile.max_age_weeks - profile.min_age_weeks) / 2
    if half_window == 0:
        return 1.0
    distance = abs(age - profile.ideal_age_weeks)
    return max(0.0, 1.0 - distance / half_window)


def match_score(record, profile):
    """Combine breed and age into one weighted score out of 100."""
    weighted = (BREED_WEIGHT * breed_score(record.get("breed"), profile)
                + AGE_WEIGHT * age_score(record.get("age_upon_outcome_in_weeks"), profile))
    return round(weighted * MAX_SCORE, 1)


# ---------------------------------------------------------------------------
# Ranking
# ---------------------------------------------------------------------------

def remove_duplicate_animals(records):
    """Keep only the first record for each animal_id.

    The Austin Animal Center data can list the same animal more than once if it
    had more than one outcome. Without this step, one dog could take up two
    spots in the top results. I track IDs I have already seen in a set, so each
    check is O(1) on average and the whole pass is O(n). Doing the same thing
    with a list would be O(n^2) because every check would scan the list.
    Records without an animal_id are kept, since I have no safe way to tell
    whether they are duplicates.
    """
    seen_ids = set()
    unique_records = []
    for record in records:
        if not isinstance(record, dict):
            continue
        animal_id = record.get("animal_id")
        if animal_id is None:
            unique_records.append(record)
            continue
        if animal_id in seen_ids:
            continue
        seen_ids.add(animal_id)
        unique_records.append(record)
    return unique_records


def rank_candidates(records, profile, top_k=None):
    """Return the top_k best matches for a profile, best first.

    How it works:
      - Duplicates are removed first using a hash set.
      - Each record gets a weighted match score.
      - A min-heap holds at most top_k records. The weakest record in the heap
        is always on top, so when a better record comes along I swap it in
        with heappushpop. That keeps the work at O(n log k) instead of the
        O(n log n) it would take to sort every record just to keep a few.
      - Ties go to the record that came first, which I handle with a counter
        so the heap never has to compare two dictionaries.

    Bounds checks: a top_k of None means "keep everything", and a top_k of
    zero or less, or an empty record list, returns an empty list instead of
    raising an error.
    """
    if profile is None or not records:
        return []

    unique_records = remove_duplicate_animals(records)
    if top_k is None:
        top_k = len(unique_records)
    if not isinstance(top_k, int) or top_k <= 0:
        return []

    heap = []
    for counter, record in enumerate(unique_records):
        score = match_score(record, profile)
        # Negative counter means an earlier record wins a tie, because the
        # heap pops the smallest tuple first and the later record is smaller.
        entry = (score, -counter, record)
        if len(heap) < top_k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heappushpop(heap, entry)

    # The heap is only partially ordered, so I sort the small final set of
    # k entries from best to worst before numbering them.
    best_first = sorted(heap, reverse=True)

    ranked = []
    for rank, (score, _, record) in enumerate(best_first, start=1):
        # I copy the record so ranking never changes the original data.
        ranked_record = dict(record)
        ranked_record[RANK_COLUMN] = rank
        ranked_record[SCORE_COLUMN] = score
        ranked.append(ranked_record)
    return ranked


# ---------------------------------------------------------------------------
# Dashboard helpers
# ---------------------------------------------------------------------------

def parse_top_k(top_n_value):
    """Convert the Top N dropdown value into an int, or None for all results.

    Anything I do not recognize falls back to None (show all) rather than
    crashing, since the dropdown is the only place this value comes from.
    """
    if top_n_value is None or top_n_value == "ALL":
        return None
    number = _as_number(top_n_value)
    if number is None or number <= 0:
        return None
    return int(number)


def safe_row_index(selected_rows, row_count):
    """Return a row number that is guaranteed to exist, or None if there are no rows.

    In the original dashboard, if row 8 was selected and I then switched to a
    filter with only 3 results, the map callback asked for row 8 and crashed
    with an IndexError. This checks the selection against the real row count
    and falls back to the first row.
    """
    if not isinstance(row_count, int) or row_count <= 0:
        return None
    if not selected_rows:
        return 0
    row = selected_rows[0]
    if not isinstance(row, int) or row < 0 or row >= row_count:
        return 0
    return row
