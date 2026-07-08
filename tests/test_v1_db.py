import json

import pytest

from finopsbench_v1 import db

DDL = """
CREATE TABLE invoices (
    invoice_id INTEGER PRIMARY KEY,
    amount NUMERIC NOT NULL
);
"""
DATA = """
INSERT INTO invoices VALUES (1, 100.0), (2, 250.5);
"""


def test_create_and_select():
    conn = db.create_in_memory_db(DDL, DATA)
    result = json.loads(db.execute_sql(conn, "SELECT SUM(amount) AS total FROM invoices"))
    assert result["columns"] == ["total"]
    assert result["rows"] == [[350.5]]


def test_non_select_reports_rows_affected():
    conn = db.create_in_memory_db(DDL, DATA)
    result = json.loads(db.execute_sql(conn, "DELETE FROM invoices WHERE invoice_id = 1"))
    assert result["rows_affected"] == 1


def test_bad_ddl_raises():
    with pytest.raises(RuntimeError, match="Error creating tables"):
        db.create_in_memory_db("CREATE TABLE broken (", "")


def test_bad_data_raises():
    with pytest.raises(RuntimeError, match="Error inserting data"):
        db.create_in_memory_db(DDL, "INSERT INTO missing_table VALUES (1);")
