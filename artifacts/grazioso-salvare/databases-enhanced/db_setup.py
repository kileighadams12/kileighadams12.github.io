"""
db_setup.py
Kileigh Adams - CS 499 Milestone Four (Databases)

One-time setup for the AAC database. The CRUD module protects the data from
the Python side, and this script makes changes on the MongoDB side:

  indexes    Creates a compound index that matches the dashboard's rescue
             queries, plus an index on animal_id.
  validator  Adds a $jsonSchema validator so MongoDB itself rejects animal
             records with missing IDs or non-numeric ages and coordinates.
  explain    Runs each rescue query twice, once forced to scan the whole
             collection and once allowed to use the index, and prints how
             many documents MongoDB had to look at each time.
  check-auth Tries to read the database without a password. Once access
             control is turned on, MongoDB should refuse.

Run every step:       python3 db_setup.py
Run one step:         python3 db_setup.py explain

Creating indexes and changing the validator need more privileges than the
dashboard's aacuser account has, which is the point of least privilege. The
script connects with AAC_ADMIN_USER and AAC_ADMIN_PASS from aac.env. If those
are not set, it connects without a password, which only works while access
control is still off.
"""

import argparse
import os
import sys
from urllib.parse import quote_plus

from pymongo import ASCENDING, MongoClient
from pymongo.errors import OperationFailure, PyMongoError

from CRUD_Python_Module import (
    CONNECT_TIMEOUT_MS, DEFAULT_COLLECTION, DEFAULT_DB, DEFAULT_HOST, DEFAULT_PORT,
    ENV_COLLECTION, ENV_DB, ENV_HOST, ENV_PORT, NUMERIC_FIELDS, REQUIRED_FIELDS,
    SERVER_SELECTION_TIMEOUT_MS, default_env_file, load_env_file,
)
from rescue_algorithms import RESCUE_PROFILES, build_query

ENV_ADMIN_USER = "AAC_ADMIN_USER"
ENV_ADMIN_PASS = "AAC_ADMIN_PASS"

# MongoDB's error code for "you are not allowed to do that"
UNAUTHORIZED_CODE = 13
# MongoDB's error code for "this document breaks the collection's validator"
VALIDATION_FAILED_CODE = 121

# ---------------------------------------------------------------------------
# Index design
# ---------------------------------------------------------------------------
# My code review planned indexes on breed, sex, and age. Three separate
# indexes would still leave MongoDB picking just one and checking the rest of
# each document by hand, so I combined them into one compound index in the
# order MongoDB recommends (the ESR rule): fields matched exactly come first
# (animal_type and sex_upon_outcome), then breed, which the query matches
# against a short list with $in, and the age range comes last, because a
# range in the middle of an index stops the fields after it from narrowing
# the search.
RESCUE_INDEX_NAME = "rescue_filter_idx"
RESCUE_INDEX_KEYS = [
    ("animal_type", ASCENDING),
    ("sex_upon_outcome", ASCENDING),
    ("breed", ASCENDING),
    ("age_upon_outcome_in_weeks", ASCENDING),
]

# The algorithms enhancement removes duplicate animals by animal_id, and any
# lookup of a single animal uses it. It is not unique because the same
# animal can appear once per shelter outcome.
ANIMAL_ID_INDEX_NAME = "animal_id_idx"
ANIMAL_ID_INDEX_KEYS = [("animal_id", ASCENDING)]

# ---------------------------------------------------------------------------
# Schema validator
# ---------------------------------------------------------------------------
# "moderate" means new documents and updates to valid documents are checked,
# but older documents that already break a rule are left alone until someone
# fixes them. That way turning the validator on cannot lock any existing
# animal out of updates. "error" means a bad write is refused, not just
# logged as a warning.
NUMBER_TYPES = ["double", "int", "long", "decimal"]
ANIMAL_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": list(REQUIRED_FIELDS),
        "properties": dict(
            [(field, {"bsonType": "string", "minLength": 1,
                      "description": "required, non-empty text"})
             for field in REQUIRED_FIELDS]
            + [(field, {"bsonType": NUMBER_TYPES, "description": "must be a number"})
               for field in NUMERIC_FIELDS]
        ),
    }
}
VALIDATION_LEVEL = "moderate"
VALIDATION_ACTION = "error"


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def connect_admin():
    """Connect with the admin account from aac.env, or without one."""
    load_env_file(default_env_file())
    host = os.environ.get(ENV_HOST) or DEFAULT_HOST
    port = int(os.environ.get(ENV_PORT) or DEFAULT_PORT)
    user = os.environ.get(ENV_ADMIN_USER)
    secret = os.environ.get(ENV_ADMIN_PASS)

    if user and secret:
        uri = f"mongodb://{quote_plus(user)}:{quote_plus(secret)}@{host}:{port}/?authSource=admin"
        print(f"Connecting to {host}:{port} as {user}")
    else:
        uri = f"mongodb://{host}:{port}/"
        print(f"Connecting to {host}:{port} without a password "
              f"(set {ENV_ADMIN_USER} and {ENV_ADMIN_PASS} once access control is on)")

    client = MongoClient(uri, serverSelectionTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
                         connectTimeoutMS=CONNECT_TIMEOUT_MS)
    client.admin.command("ping")
    return client


def get_collection(client):
    db_name = os.environ.get(ENV_DB) or DEFAULT_DB
    col_name = os.environ.get(ENV_COLLECTION) or DEFAULT_COLLECTION
    return client[db_name][col_name]


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------

def create_indexes(collection):
    print("\n== Indexes ==")
    # create_index does nothing if the same index already exists, so this
    # step is safe to run more than once
    for name, keys in ((RESCUE_INDEX_NAME, RESCUE_INDEX_KEYS),
                       (ANIMAL_ID_INDEX_NAME, ANIMAL_ID_INDEX_KEYS)):
        collection.create_index(keys, name=name)
        print(f"  ready: {name} on {', '.join(field for field, _ in keys)}")
    print("  all indexes now on the collection:")
    for name in sorted(collection.index_information()):
        print(f"    {name}")


def apply_validator(collection):
    print("\n== Schema validator ==")
    collection.database.command(
        "collMod", collection.name,
        validator=ANIMAL_SCHEMA,
        validationLevel=VALIDATION_LEVEL,
        validationAction=VALIDATION_ACTION,
    )
    print(f"  validator applied (level={VALIDATION_LEVEL}, action={VALIDATION_ACTION})")
    print(f"  required text fields: {', '.join(REQUIRED_FIELDS)}")
    print(f"  number-only fields:   {', '.join(NUMERIC_FIELDS)}")

    # Prove it works: this record has no animal_id and a text age, so
    # MongoDB should refuse it. If it somehow gets in, I delete it right away.
    bad_record = {"animal_type": "Dog", "breed": "Test Breed",
                  "age_upon_outcome_in_weeks": "ten", "db_setup_test": True}
    try:
        collection.insert_one(bad_record)
        collection.delete_many({"db_setup_test": True})
        print("  WARNING: MongoDB accepted a bad record, so the validator is not active")
    except OperationFailure as error:
        if error.code == VALIDATION_FAILED_CODE:
            print("  check passed: MongoDB refused a record with no animal_id and a text age")
        elif error.code == UNAUTHORIZED_CODE:
            # The admin account has no insert rights on purpose, so it cannot
            # run this test write. The validator itself was still applied.
            print("  check skipped: this account cannot insert records (least privilege)")
        else:
            raise


def _find_stages(plan, found):
    # Explain output nests plans inside each other, and the layout changes
    # between MongoDB versions, so I walk the whole thing and collect every
    # stage name instead of assuming where it sits
    if isinstance(plan, dict):
        if "stage" in plan:
            found.append(plan["stage"])
        for value in plan.values():
            _find_stages(value, found)
    elif isinstance(plan, list):
        for item in plan:
            _find_stages(item, found)
    return found


def explain_query(collection, query, force_collection_scan):
    """Return the plan type and work counts for one query."""
    command = {"find": collection.name, "filter": query}
    if force_collection_scan:
        # $natural tells MongoDB to ignore every index and read documents in
        # the order they are stored, which is what happened before I added
        # the index
        command["hint"] = {"$natural": 1}
    result = collection.database.command("explain", command, verbosity="executionStats")
    stages = _find_stages(result.get("queryPlanner", {}).get("winningPlan", {}), [])
    stats = result.get("executionStats", {})
    if "IXSCAN" in stages:
        plan = "IXSCAN (index)"
    elif "COLLSCAN" in stages:
        plan = "COLLSCAN (full scan)"
    else:
        plan = "/".join(stages) or "unknown"
    return {
        "plan": plan,
        "docs_examined": stats.get("totalDocsExamined", 0),
        "keys_examined": stats.get("totalKeysExamined", 0),
        "returned": stats.get("nReturned", 0),
        "millis": stats.get("executionTimeMillis", 0),
    }


def explain_all(collection):
    print("\n== Query plans: full scan vs index ==")
    try:
        total = collection.estimated_document_count()
    except AttributeError:
        # Older PyMongo versions in some Codio images do not have this method
        total = collection.count_documents({})
    print(f"  collection size: {total} documents\n")
    header = f"  {'Rescue type':<32}{'Plan':<22}{'Docs read':>10}{'Keys read':>11}{'Returned':>10}{'ms':>6}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for profile in RESCUE_PROFILES.values():
        query = build_query(profile)
        for forced in (True, False):
            row = explain_query(collection, query, forced)
            label = profile.label if forced else ""
            print(f"  {label:<32}{row['plan']:<22}{row['docs_examined']:>10}"
                  f"{row['keys_examined']:>11}{row['returned']:>10}{row['millis']:>6}")
    print("\n  Docs read is how many full documents MongoDB had to open. With the index,")
    print("  it should be close to the number returned instead of the whole collection.")


def check_auth():
    print("\n== Access control check ==")
    load_env_file(default_env_file())
    host = os.environ.get(ENV_HOST) or DEFAULT_HOST
    port = int(os.environ.get(ENV_PORT) or DEFAULT_PORT)
    db_name = os.environ.get(ENV_DB) or DEFAULT_DB
    client = MongoClient(f"mongodb://{host}:{port}/",
                         serverSelectionTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
                         connectTimeoutMS=CONNECT_TIMEOUT_MS)
    try:
        client[db_name].list_collection_names()
        print("  FAIL: anyone can read the database without a password.")
        print("  Access control is still off.")
        return False
    except OperationFailure as error:
        if error.code == UNAUTHORIZED_CODE:
            print("  PASS: MongoDB refused an unauthenticated request.")
            return True
        raise
    finally:
        client.close()


STEPS = ("indexes", "validator", "explain", "check-auth")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Set up the AAC database.")
    parser.add_argument("step", nargs="?", default="all", choices=STEPS + ("all",),
                        help="which step to run (default: all)")
    args = parser.parse_args(argv)

    try:
        if args.step == "check-auth":
            return 0 if check_auth() else 1

        client = connect_admin()
        collection = get_collection(client)
        if args.step in ("indexes", "all"):
            create_indexes(collection)
        if args.step in ("validator", "all"):
            apply_validator(collection)
        if args.step in ("explain", "all"):
            explain_all(collection)
        client.close()
        if args.step == "all":
            check_auth()
        return 0
    except OperationFailure as error:
        print(f"\nMongoDB refused the request: {error}")
        print("This account may not have permission for this step.")
        return 1
    except PyMongoError as error:
        print(f"\nCould not finish: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
