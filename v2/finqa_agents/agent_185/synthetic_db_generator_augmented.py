import argparse
import random
import sqlite3

# ---------------------------------------------------------------------------
# synthetic_db_generator_augmented.py – **fixed version**
# ---------------------------------------------------------------------------
# The previous iteration failed because the helper `get_id` tried to guess the
# primary-key column name by trimming an "s" from the table name (yielding
# `department_id` for the table `departments`).  That column does not exist –
# the correct name is `dept_id`.  The helper is now rewritten to use an
# explicit mapping.  A second bug in the quick sanity-check fetched the same
# cursor twice; that is also fixed.
# ---------------------------------------------------------------------------

RANDOM = random.Random(42)

PROJECTS = [
    ("arcalyst ae", "immunology"),
    ("vegf trap-eye", "ophthalmology"),
    ("aflibercept", "oncology"),
    ("regn88", "inflammation"),
    # noise projects
    ("zenpex", "cardiology"),
    ("neurolex", "neurology"),
    ("glycostat", "metabolism"),
]

DEPARTMENTS = [
    "R&D",
    "Marketing",
    "Manufacturing",
    "Regulatory",
]

# Canonical costs we care about (exact values from the scenario table)
CANONICAL_RD_COSTS = {
    ("arcalyst ae", 2008): 39.2,
    ("arcalyst ae", 2009): 67.7,
}

# Helper to generate a plausible but irrelevant cost number
def random_cost(low: float = 5.0, high: float = 150.0) -> float:
    return round(RANDOM.uniform(low, high), 1)


# ─────────────────────────────────────────────────────────────────────────────
# DB schema & static data
# ─────────────────────────────────────────────────────────────────────────────

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS project_costs;
        DROP TABLE IF EXISTS departments;
        DROP TABLE IF EXISTS projects;

        CREATE TABLE projects (
            project_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name    TEXT UNIQUE NOT NULL,
            therapeutic_area TEXT
        );

        CREATE TABLE departments (
            dept_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE project_costs (
            project_id  INTEGER NOT NULL,
            dept_id     INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            cost_type   TEXT NOT NULL,
            amount_mln  REAL NOT NULL,
            PRIMARY KEY (project_id, dept_id, fiscal_year, cost_type),
            FOREIGN KEY (project_id) REFERENCES projects(project_id),
            FOREIGN KEY (dept_id)    REFERENCES departments(dept_id)
        );
        """
    )
    conn.commit()


def populate_static_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # insert projects
    cur.executemany(
        "INSERT INTO projects (project_name, therapeutic_area) VALUES (?, ?);",
        PROJECTS,
    )

    # insert departments
    cur.executemany(
        "INSERT INTO departments (dept_name) VALUES (?);",
        [(d,) for d in DEPARTMENTS],
    )

    conn.commit()


# Explicit mapping from table name to primary-key column
ID_COLUMN_MAP = {
    "projects": "project_id",
    "departments": "dept_id",
}


def get_id(cur: sqlite3.Cursor, table: str, key_col: str, value):
    """Return the primary-key value for *value* in *table*.*key_col*.
    Raises if not found or if the table is unmapped.
    """
    if table not in ID_COLUMN_MAP:
        raise ValueError(f"No id-column mapping defined for table '{table}'.")

    id_col = ID_COLUMN_MAP[table]
    cur.execute(f"SELECT {id_col} FROM {table} WHERE {key_col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{value} not found in {table}.")
    return row[0]


def populate_costs(conn: sqlite3.Connection):
    cur = conn.cursor()

    years = list(range(2006, 2012))
    cost_types = ["R&D", "Marketing", "Manufacturing"]

    # iterate over every project / year / cost_type and create rows
    for project_name, _area in PROJECTS:
        project_id = get_id(cur, "projects", "project_name", project_name)

        for yr in years:
            for cost_type in cost_types:
                # department assignment
                dept_name = "R&D" if cost_type == "R&D" else RANDOM.choice(DEPARTMENTS[1:])
                dept_id = get_id(cur, "departments", "dept_name", dept_name)

                # Determine cost amount
                key = (project_name, yr)
                if cost_type == "R&D" and key in CANONICAL_RD_COSTS:
                    amount = CANONICAL_RD_COSTS[key]
                else:
                    amount = random_cost()

                cur.execute(
                    """
                    INSERT OR IGNORE INTO project_costs (project_id, dept_id, fiscal_year, cost_type, amount_mln)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (project_id, dept_id, yr, cost_type, amount),
                )

    conn.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_static_data(conn)
        populate_costs(conn)

        # Quick sanity check that the canonical 2009 Arcalyst AE R&D cost exists
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mln FROM project_costs pc
            JOIN projects p ON p.project_id = pc.project_id
            WHERE p.project_name = 'arcalyst ae' AND pc.fiscal_year = 2009 AND pc.cost_type = 'R&D';
            """
        )
        row = cur.fetchone()
        assert row and abs(row[0] - 67.7) < 1e-3, "Canonical data missing or incorrect!"
    finally:
        conn.close()


if __name__ == "__main__":
    main()
