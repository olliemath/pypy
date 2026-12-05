import os
import sqlite3
import unittest

import dbm
from dbm.sqlite3 import open as open_sqlite
from test.support import os_helper


class SQLiteDBMTests(unittest.TestCase):
    def setUp(self):
        self.filename = os_helper.TESTFN
        self.addCleanup(os_helper.unlink, self.filename)
        self.addCleanup(os_helper.unlink, self.filename + "-wal")
        self.addCleanup(os_helper.unlink, self.filename + "-shm")
        dbm._defaultmod = None
        dbm._modules.clear()
        self.addCleanup(setattr, dbm, "_defaultmod", None)

    def test_default_backend_and_detection(self):
        with dbm.open(self.filename, "c") as database:
            database[b"key"] = b"value"
            self.assertEqual(database[b"key"], b"value")
        self.assertEqual(dbm._defaultmod.__name__, "dbm.sqlite3")
        self.assertEqual(dbm.whichdb(self.filename), "dbm.sqlite3")

    def test_flags_and_replacement(self):
        with open_sqlite(self.filename, "n") as database:
            database["key"] = 42
            database[b"other"] = "text"
        with open_sqlite(self.filename, "w") as database:
            database["key"] = "replacement"
            self.assertEqual(database[b"key"], b"replacement")
            self.assertEqual(database[b"other"], b"text")
        with open_sqlite(self.filename, "n") as database:
            self.assertEqual(len(database), 0)

    def test_readonly_rejects_mutation(self):
        with open_sqlite(self.filename, "c") as database:
            database[b"key"] = b"value"
        with open_sqlite(self.filename, "r") as database:
            with self.assertRaises(OSError):
                database[b"new"] = b"value"
            with self.assertRaises(OSError):
                del database[b"key"]
            self.assertEqual(database[b"key"], b"value")

    def test_clear_and_closed_database(self):
        with open_sqlite(self.filename, "c") as database:
            database[b"one"] = b"1"
            database[b"two"] = b"2"
            database.clear()
            self.assertEqual(database.keys(), [])
        with self.assertRaises(dbm.sqlite3.error):
            len(database)

    def test_corrupt_schema_errors_are_wrapped(self):
        with open_sqlite(self.filename, "c"):
            pass
        with sqlite3.connect(self.filename) as connection:
            connection.execute("DROP TABLE Dict")
            connection.execute("CREATE TABLE Dict (invalid_schema)")
        with open_sqlite(self.filename, "w") as database:
            with self.assertRaises(dbm.sqlite3.error):
                database[b"key"] = b"value"
            with self.assertRaises(dbm.sqlite3.error):
                database.keys()

    def test_missing_database(self):
        with self.assertRaises(dbm.sqlite3.error):
            open_sqlite(self.filename, "r")


if __name__ == "__main__":
    unittest.main()
