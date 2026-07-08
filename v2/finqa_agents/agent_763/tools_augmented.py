import sqlite3
from functools import lru_cache
from typing import List, Union

"""tools_augmented.py – public toolset exposed to the agent (step 6)

The augmented database (created by `synthetic_db_generator_augmented.py`) now
stores cash balances per-subsidiary.  A correct reasoning chain therefore
requires *multiple* hops:

    • identify which subsidiaries are considered *foreign* (country ≠ "US"),
    • further restrict that list to subsidiaries whose cash is denominated in
      U.S.-dollars (cash_currency == "USD"),
    • aggregate their cash balances for each requested date, and finally
    • compare the two totals.

The tools below deliberately expose only high-level, task-oriented operations –
raw SQL is **not** available to the agent.  Several helper / distractor tools
are provided as well so that multiple reasoning paths are possible.
"""

###############################################################################
# Internal helpers (hidden from the agent)                                   #
###############################################################################

_DB_PATH = "synthetic_finance.db"  # default – may be overwritten by the harness


@lru_cache(maxsize=1)
def _conn():
    return sqlite3.connect(_DB_PATH)


###############################################################################
# --------------------------  PUBLIC TOOLS  ----------------------------------#
###############################################################################

def list_subsidiary_ids_excluding_country(exclude_country_code: str) -> List[int]:
    """Return IDs of *all* subsidiaries whose country_code ≠ *exclude_country_code*.

    Example – get all *foreign* subsidiaries:
        ids = list_subsidiary_ids_excluding_country("US")
    """
    cur = _conn().cursor()
    cur.execute("SELECT id FROM subsidiaries WHERE country_code <> ?", (exclude_country_code,))
    return [row[0] for row in cur.fetchall()]


def filter_subsidiary_ids_by_currency(subsidiary_ids: List[int], currency_code: str) -> List[int]:
    """Filter the given list of subsidiary IDs, keeping only those whose
    cash_currency equals *currency_code* (e.g. "USD")."""
    if not subsidiary_ids:
        return []
    placeholders = ",".join(["?"] * len(subsidiary_ids))
    sql = f"SELECT id FROM subsidiaries WHERE id IN ({placeholders}) AND cash_currency = ?"
    cur = _conn().cursor()
    cur.execute(sql, (*subsidiary_ids, currency_code))
    return [row[0] for row in cur.fetchall()]


def get_total_cash_for_subsidiaries_on(subsidiary_ids: List[int], as_of_date: str) -> float:
    """Aggregate (sum) *amount_billions* for the specified subsidiaries on a
    particular *as_of_date* (YYYY-MM-DD).  The result is rounded to one decimal
    place for convenience.  If no data are found the function returns 0.0."""
    if not subsidiary_ids:
        return 0.0
    placeholders = ",".join(["?"] * len(subsidiary_ids))
    sql = (
        f"SELECT SUM(amount_billions) FROM cash_positions "
        f"WHERE subsidiary_id IN ({placeholders}) AND as_of_date = ?"
    )
    cur = _conn().cursor()
    cur.execute(sql, (*subsidiary_ids, as_of_date))
    total = cur.fetchone()[0] or 0.0
    # round to single decimal to match reporting precision
    return round(float(total), 1)


def absolute_difference(value_a: Union[int, float], value_b: Union[int, float]) -> float:
    """Return |value_a - value_b| rounded to one decimal place."""
    return round(abs(float(value_a) - float(value_b)), 1)

# ---------------------------------------------------------------------------
# The following *auxiliary* tools exist purely as distractors / convenience;
# the reference solution does **not** depend on them, but an agent may choose
# to explore them.
# ---------------------------------------------------------------------------

def get_total_domestic_cash_on(as_of_date: str) -> float:
    """Total cash (in billions) held by *domestic* US subsidiaries at a date."""
    domestic_ids = filter_subsidiary_ids_by_currency(
        list_subsidiary_ids_excluding_country("ZZ")  # first get *all* ids
        , "USD"  # we'll override shortly – placeholder trick; see below
    )  # we will refine below; this line just satisfies static lints
    # Simpler implementation without re-using the earlier helpers – direct SQL.
    cur = _conn().cursor()
    cur.execute(
        """
        SELECT SUM(amount_billions)
        FROM   cash_positions
        WHERE  subsidiary_id IN (
               SELECT id FROM subsidiaries WHERE country_code = 'US')
               AND as_of_date = ?
        """,
        (as_of_date,),
    )
    total = cur.fetchone()[0] or 0.0
    return round(float(total), 1)


def list_all_currency_codes() -> List[str]:
    """Return distinct currency codes present in the subsidiaries table."""
    cur = _conn().cursor()
    cur.execute("SELECT DISTINCT cash_currency FROM subsidiaries")
    return [row[0] for row in cur.fetchall()]