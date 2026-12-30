import json
import sqlite3

def create_in_memory_db(sql_ddl: str, sql_data: str) -> sqlite3.Connection:
    """Create an in-memory SQLite DB and execute provided DDL."""

    conn = sqlite3.connect(":memory:", check_same_thread=False)  # not sure how to overcome the threading error...
    # Execute multiple statements at once
    try:
        conn.executescript(sql_ddl)
    except Exception as e:
        raise RuntimeError(f"Error creating tables: {e}")
    try:
        conn.executescript(sql_data)
    except Exception as e:
        raise RuntimeError(f"Error inserting data: {e}")
    conn.commit()

    return conn


def execute_sql(conn: sqlite3.Connection, query: str) -> str:
    """Run *query* against *conn* and return results as JSON string."""

    cur = conn.cursor()
    try:
        cur.execute(query)
        if cur.description:  # SELECT or similar
            columns = [d[0] for d in cur.description]
            rows = cur.fetchall()
            payload = {"columns": columns, "rows": rows}
            return json.dumps(payload)
        else:
            conn.commit()
            return json.dumps({"rows_affected": cur.rowcount})
    finally:
        cur.close()
