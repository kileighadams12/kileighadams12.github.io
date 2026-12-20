"""
test_crud_module.py
Kileigh Adams - CS 499 Milestone Four (Databases)

Unit tests for the enhanced CRUD module. MongoClient is replaced with a mock,
so these run without MongoDB. Each test lines up with a finding from my code
review, so a failing test points straight at the problem it guards against.

Run with:  python3 -m unittest test_crud_module -v
"""

import logging
import os
import tempfile
import unittest
from unittest import mock

from pymongo.errors import OperationFailure, ServerSelectionTimeoutError

import CRUD_Python_Module as crud
from CRUD_Python_Module import (
    AnimalShelter, DatabaseConfigError, DatabaseConnectionError, InvalidQueryError,
)

# A password with characters that would break a connection string if they
# were not escaped
TEST_PASSWORD = "p@ss:word/123"
CREDENTIAL_VARS = (crud.ENV_USER, crud.ENV_PASS, crud.ENV_HOST, crud.ENV_PORT,
                   crud.ENV_DB, crud.ENV_COLLECTION)

VALID_ANIMAL = {"animal_id": "A999999", "animal_type": "Dog",
                "breed": "Labrador Retriever Mix", "age_upon_outcome_in_weeks": 52.0}


class ShelterTestCase(unittest.TestCase):
    """Builds an AnimalShelter connected to a mock instead of MongoDB."""

    def setUp(self):
        # Clear any real credentials so every test starts the same way
        self.saved_env = {k: os.environ.pop(k) for k in CREDENTIAL_VARS if k in os.environ}
        patcher = mock.patch.object(crud, "MongoClient")
        self.mock_client_class = patcher.start()
        self.addCleanup(patcher.stop)
        self.mock_client = self.mock_client_class.return_value
        self.mock_collection = mock.MagicMock()
        self.mock_client.__getitem__.return_value.__getitem__.return_value = self.mock_collection

    def tearDown(self):
        for key in CREDENTIAL_VARS:
            os.environ.pop(key, None)
        os.environ.update(self.saved_env)

    def make_shelter(self):
        # env_file="" means "do not read aac.env", so a real file on the
        # machine cannot change the test results
        return AnimalShelter("aacuser", TEST_PASSWORD, env_file="")


class CredentialTests(ShelterTestCase):
    """Finding 1: credentials were hardcoded in the notebook."""

    def test_missing_credentials_raise_clear_error(self):
        with self.assertRaises(DatabaseConfigError):
            AnimalShelter(env_file="")
        self.mock_client_class.assert_not_called()

    def test_credentials_load_from_env_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as env_file:
            env_file.write("# test file\nAAC_USER=fileuser\nAAC_PASS='filepass'\n")
            path = env_file.name
        self.addCleanup(os.remove, path)
        AnimalShelter(env_file=path)
        uri = self.mock_client_class.call_args[0][0]
        self.assertIn("fileuser:filepass@", uri)

    def test_existing_environment_wins_over_file(self):
        os.environ[crud.ENV_USER] = "realuser"
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as env_file:
            env_file.write("AAC_USER=fileuser\n")
            path = env_file.name
        self.addCleanup(os.remove, path)
        crud.load_env_file(path)
        self.assertEqual(os.environ[crud.ENV_USER], "realuser")

    def test_special_characters_in_password_are_escaped(self):
        self.make_shelter()
        uri = self.mock_client_class.call_args[0][0]
        self.assertNotIn(TEST_PASSWORD, uri)
        self.assertIn("p%40ss%3Aword%2F123", uri)

    def test_password_never_appears_in_logs(self):
        with self.assertLogs("aac_crud", level=logging.INFO) as captured:
            shelter = self.make_shelter()
            shelter.read({"breed": "Newfoundland"})
        self.assertTrue(captured.output)
        for line in captured.output:
            self.assertNotIn(TEST_PASSWORD, line)


class ConnectionTests(ShelterTestCase):
    """Finding 4: no timeouts, and errors only printed."""

    def test_timeouts_are_set(self):
        self.make_shelter()
        kwargs = self.mock_client_class.call_args[1]
        self.assertEqual(kwargs["serverSelectionTimeoutMS"], crud.SERVER_SELECTION_TIMEOUT_MS)
        self.assertEqual(kwargs["connectTimeoutMS"], crud.CONNECT_TIMEOUT_MS)
        self.assertEqual(kwargs["socketTimeoutMS"], crud.SOCKET_TIMEOUT_MS)

    def test_unreachable_server_fails_fast_with_clear_error(self):
        self.mock_client.admin.command.side_effect = ServerSelectionTimeoutError("down")
        with self.assertLogs("aac_crud", level=logging.ERROR):
            with self.assertRaises(DatabaseConnectionError):
                self.make_shelter()
        self.mock_client.close.assert_called_once()

    def test_database_error_during_read_is_logged_and_returns_empty_list(self):
        shelter = self.make_shelter()
        self.mock_collection.find.side_effect = OperationFailure("boom")
        with self.assertLogs("aac_crud", level=logging.ERROR):
            self.assertEqual(shelter.read({}), [])


class QueryValidationTests(ShelterTestCase):
    """Finding 3: queries went to MongoDB unchecked."""

    def test_dashboard_rescue_query_is_allowed(self):
        from rescue_algorithms import RESCUE_PROFILES, build_query
        shelter = self.make_shelter()
        self.mock_collection.find.return_value = [VALID_ANIMAL]
        for profile in RESCUE_PROFILES.values():
            self.assertEqual(shelter.read(build_query(profile)), [VALID_ANIMAL])

    def test_where_operator_is_rejected(self):
        shelter = self.make_shelter()
        with self.assertRaises(InvalidQueryError):
            shelter.read({"$where": "sleep(5000)"})
        self.mock_collection.find.assert_not_called()

    def test_operator_hidden_inside_a_field_is_rejected(self):
        shelter = self.make_shelter()
        for query in ({"breed": {"$function": {}}},
                      {"breed": {"$regex": ".*"}},
                      {"name": {"nested": {"$where": "1"}}}):
            with self.assertRaises(InvalidQueryError):
                shelter.read(query)
        self.mock_collection.find.assert_not_called()

    def test_or_query_checks_every_branch(self):
        shelter = self.make_shelter()
        shelter.read({"$or": [{"breed": "Bloodhound"}, {"breed": "Rottweiler"}]})
        with self.assertRaises(InvalidQueryError):
            shelter.read({"$or": [{"breed": "Bloodhound"}, {"$where": "1"}]})

    def test_deeply_nested_query_is_rejected(self):
        query = {"breed": "Bloodhound"}
        for _ in range(crud.MAX_QUERY_DEPTH + 2):
            query = {"$and": [query]}
        with self.assertRaises(InvalidQueryError):
            crud.validate_query(query)

    def test_in_operator_needs_a_list(self):
        with self.assertRaises(InvalidQueryError):
            crud.validate_query({"breed": {"$in": "Bloodhound"}})

    def test_projection_limit_and_sort_are_passed_through(self):
        shelter = self.make_shelter()
        cursor = self.mock_collection.find.return_value
        cursor.sort.return_value = cursor
        cursor.limit.return_value = cursor
        cursor.__iter__.return_value = iter([])
        shelter.read({}, projection={"_id": 0}, limit=10, sort=[("breed", 1)])
        self.mock_collection.find.assert_called_once_with({}, {"_id": 0})
        cursor.sort.assert_called_once_with([("breed", 1)])
        cursor.limit.assert_called_once_with(10)

    def test_bad_limit_is_rejected(self):
        shelter = self.make_shelter()
        for limit in (0, -5, "10", True, crud.MAX_READ_LIMIT + 1):
            with self.assertRaises(InvalidQueryError):
                shelter.read({}, limit=limit)


class CreateTests(ShelterTestCase):
    """New records are checked against the same rules as the schema validator."""

    def test_valid_animal_is_inserted(self):
        shelter = self.make_shelter()
        self.mock_collection.insert_one.return_value.acknowledged = True
        self.assertTrue(shelter.create(dict(VALID_ANIMAL)))

    def test_empty_or_incomplete_animal_is_rejected(self):
        shelter = self.make_shelter()
        incomplete = dict(VALID_ANIMAL)
        del incomplete["animal_id"]
        for data in ({}, None, incomplete, dict(VALID_ANIMAL, breed="  ")):
            with self.assertRaises(InvalidQueryError):
                shelter.create(data)
        self.mock_collection.insert_one.assert_not_called()

    def test_text_age_is_rejected(self):
        shelter = self.make_shelter()
        with self.assertRaises(InvalidQueryError):
            shelter.create(dict(VALID_ANIMAL, age_upon_outcome_in_weeks="ten"))

    def test_operator_keys_in_new_record_are_rejected(self):
        shelter = self.make_shelter()
        with self.assertRaises(InvalidQueryError):
            shelter.create(dict(VALID_ANIMAL, extra={"$where": "1"}))

    def test_insert_error_returns_false(self):
        shelter = self.make_shelter()
        self.mock_collection.insert_one.side_effect = OperationFailure("validation failed")
        with self.assertLogs("aac_crud", level=logging.ERROR):
            self.assertFalse(shelter.create(dict(VALID_ANIMAL)))


class UpdateDeleteTests(ShelterTestCase):
    """Finding 2: an empty query could change or erase every document."""

    def test_update_with_empty_query_is_refused(self):
        shelter = self.make_shelter()
        with self.assertRaises(InvalidQueryError):
            shelter.update({}, {"name": "Rex"})
        self.mock_collection.update_many.assert_not_called()

    def test_delete_with_empty_query_is_refused(self):
        shelter = self.make_shelter()
        with self.assertRaises(InvalidQueryError):
            shelter.delete({})
        self.mock_collection.delete_many.assert_not_called()

    def test_plain_update_values_are_wrapped_in_set(self):
        shelter = self.make_shelter()
        self.mock_collection.update_many.return_value.modified_count = 1
        self.assertEqual(shelter.update({"animal_id": "A1"}, {"name": "Rex"}), 1)
        self.mock_collection.update_many.assert_called_once_with(
            {"animal_id": "A1"}, {"$set": {"name": "Rex"}})

    def test_disallowed_update_operators_are_rejected(self):
        shelter = self.make_shelter()
        for values in ({"$rename": {"breed": "kind"}},
                       {"$set": {"_id": "new"}},
                       {"$set": {"name": "Rex"}, "breed": "Pug"},
                       {"$inc": {"age_upon_outcome_in_weeks": "1"}}):
            with self.assertRaises(InvalidQueryError):
                shelter.update({"animal_id": "A1"}, values)
        self.mock_collection.update_many.assert_not_called()

    def test_delete_with_a_query_returns_count(self):
        shelter = self.make_shelter()
        self.mock_collection.delete_many.return_value.deleted_count = 2
        self.assertEqual(shelter.delete({"animal_id": "A1"}), 2)


class AggregationTests(ShelterTestCase):
    """Finding 5: counting happened in Python instead of in MongoDB."""

    def test_count_by_builds_match_group_sort_pipeline(self):
        shelter = self.make_shelter()
        self.mock_collection.aggregate.return_value = [
            {"_id": "Dog", "count": 8}, {"_id": "Cat", "count": 3}]
        result = shelter.count_by("animal_type", {"outcome_type": "Adoption"}, limit=5)
        self.assertEqual(result, [{"value": "Dog", "count": 8}, {"value": "Cat", "count": 3}])
        pipeline = self.mock_collection.aggregate.call_args[0][0]
        self.assertEqual(pipeline[0], {"$match": {"outcome_type": "Adoption"}})
        self.assertEqual(pipeline[1], {"$group": {"_id": "$animal_type", "count": {"$sum": 1}}})
        self.assertEqual(pipeline[2], {"$sort": {"count": -1, "_id": 1}})
        self.assertEqual(pipeline[3], {"$limit": 5})

    def test_count_by_rejects_operator_as_field(self):
        shelter = self.make_shelter()
        with self.assertRaises(InvalidQueryError):
            shelter.count_by("$where")
        self.mock_collection.aggregate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
