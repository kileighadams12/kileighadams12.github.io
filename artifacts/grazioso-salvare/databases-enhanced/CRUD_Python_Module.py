"""
CRUD_Python_Module.py
Kileigh Adams - CS 499 Milestone Four (Databases)

This is my CS-340 CRUD module for the Austin Animal Center (AAC) data in
MongoDB, enhanced for the databases category of my ePortfolio. My code review
found five problems with the original version:

  1. The database username and password were typed into the dashboard
     notebook, so anyone who saw the notebook saw the credentials.
  2. update() and delete() would run update_many or delete_many with an empty
     query. An empty query matches every document, so one bad call could
     change or erase the whole collection.
  3. Query documents went straight to MongoDB without being checked, which
     left the module open to NoSQL injection through operators like $where.
  4. Errors were printed instead of logged, and the connection had no
     timeout, so a stopped database froze the dashboard instead of failing.
  5. All summarizing happened in Python after downloading every record,
     because the module had no way to ask MongoDB to do the counting.

The AnimalShelter class keeps the same create, read, update, and delete
methods, so the dashboard still works, but every method now checks its input
before anything reaches the database. Database-side changes (indexes, schema
validation, and access control) live in db_setup.py.
"""

import logging
import os
from urllib.parse import quote_plus

from pymongo import MongoClient
from pymongo.errors import PyMongoError


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
# I use a named logger instead of print(). The dashboard decides where log
# lines go by calling configure_logging(). Log lines never include the
# password, which I check in my unit tests.

logger = logging.getLogger("aac_crud")
DEFAULT_LOG_FILE = "crud_activity.log"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(log_file=DEFAULT_LOG_FILE, level=logging.INFO):
    """Send this module's log lines to a file.

    I check for an existing file handler first so running the notebook cell
    more than once does not write every line two or three times.
    """
    target = os.path.abspath(log_file)
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler) and handler.baseFilename == target:
            return logger
    handler = logging.FileHandler(target)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(handler)
    logger.setLevel(level)
    return logger


# ---------------------------------------------------------------------------
# Named constants
# ---------------------------------------------------------------------------

DEFAULT_HOST = "localhost"
DEFAULT_PORT = 27017
DEFAULT_DB = "aac"
DEFAULT_COLLECTION = "animals"

# The credentials file sits next to this module and is listed in .gitignore,
# so it never ends up on GitHub with the rest of my ePortfolio.
ENV_FILE_NAME = "aac.env"

# Environment variable names the module reads
ENV_USER = "AAC_USER"
ENV_PASS = "AAC_PASS"
ENV_HOST = "AAC_HOST"
ENV_PORT = "AAC_PORT"
ENV_DB = "AAC_DB"
ENV_COLLECTION = "AAC_COLLECTION"

# Timeouts in milliseconds. Without these, PyMongo waits about 30 seconds
# before giving up on a server that is not running. Five seconds is long
# enough for a local database and short enough that the dashboard fails with
# a clear message instead of looking frozen.
SERVER_SELECTION_TIMEOUT_MS = 5000
CONNECT_TIMEOUT_MS = 5000
SOCKET_TIMEOUT_MS = 10000

# The largest result set read() will return in one call. The AAC collection
# has about 10,000 animals, so this leaves room without allowing a runaway
# query to pull an unlimited number of documents into memory.
MAX_READ_LIMIT = 50000

# How deeply a query can nest before I reject it. Real dashboard queries are
# two or three levels deep, so five is generous.
MAX_QUERY_DEPTH = 5

# Allowlist of query operators. Anything not on this list is rejected, which
# blocks $where, $function, and $expr. Those operators run JavaScript or
# expressions on the server and are the usual way into a NoSQL injection.
# $regex is left off on purpose because a badly written pattern can tie up
# the server, and nothing in the dashboard needs it.
LOGICAL_OPERATORS = frozenset({"$and", "$or", "$nor"})
FIELD_OPERATORS = frozenset({"$eq", "$ne", "$gt", "$gte", "$lt", "$lte",
                             "$in", "$nin", "$exists", "$not"})
LIST_OPERATORS = frozenset({"$in", "$nin"})

# Allowlist of update operators. $rename and the array operators are left off
# because nothing in the project needs them.
UPDATE_OPERATORS = frozenset({"$set", "$unset", "$inc"})

# Fields an update is never allowed to change
PROTECTED_FIELDS = frozenset({"_id"})

# Rules for a new animal record. These match the server-side schema
# validator in db_setup.py, so bad data is caught in Python first and caught
# again by MongoDB if something skips this module.
REQUIRED_FIELDS = ("animal_id", "animal_type", "breed")
NUMERIC_FIELDS = ("age_upon_outcome_in_weeks", "location_lat", "location_long")


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
# Both error types subclass the ones the original module effectively used,
# so any code that caught Exception before still works.

class InvalidQueryError(ValueError):
    """Raised when input fails validation, before it reaches MongoDB."""


class DatabaseConfigError(RuntimeError):
    """Raised when credentials are missing or a setting is not usable."""


class DatabaseConnectionError(RuntimeError):
    """Raised when MongoDB cannot be reached within the timeout."""


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------

def default_env_file():
    """Path to aac.env in the same folder as this module."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), ENV_FILE_NAME)


def load_env_file(path):
    """Read KEY=VALUE lines from a file into os.environ.

    I wrote this small loader instead of installing python-dotenv so the
    project has no extra dependency in Codio. A variable that is already set
    in the environment wins over the file, which is the normal convention and
    lets a server set real values without editing the file. Blank lines and
    lines starting with # are skipped. Returns the names of the variables it
    set, never their values.
    """
    loaded = []
    if not path or not os.path.isfile(path):
        return loaded
    with open(path, "r") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
                loaded.append(key)
    return loaded


def _first_set(*values):
    # Return the first value that is not None or an empty string
    for value in values:
        if value is not None and value != "":
            return value
    return None


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
# These are plain functions instead of methods so I can test them without a
# database connection.

def _is_number(value):
    # bool is a subclass of int in Python, so I rule it out first
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_field_name(name):
    """A field name must be a non-empty string that is not an operator."""
    if not isinstance(name, str) or not name.strip():
        raise InvalidQueryError("Field names must be non-empty strings")
    if name.startswith("$"):
        raise InvalidQueryError(f"'{name}' is not allowed as a field name")
    if "\x00" in name:
        raise InvalidQueryError("Field names cannot contain null characters")


def _check_plain_value(value, depth):
    """A value used for equality must not hide an operator inside it.

    Without this check, {"breed": {"$where": "..."}} would slip past a check
    that only looked at the top-level keys.
    """
    if depth > MAX_QUERY_DEPTH:
        raise InvalidQueryError("Query is nested too deeply")
    if isinstance(value, dict):
        for key, inner in value.items():
            _check_field_name(key)
            _check_plain_value(inner, depth + 1)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check_plain_value(item, depth + 1)


def _check_operator_expression(expression, depth):
    """Check something like {"$gte": 26, "$lte": 156}."""
    if depth > MAX_QUERY_DEPTH:
        raise InvalidQueryError("Query is nested too deeply")
    for operator, operand in expression.items():
        if operator not in FIELD_OPERATORS:
            raise InvalidQueryError(f"Operator '{operator}' is not allowed")
        if operator in LIST_OPERATORS:
            if not isinstance(operand, (list, tuple)):
                raise InvalidQueryError(f"'{operator}' needs a list of values")
            for item in operand:
                _check_plain_value(item, depth + 1)
        elif operator == "$not":
            if not isinstance(operand, dict) or not operand:
                raise InvalidQueryError("'$not' needs an operator expression")
            _check_operator_expression(operand, depth + 1)
        elif operator == "$exists":
            if not isinstance(operand, bool):
                raise InvalidQueryError("'$exists' needs true or false")
        else:
            _check_plain_value(operand, depth + 1)


def validate_query(query, depth=0):
    """Make sure a query only uses fields and operators I allow.

    Raises InvalidQueryError with a plain-English reason if anything is
    wrong. An empty dictionary is a valid query (it means "every document"),
    and update() and delete() add their own check against that.
    """
    if not isinstance(query, dict):
        raise InvalidQueryError("Query must be a dictionary")
    if depth > MAX_QUERY_DEPTH:
        raise InvalidQueryError("Query is nested too deeply")

    for key, value in query.items():
        if isinstance(key, str) and key in LOGICAL_OPERATORS:
            # $and, $or, and $nor hold a list of smaller queries, and each
            # one has to pass the same checks
            if not isinstance(value, (list, tuple)) or not value:
                raise InvalidQueryError(f"'{key}' needs a non-empty list of queries")
            for sub_query in value:
                validate_query(sub_query, depth + 1)
            continue

        _check_field_name(key)
        if isinstance(value, dict) and any(
                isinstance(k, str) and k.startswith("$") for k in value):
            _check_operator_expression(value, depth + 1)
        else:
            _check_plain_value(value, depth + 1)
    return query


def build_update_document(update_values):
    """Validate update values and return a MongoDB update document.

    Plain field values like {"name": "Rex"} get wrapped in $set, the same as
    the original module did. If the caller passes operators, every key must
    be an allowed operator. A mix of the two is rejected, because MongoDB
    would refuse it anyway and the error would be harder to understand.
    """
    if not isinstance(update_values, dict) or not update_values:
        raise InvalidQueryError("Update values must be a non-empty dictionary")

    operator_keys = [k for k in update_values if isinstance(k, str) and k.startswith("$")]
    if operator_keys and len(operator_keys) != len(update_values):
        raise InvalidQueryError("Do not mix update operators with plain field values")

    if not operator_keys:
        update_document = {"$set": update_values}
    else:
        update_document = update_values

    for operator, fields in update_document.items():
        if operator not in UPDATE_OPERATORS:
            raise InvalidQueryError(f"Update operator '{operator}' is not allowed")
        if not isinstance(fields, dict) or not fields:
            raise InvalidQueryError(f"'{operator}' needs a dictionary of fields")
        for field, value in fields.items():
            _check_field_name(field)
            if field in PROTECTED_FIELDS:
                raise InvalidQueryError(f"The '{field}' field cannot be changed")
            if operator == "$inc" and not _is_number(value):
                raise InvalidQueryError("'$inc' needs a number")
            _check_plain_value(value, 1)
    return update_document


def validate_new_animal(data):
    """Check a new animal record before it is inserted."""
    if not isinstance(data, dict) or not data:
        raise InvalidQueryError("Nothing to save, because data parameter is empty")
    _check_plain_value(data, 0)

    missing = [f for f in REQUIRED_FIELDS
               if not isinstance(data.get(f), str) or not data.get(f).strip()]
    if missing:
        raise InvalidQueryError("Missing required fields: " + ", ".join(missing))

    for field in NUMERIC_FIELDS:
        if field in data and not _is_number(data[field]):
            raise InvalidQueryError(f"'{field}' must be a number")
    return data


def _check_projection(projection):
    if projection is None:
        return None
    if not isinstance(projection, dict) or not projection:
        raise InvalidQueryError("Projection must be a non-empty dictionary")
    for field, include in projection.items():
        _check_field_name(field)
        if include not in (0, 1, True, False):
            raise InvalidQueryError("Projection values must be 0 or 1")
    return projection


def _check_limit(limit):
    if limit is None:
        return None
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise InvalidQueryError("Limit must be a positive whole number")
    if limit > MAX_READ_LIMIT:
        raise InvalidQueryError(f"Limit cannot be more than {MAX_READ_LIMIT}")
    return limit


def _check_sort(sort):
    if sort is None:
        return None
    if not isinstance(sort, (list, tuple)) or not sort:
        raise InvalidQueryError("Sort must be a list of (field, direction) pairs")
    for pair in sort:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise InvalidQueryError("Sort must be a list of (field, direction) pairs")
        _check_field_name(pair[0])
        if pair[1] not in (1, -1):
            raise InvalidQueryError("Sort direction must be 1 or -1")
    return [tuple(pair) for pair in sort]


# ---------------------------------------------------------------------------
# The CRUD class
# ---------------------------------------------------------------------------

class AnimalShelter(object):
    """ CRUD operations for the Animal collection in MongoDB """

    def __init__(self, username=None, password=None, host=None, port=None,
                 db=None, col=None, env_file=None):
        # Arguments still work like the original version, but now they are
        # optional. Anything not passed in comes from environment variables,
        # which load_env_file() fills in from aac.env. That way the notebook
        # never has to contain the password.
        load_env_file(env_file if env_file is not None else default_env_file())

        user = _first_set(username, os.environ.get(ENV_USER))
        secret = _first_set(password, os.environ.get(ENV_PASS))
        if not user or not secret:
            raise DatabaseConfigError(
                f"Database credentials not found. Set {ENV_USER} and {ENV_PASS} "
                f"in {ENV_FILE_NAME} or as environment variables.")

        self.host = _first_set(host, os.environ.get(ENV_HOST), DEFAULT_HOST)
        port_value = _first_set(port, os.environ.get(ENV_PORT), DEFAULT_PORT)
        try:
            self.port = int(port_value)
        except (TypeError, ValueError):
            raise DatabaseConfigError(f"Port '{port_value}' is not a number")
        self.db_name = _first_set(db, os.environ.get(ENV_DB), DEFAULT_DB)
        self.collection_name = _first_set(col, os.environ.get(ENV_COLLECTION),
                                          DEFAULT_COLLECTION)

        # quote_plus escapes characters like @ and : so a strong password
        # cannot break the connection string
        uri = (f"mongodb://{quote_plus(user)}:{quote_plus(secret)}"
               f"@{self.host}:{self.port}/?authSource={quote_plus(self.db_name)}")

        self.client = MongoClient(
            uri,
            serverSelectionTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
            connectTimeoutMS=CONNECT_TIMEOUT_MS,
            socketTimeoutMS=SOCKET_TIMEOUT_MS,
        )

        # MongoClient connects lazily, so a wrong password or a stopped
        # server would not show up until the first query. A ping right away
        # makes the problem show up here, with a clear message.
        try:
            self.client.admin.command("ping")
        except PyMongoError as error:
            logger.error("Could not connect to MongoDB at %s:%s as %s: %s",
                         self.host, self.port, user, type(error).__name__)
            self.client.close()
            raise DatabaseConnectionError(
                f"Could not connect to MongoDB at {self.host}:{self.port}. "
                "Check that the server is running and the credentials are correct.")

        self.database = self.client[self.db_name]
        self.collection = self.database[self.collection_name]
        logger.info("Connected to %s.%s at %s:%s as %s",
                    self.db_name, self.collection_name, self.host, self.port, user)

    # Create method to implement the C in CRUD
    def create(self, data):
        validate_new_animal(data)
        try:
            result = self.collection.insert_one(data)
            logger.info("Inserted animal %s", data.get("animal_id"))
            return bool(result.acknowledged)  # return true or false
        except PyMongoError as error:
            logger.error("Insert failed for animal %s: %s", data.get("animal_id"), error)
            return False

    # Read method to implement the R in CRUD
    def read(self, query, projection=None, limit=None, sort=None):
        # projection, limit, and sort are new and optional. The dashboard
        # passes a projection that leaves out _id, so MongoDB stops sending
        # a field the dashboard was throwing away anyway.
        validate_query(query)
        projection = _check_projection(projection)
        limit = _check_limit(limit)
        sort = _check_sort(sort)
        try:
            cursor = self.collection.find(query, projection)
            if sort:
                cursor = cursor.sort(sort)
            if limit:
                cursor = cursor.limit(limit)
            return list(cursor)
        except PyMongoError as error:
            logger.error("Read failed: %s", error)
            return []

    # Update method to implement the U in CRUD
    def update(self, query, update_values):
        validate_query(query)
        if not query:
            # An empty query matches every document in the collection
            raise InvalidQueryError(
                "Refusing to update with an empty query, because it would change every animal")
        update_document = build_update_document(update_values)
        try:
            result = self.collection.update_many(query, update_document)
            logger.info("Updated %s animals matching fields %s",
                        result.modified_count, sorted(map(str, query.keys())))
            return result.modified_count
        except PyMongoError as error:
            logger.error("Update failed: %s", error)
            return 0

    # Delete method to implement the D in CRUD
    def delete(self, query):
        validate_query(query)
        if not query:
            # The original module would have run delete_many({}) here and
            # erased the whole collection
            raise InvalidQueryError(
                "Refusing to delete with an empty query, because it would erase every animal")
        try:
            result = self.collection.delete_many(query)
            logger.warning("Deleted %s animals matching fields %s",
                           result.deleted_count, sorted(map(str, query.keys())))
            return result.deleted_count
        except PyMongoError as error:
            logger.error("Delete failed: %s", error)
            return 0

    # New: let MongoDB do the counting with an aggregation pipeline
    def count_by(self, field, query=None, limit=None):
        """Count animals grouped by one field, largest group first.

        The pipeline runs on the server in three stages:
          $match  keeps only the animals that fit the query
          $group  makes one bucket per value of the field and counts it
          $sort   puts the biggest bucket first, then alphabetical for ties
        Only the small summary comes back to Python, instead of every record.
        Returns a list like [{"value": "Dog", "count": 8000}, ...].
        """
        _check_field_name(field)
        query = {} if query is None else query
        validate_query(query)
        limit = _check_limit(limit)

        pipeline = [
            {"$match": query},
            {"$group": {"_id": "$" + field, "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ]
        if limit:
            pipeline.append({"$limit": limit})
        try:
            return [{"value": row["_id"], "count": row["count"]}
                    for row in self.collection.aggregate(pipeline)]
        except PyMongoError as error:
            logger.error("Aggregation on '%s' failed: %s", field, error)
            return []

    def close(self):
        """Close the connection when the dashboard shuts down."""
        self.client.close()
        logger.info("Connection closed")
