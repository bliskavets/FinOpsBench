import sqlite3
from typing import List, Sequence, Union

"""
A collection of **tool functions** that operate on the *augmented* synthetic
finance database produced by ``synthetic_db_generator_augmented.py``.

The tools are deliberately split into small, single-purpose helpers so that an
LLM agent will need to chain several of them (multiple hops) to arrive at the
final answer.  A handful of extra, irrelevant helper functions are included to
add search space noise.
"""

DB_PATH = "synthetic_finance.db"  # default path expected by the evaluation harness

###############################################################################
# Core helper functions an agent will actually need                           #
###############################################################################

def list_fiscal_period_labels(db_path: str = DB_PATH) -> List[str]:
    """Return the *labels* for every fiscal period contained in the database.

    The function gives an agent the first piece of information it needs – the
    universe of candidate periods – without revealing any monetary data yet.
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            "SELECT label FROM fiscal_periods ORDER BY end_date;"
        )
        return [row[0] for row in cur.fetchall()]


def list_award_type_names(db_path: str = DB_PATH) -> List[str]:
    """Return the available award‐type names (e.g. *restricted stock*)."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute("SELECT name FROM award_types ORDER BY id;")
        return [row[0] for row in cur.fetchall()]


def get_fair_value(period_label: str, award_type_name: str, *, db_path: str = DB_PATH) -> float:
    """Fetch the fair-value (in millions USD) for a *specific* combination of
    fiscal period and award type.  Raises *ValueError* if either identifier is
    not found so that an agent can react.
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT v.fair_value
            FROM vested_award_facts v
            JOIN fiscal_periods  p ON p.id = v.fiscal_period_id
            JOIN award_types     a ON a.id = v.award_type_id
            WHERE p.label = ? AND a.name = ?
            LIMIT 1;
            """,
            (period_label, award_type_name),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No fair-value figure for period '{period_label}' and award '{award_type_name}'.")

    return float(row[0])


def sum_fair_values(period_label: str, award_type_names: Sequence[str], *, db_path: str = DB_PATH) -> float:
    """Return the **sum** of fair-value figures (in millions USD) for *all*
    *award_type_names* within the given fiscal period.  Internally this calls
    :pyfunc:`get_fair_value` for each award, thereby enforcing an extra hop if
    an agent chooses to obtain the values piecemeal instead of using this
    convenience wrapper.
    """
    total = 0.0
    for at in award_type_names:
        total += get_fair_value(period_label, at, db_path=db_path)
    return total


def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float]) -> str:
    """Utility routine to turn *new_value* vs *old_value* into a percentage change
    rounded to the nearest whole percent.  Positive values yield e.g. "69%",
    negatives yield something like "-12%" (note the minus sign).
    """
    old_value_f = float(old_value)
    new_value_f = float(new_value)

    if old_value_f == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change")

    pct = (new_value_f - old_value_f) / old_value_f * 100.0
    return f"{int(round(pct))}%"

###############################################################################
# Distractor / noise tools (not required for the correct answer)              #
###############################################################################

def get_total_stock_option_value(period_label: str, *, db_path: str = DB_PATH) -> float:
    """Return the fair-value for *stock options* in the given period.

    A red-herring helper: the stock-options figure is **irrelevant** for the
    target question but looks tantalisingly similar to the numbers the agent is
    after.
    """
    return get_fair_value(period_label, "stock options", db_path=db_path)


def count_noise_transactions(*, db_path: str = DB_PATH) -> int:
    """Return the number of rows in the *noise_transactions* table.  Pure fluff
    – completely useless for the task at hand, here only to expand the tool
    surface that an agent must scan through.
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute("SELECT COUNT(*) FROM noise_transactions;")
        return int(cur.fetchone()[0])
