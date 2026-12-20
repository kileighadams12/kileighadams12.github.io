"""
benchmark_ranking.py
Kileigh Adams - CS 499 Milestone Three

I wrote this to check whether the data structure choices in rescue_algorithms.py
actually make a difference, instead of only claiming they do. It builds fake
shelter records (no MongoDB needed) and times two comparisons:

  1. Duplicate removal: tracking seen IDs in a list versus a set.
  2. Top-k selection: sorting every record versus keeping a size-k min-heap.

Run in Codio with:
    python3 benchmark_ranking.py
"""

import heapq
import random
import timeit

from rescue_algorithms import RESCUE_PROFILES, match_score, remove_duplicate_animals

# Fixed seed so the fake data is the same every run
random.seed(499)

PROFILE = RESCUE_PROFILES["WATER"]
TOP_K = 10
REPEATS = 5
BREEDS = list(PROFILE.breeds) + ["Poodle", "Beagle", "Pit Bull Mix"]


def make_records(count):
    # About 10 percent of the records reuse an earlier animal_id, roughly like
    # an animal that shows up again with a second outcome.
    records = []
    for i in range(count):
        if i > 0 and random.random() < 0.10:
            animal_id = f"A{random.randrange(i)}"
        else:
            animal_id = f"A{i}"
        records.append({
            "animal_id": animal_id,
            "breed": random.choice(BREEDS),
            "age_upon_outcome_in_weeks": random.randint(10, 400),
        })
    return records


def dedupe_with_list(records):
    # Same logic as remove_duplicate_animals, but "in seen_ids" scans a list.
    seen_ids = []
    unique_records = []
    for record in records:
        animal_id = record.get("animal_id")
        if animal_id in seen_ids:
            continue
        seen_ids.append(animal_id)
        unique_records.append(record)
    return unique_records


def top_k_with_sort(records):
    # Score everything, sort everything, keep the first k.
    scored = [(match_score(r, PROFILE), r["animal_id"]) for r in records]
    scored.sort(reverse=True)
    return scored[:TOP_K]


def top_k_with_heap(records):
    # Score everything, but only ever hold k entries in a min-heap.
    heap = []
    for record in records:
        entry = (match_score(record, PROFILE), record["animal_id"])
        if len(heap) < TOP_K:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heappushpop(heap, entry)
    return sorted(heap, reverse=True)


def best_time(function, records):
    # Take the fastest of several runs so background noise matters less.
    return min(timeit.repeat(lambda: function(records), number=1, repeat=REPEATS))


def main():
    print(f"{'records':>8} | {'dedupe list':>12} | {'dedupe set':>11} | "
          f"{'top-k sort':>11} | {'top-k heap':>11}")
    print("-" * 66)
    for count in (1_000, 10_000, 50_000):
        records = make_records(count)

        # Make sure both versions agree before comparing their speed
        assert dedupe_with_list(records) == remove_duplicate_animals(records)
        assert [s for s, _ in top_k_with_sort(records)] == [s for s, _ in top_k_with_heap(records)]

        list_time = best_time(dedupe_with_list, records)
        set_time = best_time(remove_duplicate_animals, records)
        sort_time = best_time(top_k_with_sort, records)
        heap_time = best_time(top_k_with_heap, records)
        print(f"{count:>8,} | {list_time * 1000:>9.1f} ms | {set_time * 1000:>8.1f} ms | "
              f"{sort_time * 1000:>8.1f} ms | {heap_time * 1000:>8.1f} ms")


if __name__ == "__main__":
    main()
