"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Higher-level, human-readable helpers that sit on top of the *augmented* finance
SQLite data-base created by `synthetic_db_generator_augmented.py`.
Each public function can be invoked by an LLM agent.  They purposefully expose
only small, well-typed slices of the underlying data so that the agent needs to
chain several of them together in order to arrive at the final answer.

All functions return JSON-serialisable primitives (int / str / list / dict).
"""

from pathlib import Path
import sqlite3
from typing import List

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed to the agent
# ---------------------------------------------------------------------------

def _open_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' does not exist. Did you run the "
            "synthetic_db_generator_augmented.py script?"
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions (available for the agent)
# ---------------------------------------------------------------------------

def get_current_group_share_count() -> int:
    """
    Return the number of common-stock shares currently reported for the whole
    group *as disclosed in the ownership table*.  This figure already includes
    vested stock options but **excludes** any unvested RSUs.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT current_share_count
        FROM group_summary
        WHERE group_name LIKE 'All current executive officers%'
        LIMIT 1;
        """
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Group summary record not found in DB.")
    return int(row[0])


def list_executive_names() -> List[str]:
    """
    Return the full names of every person that is marked as an *executive /
    director* in the database.  (Spouses are **not** included – consult
    `get_spouse_names_for_executive` if you want those.)
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM executives WHERE is_executive = 1 ORDER BY name;"
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_spouse_names_for_executive(executive_name: str) -> List[str]:
    """
    Given the name of an executive, return any spouse record(s) that have
    holdings aggregated with that executive in SEC filings.
    The heuristic used is a fuzzy *substring* match: a spouse record whose
    name **contains** the executive name will be deemed to belong to that
    executive.  (In our synthetic data this covers e.g. "Tony Fadell – spouse".)
    """
    conn = _open_conn()
    cur = conn.cursor()
    pattern = f"%{executive_name.split()[0]}%"  # simple substring pattern
    cur.execute(
        """
        SELECT name
        FROM executives
        WHERE is_spouse = 1 AND name LIKE ?
        ORDER BY name;
        """,
        (pattern,),
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_unvested_rsus_for_person(person_name: str) -> int:
    """
    Return the *unvested* RSU quantity that was **excluded** from the ownership
    table for a given individual.  The function looks up the person in the
    executives table and then sums the `quantity` of all rows in `rsu_awards`
    where `vested = 0` (i.e. still unvested as of the record date).
    If the person does not exist or has zero such RSUs, the function returns 0.
    """
    conn = _open_conn()
    cur = conn.cursor()

    # Translate person name -> id
    cur.execute("SELECT id FROM executives WHERE name = ? LIMIT 1;", (person_name,))
    row = cur.fetchone()
    if row is None:
        conn.close()
        return 0
    person_id = int(row[0])

    # Sum unvested RSUs for that person
    cur.execute(
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM rsu_awards
        WHERE person_id = ? AND vested = 0;
        """,
        (person_id,),
    )
    qty = int(cur.fetchone()[0])
    conn.close()
    return qty

# ---------------------------------------------------------------------------
# Additional (distractor) tools – they look useful but lead to wrong paths.
# ---------------------------------------------------------------------------

def list_all_people_with_unvested_rsus() -> List[str]:
    """
    Return EVERY name in the database that currently has *any* unvested RSUs –
    regardless of whether the individual is an executive, spouse or an
    unrelated employee.  Naively summing these amounts would yield an
    *incorrect* answer for the question at hand.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT e.name
        FROM rsu_awards r
        JOIN executives e ON e.id = r.person_id
        WHERE r.vested = 0
        ORDER BY e.name;
        """
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_total_rsus_for_person(person_name: str) -> int:
    """
    Return the grand total of *all* RSUs ever granted to the individual – both
    vested and unvested.  This number is **NOT** needed to answer the current
    question but is offered as an attractive decoy.
    """
    conn = _open_conn()
    cur = conn.cursor()

    cur.execute("SELECT id FROM executives WHERE name = ? LIMIT 1;", (person_name,))
    row = cur.fetchone()
    if row is None:
        conn.close()
        return 0
    person_id = int(row[0])

    cur.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM rsu_awards WHERE person_id = ?;",
        (person_id,),
    )
    total = int(cur.fetchone()[0])
    conn.close()
    return total
